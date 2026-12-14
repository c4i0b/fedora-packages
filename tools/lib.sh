#!/usr/bin/env bash
# Shared helpers for package scaffolding and validation.

# Map an `upstream` source to the project homepage; empty when unmappable.
# Formats must stay in sync with resolve() in autoupdate.sh and check_package.
upstream_home() {
  local src="$1"
  # prefixed forms also match */*, so they must come first; GitHub (the most
  # frequent) is the fallthrough
  case "$src" in
    # tags-only repo on any forge: same homepage as its bare form
    tags:*) upstream_home "${src#tags:}" ;;
    npm:*) echo "https://www.npmjs.com/package/${src#npm:}" ;;
    gitlab:*) echo "https://gitlab.com/${src#gitlab:}" ;;
    codeberg:*) echo "https://codeberg.org/${src#codeberg:}" ;;
    forgejo:*)
      echo "${FORGEJO_HOME:-https://codeberg.org}/${src#forgejo:}" ;;
    http://*|https://*) echo "$src" ;;
    */*) echo "https://github.com/$src" ;;
  esac
}

# Package dirs are the ones with a git-tracked spec: the CI sources cache
# restores tarballs of renamed/removed packages into phantom dirs (no spec),
# which must never enter validation, builds or cache saves.
package_dirs() {
  local root spec
  root="$(git rev-parse --show-toplevel)"
  while IFS= read -r -d '' spec; do
    printf '%s\n' "$root/$(dirname "$spec")"
  done < <(git -C "$root" ls-files -z 'packages/*/*.spec') | sort -u
}

# The "downloaded sources set": what rpmbuild fetches into the package dirs,
# minus the vendor archives that are regenerated (not fetched) each run.
# Single definition shared by the CI counters, the content epoch and the
# cache paths commentary — keep them from drifting apart.
srcs_find() {
  find packages -type f \
    \( -name '*.tar.*' -o -name '*.tgz' -o -name '*.zip' \) \
    -not \( -name '*-vendor.tar.bz2' -o -name 'vendor.tar.zst' \) "$@"
}

# Template placeholders are uppercase words, optionally with digits/underscores
# (__SOURCE0__, __PAYLOAD_DIR__). Every consumer (render_spec, test.sh,
# pre-commit.sh, new-package.sh) must use this one pattern, or unfilled
# placeholders silently survive the gate.
template_placeholder_re='__[A-Z][A-Z0-9_]*__'

# Print unreplaced placeholders in a file, one per line (sorted, unique).
unreplaced_placeholders() {
  grep -oE "$template_placeholder_re" "$1" | sort -u || true
}

# Shared rpmlint invocation (kept in one place so packages and rendered
# templates are held to the exact same standard)
lint_spec() {
  # lint_spec <spec-file>; prints rpmlint output, returns non-zero on errors
  local spec="$1" out
  command -v rpmlint >/dev/null 2>&1 \
    || { echo "FAIL: rpmlint not available (run inside the tooling container)" >&2; return 1; }
  # vendor archives are local files by design; the invalid-url noise is expected
  out="$(rpmlint "$spec" 2>/dev/null)" || true
  grep -v 'invalid-url Source[0-9]*: .*vendor\.tar' <<<"$out" || true
  # rpmlint exit code is unreliable across configs; re-derive it from the
  # error count so filtered noise cannot mask real findings
  [ "$(grep -c 'E: ' <<<"$out")" -eq 0 ]
}

