---
description: Use when investigating why a -bin package is large or deciding whether pruning its bundled payload is worth it. Generic to any upstream binary, AppImage or runtime copied as-is.
name: analyze-bin-bloat
---

# Analyzing -bin payload size

Scope: packages under the repo's `-bin` policy — an upstream binary or bundle
copied as-is because the bundled runtime IS the product. The job is to separate
structural weight (part of the product) from dead weight (safe to prune), then
say whether the prune pays for itself. Never "fix" size by replacing the
runtime with system libraries or rebuilding it: that voids `-bin`.

## 1. Measure before theorizing

```sh
rpm -q --qf 'installed=%{SIZE}\n' NAME
find <payload dir> -type f -printf '%s %p\n' | sort -rn | head -40
du -sh <payload dir>; du -sh -- <payload dir>/* | sort -hr | head -30
```

Prefer `find -type f` over `rpm -ql | xargs ls -l`: when the file list includes
directories, `ls` dumps their contents and the same sizes appear twice.

Report **disk and download separately**. The RPM payload is compressed, so
they diverge. Read the real compressor when an upstream RPM is available:
`rpm -qp --qf '%{PAYLOADCOMPRESSOR} %{PAYLOADFLAGS}' FILE.rpm`. Proxy with
`zstd -19 -c` (Fedora) or `xz -6 -c` (upstream xz); `gzip -1` is only a quick
upper bound and overestimates savings on repetitive text — a 5 MiB HTML
license cost ~0.16 MiB under zstd but ~1 MiB under gzip in one audit. Already
compressed inputs (`.tar.gz`, `.zip`, most media/WASM) cost their full size in
download. A ~3x installed/download ratio just means the bundle is stored
uncompressed. Label download deltas ESTIMATE unless measured from a built RPM.

Check link counts before claiming a duplicate costs disk: `stat -c '%h %i'`.
AppImage payloads often hardlink a license to the canonical copy — removing one
path changes RPM size accounting but frees no real space.

## 2. Bucket every large item

| Bucket | Typical items | Touchable here? |
|---|---|---|
| Runtime core | One big stripped ELF plus engine resources (Chromium `.pak`, ICU data, locales, SwiftShader, ffmpeg, Vulkan) | No — this is the product |
| App archive | asar, zip, site-packages, compiled JS with `node_modules` | Usually no; parse the index before guessing (for asar, the JSON header after the 16-byte prologue lists per-file sizes, dirs and unpacked flags) |
| Bundled engines/toolchains | Streaming servers, drivers, ML runtimes and models, helper web servers | Only upstream — candidate for first-use download, like agent CLIs |
| Dead weight/duplication | Build source tarballs and patches, docs/tests/examples, `.ts`/`.d.ts` in production bundles, repeated license texts, both-arch payloads | Yes, if unreferenced |

Check debug symbols before blaming them: a `.gnu_debuglink` whose target is not
shipped means the debug file was never installed.

### Recurring patterns by stack

- **Electron from an upstream RPM/deb/AppImage**: runtime ELF ~200–225 MiB,
  Chromium locales ~46 MiB, `LICENSES.chromium.html` ~5–20 MiB, ICU/pak data.
  Locales and asar internals are tier 2/3; a *loose* duplicate notice in the
  payload is tier 1 when a canonical `%license` copy exists and grep finds no
  reference. The same notice may be hardlinked — check inodes first.
- **Platform variants**: `node-gyp-build` tuple dispatch (`linux-x64` vs musl),
  Sharp/argon2/usb prebuilds, `tool/<arch>` trees, Win/Mac `.dll`/`.node` inside
  jars and asars. On a glibc/x86_64-only package, unreachable variants are tier
  1; keep the host variant and the musl one when the selector is dynamic and
  the cost is small. Variants buried inside an archive are tier 2.
- **Development leftovers**: source maps, `.ts`/`.d.ts`, docs/changelogs and
  examples. Loose files with no runtime consumer are tier 1 (grep for both the
  `sourceMappingURL` comment and any read/open call); anything inside an opaque
  archive is tier 2.
- **jpackage/JVM**: `runtime/lib/modules` (jimage) dominates; `ct.sym` is
  javac-only data and removable; multi-OS sqlite-jdbc natives and jlink
  minification are upstream.
- **Debug symbols**: never strip the main Electron/native-image ELF or files
  inside an embedded archive — that corrupts the embedded snapshot (tier 2).
  A *separate* helper ELF (scrcpy/adb/fastboot, libvulkan) is a valid prune when
  binutils is already a BuildRequires and repo precedent exists (hydra): measure
  the real gain by stripping a copy first, and guard the path so drift fails
  loud. An unused *data* file (`ct.sym`) is tier 1 as well.
- **Opaque standalone bundles** (Bun/native-image): one ELF with an embedded
  module graph, no `%install` prune. First-run caches outside the RPM are not
  part of `%{SIZE}`; report them separately.
- **Provenance files** (`source-manifest.json`, checksum manifests) are not
  dead weight. Cached local sources often lag the spec version: mark those
  numbers ESTIMATE and check for drift before trusting a path list.

## 3. Tiers and the worth-it call

| Tier | Action | Gain | Risk | Do it here? |
|---|---|---|---|---|
| 1 | Delete unreferenced build sources; dedupe licenses (keep the copy the app reads plus one canonical `%license`); drop docs/tests/examples | Tens of MiB, both disk and download if inputs are incompressible | Near zero — lines in `%install` | **Yes** |
| 2 | Repack internal archives to drop i18n chunks, source files, optional SDK WASM | Usually small in download (compressed content) | New pinned tool, repack every bump, feature loss | Usually no |
| 3 | Make heavy engines download on first use | Biggest gain: ~30% disk, ~50% download | Product decision, not packaging | Propose upstream |

The floor is runtime core + app archive + one license. Going below it means
rebuilding the runtime or changing framework — not a `-bin` decision.

Rule of thumb: if the gain requires a new build-time tool or removes a feature,
do not do it in this repo. A plain `rm` of a known path is fine if upstream
removing it later just makes the line a harmless no-op; seds and glob-based
workarounds need a `grep -q … || exit 1` guard so drift fails loud.

## 4. Safety checks before deleting

- Grep the bundle and the installed tree for path references, e.g.
  `grep -aoh -E '.{0,80}<path>.{0,80}' <bundle> | head`. No hits is good evidence;
  a path assembled at runtime from config is not — keep it when unsure.
- Keep the copy a UI or updater may read; be conservative rather than clever.
- Check sibling packages: a fix for one member of a family usually applies to
  all of them.
- Fix the class, not the instance: encode recurring knowledge in `tools/test.sh`,
  a template, or this skill; leave only a one-line spec comment for the local
  why. Bare macro tokens in comments fail `just test` on rpm < 4.20 — spell
  macro names out in prose.

## 5. Deliverable

Report a component table (MiB, share, bucket, candidate) and a scenario table
(current / tier 1 / tier 2 / floor, disk and download), plus an explicit
statement of what can only be fixed upstream. Then `just test`, commit, push;
check `just status` for the webhook build without waiting on it. Never run
`just build-local` preemptively. If the build fails, use
`skills/diagnose-copr-failure/SKILL.md`.

Worked example — openbot-bin: an extracted AppImage installed 668 MiB from a
214 MiB download. Tier 1 removed 41 MiB of incompressible build sources and one
5.3 MiB duplicate license → ~622 MiB / ~173 MiB. The ~470 MiB floor is Electron
core + `app.asar` + license; remote desktop (124 MiB), CUA driver (37 MiB) and
voice runtime (35 MiB) are upstream feature decisions, not packaging bugs.
