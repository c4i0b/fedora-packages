# Repo conventions

## Adding a package

- Before adding, check it is not already in Fedora official repos or RPM
  Fusion — query the **oldest stable release**, not only rawhide (packages
  can be retired in rawhide while still shipped in stable); if absent, look
  at how existing COPRs, the AUR or other distros package it for reference
  (especially for source builds) — then adapt to this repo's conventions.
  The reverse also bites: a dependency shipped in stable can be retired from
  rawhide (ccze for hollywood) — check both ends before relying on one.
- Source builds are the priority: `just new-package <name> <kind>` (the valid
  kinds are the `templates/*.spec.tpl` basenames, `source` by default;
  vendoring runs automatically at SRPM time, which has network). The COPR
  project also has build network enabled (`--enable-net on`, see
  `tools/setup-project.sh`), so builds may download self-contained
  toolchains at build time. When adding/converting, reference how existing
  COPRs/distros package the same app.

## `-bin` policy

- `-bin` marks a package we do not build from source (upstream binaries
  shipped as-is); never add it just because a same-named package exists in
  Fedora official.
- `-bin` is justified only by: a bundled runtime that IS the product (e.g.
  Electron apps) or root/hardware build steps (disk images, loop devices).
  State which in a one-line spec comment. If every other distro ships it as
  -bin, that is the signal.
- For payload size investigations (what is structural vs dead weight, and
  whether a prune is worth it), follow `skills/analyze-bin-bloat/SKILL.md`.

## Specs

- **Fix for the long term.** A fix that only survives until the next
  autoupdate is unfinished:
  - repeated constants get one `%global` (zig pin, version floors) — never
    the same literal twice;
  - derive what upstream controls when possible (engines floors from
    `package.json`, zig floors from `build.zig.zon`, globs over hardcoded
    ids/sonames);
  - seds and pattern-matched workarounds carry a `grep -q … || exit 1`
    guard, so drift fails loud at the right line instead of no-oping into a
    far-away error;
  - class knowledge goes to `docs/packaging/` or a template — a spec-local
    comment is a private lesson; and check sibling packages: one member's
    fix usually applies to the whole family.
- BuildRequire every package providing the macros you use (pyproject macros,
  rust-packaging, go-vendor-tools...): an undefined macro reaches the shell
  literally and dies as "fg: no job control". Include build backends too
  (python3-setuptools/python3-wheel) — Fedora builds without isolation.
- When trimming comments from `.spec` files, never remove required headers
  (`Name:`, `Version:`, `Release:`, `Summary:`, `License:`, `URL:`). Some
  templates rely on those tags appearing early; stripping leading comment
  blocks blindly can drop them. Always run `just test` after bulk spec edits.
- Do not gate builds on upstream-shipped metadata quality (e.g.
  appstream/metainfo validation errors in upstream files): validate what we
  generate, not what upstream ships broken.
- Ship shell completions whenever the binary can generate them (see the
  templates); skip when upstream has none — never hand-write them.
- Ship upstream's `NOTICE` (or equivalent notices file) as `%license` when
  the source tree has one; smoke-run any headless CLI the package installs
  in `%check`.
- Glob what upstream controls in `%files` (desktop files, icons, locale
  `.mo`); stable GObject-style ids (metainfo, gschema, dbus, polkit names)
  may stay pinned. When no license text exists upstream, keep a spec
  comment saying so (test.sh waives on it).

## Repo hygiene

- Never commit archives (`*.tgz`, `*.tar.gz` gitignored) — sources are
  downloaded at build time. `just prune-sources` drops untracked
  unreferenced files from package dirs (bounds the CI sources cache);
  `just prune-builds` deletes old COPR builds, keeping only the newest per
  package (dry-run by default).
- Never add Epoch (see [autoupdate.md](autoupdate.md) for overrides).
- Squash/amend + force-push to `main` is acceptable; keep a small clean
  history.
- English only, concise README. In any code (specs, scripts, tools):
  comments only for non-obvious workarounds — never the obvious; full
  context lives in these docs.