render_spec() {
  # render_spec <template> <outfile> <name> [full]
  local template="$1" out="$2" name="$3" full="${4:-0}"
  local values=()
  local key val
  while read -r key val; do
    if [ "$full" = 1 ]; then
      values+=(-e "s|$key|$val|g")
    fi
  done <<EOF
__VERSION__ 0.0.1
__SUMMARY__ Template check
__LICENSE__ MIT
__URL__ https://example.com
__SOURCE0__ https://example.com/$name-%{version}.tar.gz
__TAG__ 1970-01-01
__COMMIT__ 0123456789abcdef0123456789abcdef0123456789ab
__SNAPSHOT__ 19700101
__LICENSEFILE__ LICENSE
__AUTHOR__ Upstream authors
__THEMEPREFIX__ Payload
__APPID__ org.example.$name
__GOIPATH__ github.com/example/$name
__SOURCE1__ https://example.com/$name-%{version}-extra.tar.gz
__PAYLOAD_DIR__ payload
__PAYLOADDIR__ payload-dir
__BIN__ $name
__EXTRAREQ__
__EXTRAINSTALL__
__EXTRAFILES__
__SKIP__
__BUILD_CMD__ true
__BUILD_OUTPUT__ bin/$name
__DATE__ $(date '+%a %b %d %Y')
__PACKAGER__ Template Check <check@localhost>
EOF
  # ___NAME__ must be replaced before __NAME__ (it contains it)
  sed -e "s|___NAME__|_$name|g" \
    -e "s|__NAME__|$name|g" \
    "${values[@]}" "$template" > "$out"
  if [ "$full" = 1 ]; then
    local leftover
    leftover="$(unreplaced_placeholders "$out")"
    if [ -n "$leftover" ]; then
      echo "FAIL: $(basename "$template"): unmapped placeholder(s): $(tr '\n' ' ' <<<"$leftover")" >&2
      return 1
    fi
  fi
}

# Render a template into <outdir>/<kind>/<kind>.spec and echo that path.
render_template_spec() {
  # render_template_spec <template> <outdir>
  local template="$1" outdir="$2" kind
  kind="$(basename "$template" .spec.tpl)"
  mkdir -p "$outdir/$kind"
  render_spec "$template" "$outdir/$kind/$kind.spec" "$kind" 1 || return 1
  printf '%s\n' "$outdir/$kind/$kind.spec"
}

