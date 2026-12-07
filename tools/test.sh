#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib.sh
source "$root/tools/lib.sh"

fail=0

# Never commit source archives or font binaries; they are downloaded at build time
while IFS= read -r archived; do
  echo "FAIL: committed archive: $archived"
  fail=1
done < <(git -C "$root" ls-files 'packages/*' | grep -E '\.(tgz|tar\.gz|tar\.xz|tar\.bz2|tar\.zst|zip|src\.rpm|ttf|otf|ttc|woff2)$' || true)

# rpmbuild downloads Source0 into the package dir when a local srpm build
# fails; the leftovers have no extension, so sniff tracked payload types
while IFS= read -r payload; do
  echo "FAIL: committed binary payload (extensionless): $payload"
  fail=1
done < <(git -C "$root" ls-files 'packages/*' | while IFS= read -r f; do
    case "$f" in *.*) continue ;; esac
    case "$(file -b --mime-type "$root/$f")" in
      application/*|font/*|image/*) echo "$f" ;;
    esac
  done)

# Wrapper/helper scripts shipped as package sources must parse
while IFS= read -r script; do
  if ! sh -n "$script" >/dev/null 2>&1; then
    echo "FAIL: sh -n $script" >&2
    fail=1
  fi
done < <(git -C "$root" ls-files 'packages/*' | grep -vE '\.(spec|patch|txt|md|toml|json|desktop|service|svg|png|metainfo.xml|appdata.xml)$' \
  | while IFS= read -r f; do
    head -c2 "$root/$f" 2>/dev/null | grep -q '#!' && echo "$f"
  done)

# autoupdate resolver selection logic is pure and offline: run its unit
# suite in the gate so a resolver regression cannot reach main silently
# (the SRPM gate would happily build a semantically wrong bump)
if ! ( cd "$root" && python3 -m unittest discover -s tools/tests -p 'test_*.py' -q ); then
  echo "FAIL: resolver unit suite" >&2
  fail=1
fi

# host.sh must parse every remote syntax the repo may use (a past regression
# silently dropped the owner and every host-dependent tool died on "/repo")
# shellcheck source=host.sh
source "$root/tools/host.sh"
while IFS='|' read -r url host owner repo; do
  host_detect "$url"
  if [ "$GIT_HOST/$GIT_OWNER/$GIT_REPO" != "$host/$owner/$repo" ]; then
    echo "FAIL: host.sh parsed '$url' as $GIT_HOST/$GIT_OWNER/$GIT_REPO (expected $host/$owner/$repo)" >&2
    fail=1
  fi
done <<'EOF'
https://github.com/o/r.git|github.com|o|r
git@github.com:o/r.git|github.com|o|r
https://gitlab.com/group/sub/r.git|gitlab.com|sub|r
ssh://git@codeberg.org:2222/o/r.git|codeberg.org|o|r
https://github.com/o/r|github.com|o|r
EOF

# autoupdate tag resolution must keep its shape: the resolver's prefix-strip
# sed + digit-shape guard (autoupdate.sh tags: pass and line-144 normalize)
# reject ghostty's vt-*, jethrokuan/z's '<2.7.0' and desktop-plus's
# 'worktree-release', strip openai/codex's rust-v prefix, and pass plain and
# date-shaped tags through — table mirrors the live tag lists of those repos
while IFS='|' read -r tag expected; do
  t="$(sed -E 's/^.+-v([0-9])/\1/' <<<"$tag")"
  if [[ "${t#v}" =~ ^[0-9][A-Za-z0-9._+~-]*$ ]]; then got="${t#v}"; else got=""; fi
  if [ "$got" != "$expected" ]; then
    echo "FAIL: tag '$tag' resolved as '$got' (expected '$expected')" >&2
    fail=1
  fi
done <<'EOF'
v1.4.0|1.4.0
1.19.6|1.19.6
vt-1.0.1|
vscode-v1.0.0|1.0.0
rust-v0.163.0|0.163.0
<2.7.0|
2026.09.10|2026.09.10
worktree-release|
EOF

# tracked dirs only: the CI sources-cache restore can leave phantom dirs
# from renamed packages (archives, no spec) next to the checkout
while IFS= read -r dir; do
  check_package "$dir" || fail=1
done < <(package_dirs)

# Templates must render into conforming packages: fill every placeholder with
# dummy values and run the same shared spec checks and rpmlint bar as real
# packages, so scaffolds can never drift from the standard.
validate_templates "$root" check || fail=1

[ "$fail" -eq 0 ] && echo "all package invariants OK" || exit 1