check_spec() {
  # check_spec <spec-file> [name]; spec-content invariants shared by real
  # packages and rendered templates. Prints FAIL lines, returns non-zero.
  local spec="$1" name="${2:-$(basename "$(dirname "$spec")")}" fail=0
  local spec_name version release changelog
  spec_name="$(awk '/^Name:/{print $2; exit}' "$spec")"
  if [ -z "$spec_name" ]; then
    echo "FAIL: $name: missing Name: tag"
    fail=1
  fi

  version="$(awk '/^Version:/{print $2; exit}' "$spec")"
  release="$(awk '/^Release:/{print $2; exit}' "$spec" | sed 's/%{.*//')"
  changelog="$(awk '/^%changelog/{getline; print $NF; exit}' "$spec")"
  [ "$changelog" = "${version}-${release}" ] \
    || { echo "FAIL: $name: changelog entry '$changelog' != Version-Release '${version}-${release}'"; fail=1; }

  # AGENTS.md: never add Epoch (autoupdate: override <version> instead)
  if grep -qE '^Epoch:' "$spec"; then
    echo "FAIL: $name: Epoch is forbidden (use an autoupdate override instead)"
    fail=1
  fi

  # macros from external packages reach the shell literally in mock and die
  # as "fg: no job control" (AGENTS.md): BuildRequire their providers
  if grep -qE '^(%goprep|%go_vendor_license)' "$spec" \
     && ! grep -q '^BuildRequires:.*go-vendor-tools' "$spec"; then
    echo "FAIL: $name: uses %goprep/%go_vendor_license without BuildRequires: go-vendor-tools"
    fail=1
  fi
  # A fetched Go toolchain is not annobin-instrumented: debuginfo processing
  # aborts on an empty debugsource list, so GOTOOLCHAIN=auto always pairs with
  # a nil debug_package (docs/packaging/go.md)
  if grep -q 'GOTOOLCHAIN=auto' "$spec" \
     && ! grep -q '^%global debug_package %{nil}' "$spec"; then
    echo "FAIL: $name: GOTOOLCHAIN=auto without %global debug_package %{nil}"
    fail=1
  fi
  if grep -q '^%cargo_' "$spec" && ! grep -q '^BuildRequires:.*cargo-rpm-macros' "$spec"; then
    echo "FAIL: $name: uses %cargo_* without BuildRequires: cargo-rpm-macros"
    fail=1
  fi
  # vendor-time manifest patches are read from the package dir and shipped as
  # Sources: a missing file or Source would only surface during make_srpm
  local patch_rel
  while read -r patch_rel; do
    [ -n "$patch_rel" ] || continue
    [ -f "$(dirname "$spec")/$patch_rel" ] \
      || { echo "FAIL: $name: cargo-patch '$patch_rel' missing next to spec"; fail=1; }
    awk -v p="$patch_rel" '$1 ~ /^Source[0-9]+:$/ && $2 == p { found=1 } END { exit !found }' "$spec" \
      || { echo "FAIL: $name: cargo-patch '$patch_rel' not declared as a Source"; fail=1; }
  done < <(grep -oE '^#[[:space:]]*cargo-patch:[[:space:]]*[^[:space:]]+' "$spec" \
           | sed -E 's/^#[[:space:]]*cargo-patch:[[:space:]]*//')
  # cc-rs selects g++ for C++ deps, and mock's buildroot ships gcc but not
  # g++ (wordcraft's harfbuzz-subset-sys): a Rust spec that already needs gcc
  # for native code must list gcc-c++ too. Pure-Rust specs stay lean.
  if grep -q '^BuildRequires:.*cargo-rpm-macros' "$spec" \
     && grep -qE '^BuildRequires:.*\<gcc\>' "$spec" \
     && ! grep -qE '^BuildRequires:.*gcc-c\+\+' "$spec"; then
    echo "FAIL: $name: Rust spec BuildRequires gcc without gcc-c++ (C++ build scripts need g++)"
    fail=1
  fi
  # Fedora nodejs is small-icu and Intl.Segmenter().segment() SIGSEGVs
  # without the data subpackage (nodejs/node#51752); a spec that pulls
  # nodejsNN-full-i18n must probe the call in check so the dep is justified
  # and the crash cannot silently return (devcontainers-cli, pi-coding-agent)
  if grep -qE '^BuildRequires:.*full-i18n' "$spec" \
     && ! grep -q 'Intl.Segmenter' "$spec"; then
    echo "FAIL: $name: BuildRequires nodejsNN-full-i18n without an Intl.Segmenter probe"
    fail=1
  fi
  if grep -q '%pyproject_' "$spec" && ! grep -q '^BuildRequires:.*pyproject-rpm-macros' "$spec"; then
    echo "FAIL: $name: uses %pyproject_* without BuildRequires: pyproject-rpm-macros"
    fail=1
  fi
  # %pyproject_wheel shells out to pip even without isolation
  # (docs/packaging/python.md)
  if grep -q '%pyproject_wheel' "$spec" && ! grep -q '^BuildRequires:.*python3-pip' "$spec"; then
    echo "FAIL: $name: uses %pyproject_wheel without BuildRequires: python3-pip"
    fail=1
  fi
  # uv applies upstream's [tool.uv] override-dependencies where pip cannot
  # (hermes-agent's Pillow/browser-harness ResolutionImpossible)
  if grep -q 'uv pip install' "$spec" && ! grep -q '^BuildRequires:.*\<uv\>' "$spec"; then
    echo "FAIL: $name: uses 'uv pip install' without BuildRequires: uv"
    fail=1
  fi
  # desktop-file-validate is not in the minimal buildroot
  if grep -qE '^[[:space:]]*desktop-file-validate' "$spec" \
     && ! grep -q '^BuildRequires:.*desktop-file-utils' "$spec"; then
    echo "FAIL: $name: runs desktop-file-validate without BuildRequires: desktop-file-utils"
    fail=1
  fi
  # %{_fontbasedir} comes from fonts-srpm-macros; installations need the
  # fontpackages ownership tree (templates/font.spec.tpl, nerd-fonts)
  if grep -q '%{_fontbasedir}' "$spec"; then
    grep -q '^BuildRequires:.*fonts-srpm-macros' "$spec" \
      || { echo "FAIL: $name: uses %{_fontbasedir} without BuildRequires: fonts-srpm-macros"; fail=1; }
    grep -q '^Requires:.*fontpackages-filesystem' "$spec" \
      || { echo "FAIL: $name: font payload without Requires: fontpackages-filesystem"; fail=1; }
  fi

  # pip/venv into the buildroot bundles manylinux libs with hashed sonames
  # whose versioned requires nothing provides: uninstallable rpm (AGENTS.md)
  if grep -Eq '(-m venv|pip +install)' "$spec"; then
    grep -q '__requires_exclude' "$spec" \
      || { echo "FAIL: $name: pip/venv install without __requires_exclude for hashed manylinux sonames"; fail=1; }
  fi

  # rpm rejects a changelog date whose weekday doesn't match ("bogus date")
  local centry wk cdate real
  centry="$(awk '/^%changelog/{getline; print; exit}' "$spec")"
  wk="$(awk '{print $2}' <<<"$centry")"
  cdate="$(awk '{print $3, $4, $5}' <<<"$centry")"
  real="$(LC_ALL=C date -d "$cdate" +%a 2>/dev/null || true)"
  if [ -n "$real" ] && [ "$wk" != "$real" ]; then
    echo "FAIL: $name: changelog weekday '$wk' != actual '$real' for '$cdate'"
    fail=1
  fi

  # Undefined macros pass through to scriptlets as literal text (the %__npm /
  # %pyproject_build_wheel failures): expand the spec fully, then flag
  # own-line %tokens that are not sections of THIS spec (sections are the
  # column-0 %lines in the source, so custom sections never false-positive)
  local expanded sections undefined
  expanded="$(rpmspec -P "$spec" 2>/dev/null || true)"
  sections="$(grep -oE '^%[a-zA-Z_][a-zA-Z0-9_]*' "$spec" | tr -d '%' || true)"
  undefined="$(echo "$expanded" | grep -oE '^[[:space:]]+%[a-zA-Z_][a-zA-Z0-9_]*[[:space:]]*$' \
    | tr -d ' %' | sort -u | { grep -vxF -f <(echo "$sections") || true; })"
  if [ -n "$undefined" ]; then
    echo "FAIL: $name: undefined macro in scriptlet: $(echo "$undefined" | head -1)"
    fail=1
  fi

  # rpm < 4.20 (EPEL) expands macros inside comments (including %(shell),
  # which executes): parse may succeed but behavior is corrupted/unsafe.
  # Spell macro names out in prose instead. %{braced} forms are allowed.
  if grep -qE '^\s*#.*[[:space:](>]%[a-zA-Z_][a-zA-Z0-9_]*([^a-zA-Z0-9_{]|$)' "$spec"; then
    echo "FAIL: $name: comment mentions a bare macro token (expanded silently on rpm < 4.20/EPEL)"
    fail=1
  fi

  # install -D requires a FILE destination; a trailing slash fails at build time
  if grep -qE 'install +-([a-zA-Z]*D[a-zA-Z]*|D) +.*[^ ]/ *$' "$spec"; then
    echo "FAIL: $name: install -D with directory destination (needs explicit file path)"
    fail=1
  fi

  # Bundled rpm payloads are laid out upstream: pinning a desktop or icon
  # filename breaks %files on the next app-id rename (opencode-desktop 2.4.4
  # lost ".desktop" in its icon name); glob them in %install and %files
  if grep -qE '^[[:space:]]*rpm2archive ' "$spec"; then
    local bad_pin
    bad_pin="$(
      grep -E '^[[:space:]]*[^#].*usr/share/(applications/[^*]+\.desktop|icons/.*/[^*]+\.(png|svg))' "$spec" || true
      awk '/^%files/{f=1} /^%changelog/{f=0} f' "$spec" \
        | grep -E '^%\{_datadir\}/(applications/[^*]+\.desktop|icons/.*/[^*]+\.(png|svg))' || true
    )"
    if [ -n "$bad_pin" ]; then
      echo "FAIL: $name: bundled payload pins an upstream desktop/icon filename (glob it)"
      fail=1
    fi
  fi

  # Upstream theme install.sh scripts end with gtk-update-icon-cache, which
  # is absent from the minimal buildroot (caches are rpm file triggers).
  if grep -qE '^\s*\./install\.sh' "$spec" && ! grep -q 'gtk-update-icon-cache/d' "$spec"; then
    echo "FAIL: $name: runs ./install.sh but does not strip gtk-update-icon-cache"
    fail=1
  fi

  # Wallpaper collections are blind in a desktop unless its picker finds the
  # payload: GNOME/Budgie list gnome-background-properties XML only, Cinnamon
  # lists cinnamon-background-properties only, MATE lists
  # mate-background-properties only, xfdesktop lists xfce4/backdrops only,
  # Plasma lists kpackages under wallpapers/ only, everything else reads the
  # raw backgrounds/ footprint. All five consumers must ship together.
  if grep -q 'backgrounds/' "$spec" \
    || grep -q 'gnome-background-properties' "$spec" \
    || grep -q '%{_datadir}/wallpapers/' "$spec"; then
    grep -q '%{_datadir}/backgrounds/' "$spec" \
      || { echo "FAIL: $name: wallpaper without a backgrounds/ raw footprint"; fail=1; }
    for consumer in gnome-background-properties cinnamon-background-properties \
      mate-background-properties 'xfce4/backdrops'; do
      grep -q "%{_datadir}/$consumer" "$spec" \
        || { echo "FAIL: $name: wallpaper without %{_datadir}/$consumer entries (invisible in that DE)"; fail=1; }
    done
    # Plasma's chooser only lists kpackages sitting directly under wallpapers/
    # (proven against real packagefinder.cpp findAll: a metadata-less parent
    # dir enqueues its children but marks them in `folders` during the root
    # enumeration, so addPackage() skips them — kpackages nested under a
    # collection dir never appear). One kpackage per image, prefix-named
    # %{name}-<image>/, as plasma-workspace-wallpapers does
    if grep -qE '%\{_datadir\}/wallpapers/%\{name\}/(contents|metadata)' "$spec"; then
      echo "FAIL: $name: nested Plasma kpackage (chooser does not list them; use prefix-named wallpapers/%{name}-<image>/)"
      fail=1
    fi
    grep -q '%{_datadir}/wallpapers/%{name}-' "$spec" \
      || { echo "FAIL: $name: Plasma kpackages not as prefix-named wallpapers/%{name}-<image>/"; fail=1; }
    if ! grep -qE '[0-9]+x[0-9]+' "$spec"; then
      echo "FAIL: $name: KDE kpackage links without WxH resolution names (broken previews)"
      fail=1
    fi
  fi

  # fish plugin installs: vendor dirs are vendor_conf.d/vendor_functions.d/
  # vendor_completions.d — the bare name (a forgotten .d) silently installs
  # to a dead path that %files globs then miss
  if grep -qE 'vendor_(conf|functions|completions)($|[^d.])' "$spec"; then
    echo "FAIL: $name: fish vendor dir without .d suffix"
    fail=1
  fi

  if grep -qE '^Source[0-9]*:.*%(\{_?target_cpu\}|{_?arch\}|npm_arch)' "$spec"; then
    echo "FAIL: $name: Source URLs must not depend on build arch (SRPM builder arch is arbitrary)"
    fail=1
  fi

  # Source hygiene: no floating branch heads (two builds of one Version:
  # differ), and Source0 must derive from a version macro or a commit pin —
  # literal versions rot on the next bump (fish-autopair class) while bump.sh
  # only rewrites Version:/%global tag
  if grep -qE '^Source[0-9]+:.*refs/heads/' "$spec"; then
    echo "FAIL: $name: SourceN points at a floating branch head"
    fail=1
  fi
  local src0
  src0="$(sed -n 's/^Source0:[[:space:]]*//p' "$spec" | head -1)"
  if ! grep -qE '%\{(version|tag|commit|gosource)\}' <<<"$src0" \
     && ! grep -qE '[0-9a-f]{40}' <<<"$src0"; then
    echo "FAIL: $name: Source0 does not reference %{version}/%{tag}/%{commit}"
    fail=1
  fi

  # License text must ship: %license, a macro that installs it
  # (%pyproject_save_files -l / %go_vendor_license_filelist) or a spec comment
  # waiving it (upstream ships no license file — beef/hollywood class)
  if ! grep -q '^%license' "$spec" \
     && ! grep -q '%pyproject_save_files.* -l' "$spec" \
     && ! grep -q '%go_vendor_license_filelist\|%{go_vendor_license_filelist}' "$spec" \
     && ! grep -qi '^# .*no license' "$spec"; then
    echo "FAIL: $name: ships no license text (%license or waiver comment)"
    fail=1
  fi

  # Scriptlets run in a minimal chroot: every interpreter they invoke must be
  # BuildRequired; bash/sh are always present (they run the scriptlet itself).
  local scriptlets tools tool
  scriptlets="$(awk '/^%(build|check|install)$/{f=1;next} /^%[a-zA-Z]/{f=0} f' "$spec")"

  # COPR runs rpmbuild unprivileged: writing to system paths outside
  # %{buildroot} dies with permission denied (the ghostty harfbuzz header case)
  if echo "$scriptlets" \
    | grep -E '(>>>?|(^|[[:space:];&])(install|cp|mv) +|mkdir +-[dp] +)[^|]*[[:space:]]/(usr|etc|opt|var)([[:space:]/]|$)' \
    | grep -qv buildroot; then
    echo "FAIL: $name: scriptlet writes outside the buildroot"
    fail=1
  fi

  tools="$(echo "$scriptlets" | grep -oE '(^|[;&|[:space:]])(python3|node|npm|cargo|go) ' | grep -oE '(python3|node|npm|cargo|go)' | sort -u || true)"
  for tool in $tools; do
    grep -qE "^BuildRequires:.*${tool}\b" "$spec" \
      || { echo "FAIL: $name: '$tool' used in scriptlet but not BuildRequired"; fail=1; }
  done

  # vendor-sources.py tars the vendored crates as vendor-deps/ (plus a
  # git-sources.conf); specs must consume that layout, not a bare "vendor" dir
  if grep -qE '^%cargo_prep -v vendor([[:space:]]|$)' "$spec"; then
    echo "FAIL: $name: uses '%cargo_prep -v vendor' but vendor.tar.zst ships vendor-deps/"
    fail=1
  fi

  # Workspace-member GUI builds (the craft shape: -p member + winit/wgpu
  # dlopen Requires) cannot fit COPR's hard 5 h cap on slow workers at
  # single-unit codegen with full DWARF (pdfcraft F45 11409393 died at
  # exactly 18000 s; vectorcraft with the knobs built the same chroot in
  # ~1 h 10 m): the rustflags knobs are mandatory, and
  # templates/rust.spec.tpl scaffolds them on by default
  if grep -qE '%\{__cargo\} build.* -p ' "$spec" \
     && grep -qE '^Requires:.*libX11' "$spec"; then
    if ! grep -q '^%global rustflags_codegen_units 16' "$spec" \
       || ! grep -q '^%global rustflags_debuginfo 0' "$spec"; then
      echo "FAIL: $name: heavy GUI Rust tree without the rustflags codegen-units/debuginfo knobs (docs/packaging/rust.md)"
      fail=1
    fi
  fi

  # Bundled .rpm payloads must be unpacked with rpm2archive: libarchive
  # (bsdtar) cannot parse RPMv4 containers and old (EL10) cpio misreads
  # payload sizes (broke pear-desktop 3.12.1 and desktop-plus before it)
  if grep -qE '^Source[0-9]+:.*\.rpm' "$spec" \
     && grep -qE '^[[:space:]]*(bsdtar -xf|rpm2cpio)' "$spec"; then
    echo "FAIL: $name: extracts a bundled .rpm with bsdtar/cpio instead of rpm2archive"
    fail=1
  fi

  # zig packages vendor their build.zig.zon closure as zig-pkg.tar.*; the build
  # must consume it hermetically (--system never fetches, unlike zig's flaky
  # http client on COPR builders). Extracting the store needs the zstd CLI
  # (libzstd-devel does not provide /usr/bin/zstd).
  if grep -qE '^Source[0-9]*:.*zig-pkg\.tar' "$spec"; then
    grep -q -- '--system' "$spec" \
      || { echo "FAIL: $name: ships a zig-pkg store but 'zig build' lacks --system"; fail=1; }
  fi
  if grep -qE '^[[:space:]]*[^#[:space:]].*--zstd' "$spec" \
     && ! grep -qE '^BuildRequires:.*\<zstd\>' "$spec"; then
    echo "FAIL: $name: uses 'tar --zstd' without BuildRequires: zstd"
    fail=1
  fi

  return "$fail"
}

check_package() {
  # check_package <pkg-dir>; full package gate: spec invariants plus checks
  # that need the directory (name, local sources, upstream marker)
  local dir="$1" fail=0 name specs spec spec_name
  name="$(basename "$dir")"
  specs=("$dir"/*.spec)
  spec="${specs[0]}"

  if [ ${#specs[@]} -ne 1 ] || [ ! -f "$spec" ]; then
    echo "FAIL: $name: exactly one .spec file is required"
    return 1
  fi

  spec_name="$(awk '/^Name:/{print $2; exit}' "$spec")"
  if [ -n "$spec_name" ] && [ "$spec_name" != "$name" ]; then
    echo "FAIL: $name: spec Name '$spec_name' != directory name"
    fail=1
  fi

  # Mirror rpmbuild's SRPM-time check: every numbered Source whose value is a
  # local filename must exist in the package dir, else COPR fails with "Bad
  # file: ... No such file or directory". URL sources are downloaded and
  # macro-valued ones (%{url}, %{gosource}, %{archivename}) resolve elsewhere,
  # so only expand the locally-known %{name}/%{version} tags; vendor.tar.zst
  # and zig-pkg.tar.* are generated by .copr/Makefile at SRPM time, not stored
  # in git, so they are exempt too.
  local version src file
  version="$(sed -n 's/^Version:[[:space:]]\+//p' "$spec" | head -1)"
  while IFS= read -r src; do
    case "$src" in
      http://*|https://*|ftp://*) continue ;;
      vendor.tar.*|zig-pkg.tar.*) continue ;;
    esac
    file="${src//\%\{name\}/$name}"
    file="${file//\%\{version\}/$version}"
    case "$file" in *'%{'*|__*) continue ;; esac
    [ -f "$dir/$file" ] \
      || { echo "FAIL: $name: references missing local source: $src"; fail=1; }
  done < <(sed -n 's/^Source[0-9]\+:[[:space:]]*//p' "$spec")

  # A package without an upstream marker is a silent never-bump: require a
  # manual-pin note in the spec's leading comment block when the file is absent
  if [ ! -f "$dir/upstream" ] \
     && ! head -8 "$spec" | grep -qiE '^# .*(manual|no tags|no releases|pinned)'; then
    echo "FAIL: $name: has no upstream marker and no manual-pin comment"
    fail=1
  fi

  if [ -f "$dir/upstream" ]; then
    local src_entry
    src_entry="$(cat "$dir/upstream")"
    [[ "$src_entry" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ || "$src_entry" == npm:* \
       || "$src_entry" == gitlab:* || "$src_entry" == codeberg:* || "$src_entry" == forgejo:* \
       || "$src_entry" == tags:* \
       || "$src_entry" =~ ^https?:// ]] \
      || { echo "FAIL: $name: invalid upstream '$src_entry' (expected 'owner/repo', '<forge>:owner/repo', 'npm:<package>' or an URL)"; fail=1; }
    [ -n "$(upstream_home "$src_entry")" ] \
      || { echo "FAIL: $name: upstream '$src_entry' has no mappable homepage"; fail=1; }
  fi

  check_spec "$spec" "$name" || fail=1
  return "$fail"
}

validate_templates() {
  # validate_templates <repo-root> <check|lint>; render every template through
  # the same path new-package uses, then hold it to the shared spec checks and
  # the same rpmlint bar as real packages (lint mode skips the invariant pass)
  local root="$1" mode="${2:-check}" tmp template kind spec fail=0
  tmp="$(mktemp -d)"
  for template in "$root"/templates/*.spec.tpl; do
    kind="$(basename "$template" .spec.tpl)"
    if ! spec="$(render_template_spec "$template" "$tmp")"; then
      fail=1
      continue
    fi
    if [ "$mode" = check ]; then
      check_spec "$spec" "$kind" || fail=1
    fi
    lint_spec "$spec" \
      || { echo "FAIL: template $kind.tpl renders with rpmlint errors" >&2; fail=1; }
  done
  rm -rf "$tmp"
  return "$fail"
}
