# Packaging quirks — npm

- Electron/prebuilt-`-bin` packages deliberately skip Fedora's
  `Provides: bundled(<lib>)` and bundled-license manifests (FPC exceptions
  are an official-Fedora concept; COPR + `-bin` policy replaces them here).
- A tracker may live in a different ecosystem than Source0: `opencode`
  tracks `npm:@opencode/cli-linux-x64` while Source0 is the git tag tarball
  — works because upstream's CI publishes both atomically; the npm publish
  can lead the tag push by minutes (transient 404, next run heals).
- `nodejsXX` major pins (openclaw, devcontainers-cli, rea-agents) need a
  manual major flip at EOL — a `%global node_major` keeps it one line.
- JS CLIs that shell out to plain `npm` at runtime (pi's package
  install/update flows) must require the unversioned binary by path: the
  provider varies per release (`nodejs-npm` on F43/EPEL, the
  `nodejsXX-npm-bin` family from F44) and a plain nodejsXX require leaves
  the binary missing (pi-coding-agent: "spawn npm ENOENT"). The solver
  completes the file require against the installed major when one exists.

- Fedora nodejs builds are small-icu: `Intl.Segmenter().segment()`
  dereferences a null BreakIterator when no ICU data is present and kills
  the process with SIGSEGV (nodejs/node#51752) — RHEL nodejs ships working
  data, Fedora splits it into `nodejsXX-full-i18n`. Any app whose runtime
  touches Intl.Segmenter (TUIs measuring grapheme width — pi-coding-agent,
  earendil-works/pi#6359) must hard-Require the `-full-i18n` subpackage for
  the wrapped major (exists in every chroot incl. EL10 AppStream) and probe
  the segmenter call in check, so the missing data fails the build rather
  than the first TUI render. A yargs/string-width bump can introduce the
  segmenter into an otherwise working CLI (devcontainers-cli 0.92.0):
  `--help` lays text out through string-width, so a `%check` that smokes
  `--help` is the canary — a segfault there means missing ICU data, not a
  broken release.
- Agent CLIs that probe PATH before self-downloading helper binaries (pi
  resolves fd/fdfind/rg via systemBinaryNames, then falls back to a
  user-level downloader) should hard-Require the distro packages (fd-find,
  ripgrep) so the downloader never runs; on EL10 both live in EPEL.
- Yargs CLIs without a `completion` command still answer
  `--get-yargs-completions`: ship the canonical yargs bash shim (candidates
  come from the binary; never hand-write them) and smoke it in `%check`
  (see devcontainers-cli) — compare the smoke output only after
  `tr '\n' ' '`, since `$(...)` keeps newlines while the expected string is
  space-separated (devcontainers-cli bd7d07c). Only yargs — openclaw/
  rea-agents style custom arg parsers have nothing to generate.
- Apps may ship no GitHub Releases: the `upstream` file supports
  `npm:<package>` tracking. A bundled-`node_modules` tarball is **not
  necessarily complete** (regular `dependencies` may be missing) and can
  carry prebuilt arch binaries/wasm that break a noarch payload —
  smoke-run the CLI from the buildroot in `%check` to catch both. For the
  build-time dependency install, start from the openclaw/rea-agents flag
  set (`--omit=dev --ignore-scripts`, plus `--legacy-peer-deps` where
  peers conflict) and comment every deviation from it.
- JS CLIs may refuse to start below an `engines.node` floor **newer than
  stable Fedora's nodejs** (the floor may only live in updates-testing).
  Gate the `%check` smoke run on the buildroot's node version and derive the
  floor from `package.json` `engines.node` for the wrapped major (fallback
  to a `%global`), so version bumps don't re-break the build; keep the
  protective `Requires: nodejsXX >= 1:<floor>` (epoch 1) without a
  BuildRequires floor (see rea-agents).
- Pi extensions (pi-web-access, pi-subagents, pi-lens, pi-simplify,
  pi-memory; scaffold with the pi-extension template) have no fish-style
  vendor auto-discovery: pi loads extensions only from user/project dirs
  and settings entries. Ship the npm payload (plus node_modules vendored at
  build time when the package declares runtime deps) under
  /usr/share/pi-coding-agent/extensions/<name> and have each user enable it
  once with `pi install <path>` — pi records the path and loads it in
  place, so RPM updates flow through without copying (loading from
  read-only dirs is verified to work). Vendoring uses the openclaw flag set
  plus `--legacy-peer-deps`: the peers (typebox, the pi runtime packages)
  are host-provided by pi, never installed into node_modules. The check
  section runs `pi --list-models` with a scratch agent dir whose settings
  point at the installed tree: pi exits 0 even when an extension fails to
  load, so gate on the "Failed to load extension" stderr marker — no model
  or network needed. Native deps (the @ast-grep class, pi-lens) break
  noarch: drop the noarch tag, add ExclusiveArch and the
  missing-build-ids waiver — npm installs the matching platform optional
  deps per build arch, so no manual platform trimming is needed.
- Tauri source builds need the frontend compiled in `%build`
  before cargo — `npx nx run <app>:build` writes the `frontendDist` the
  tauri-build script embeds — plus `pkgconfig(webkit2gtk-4.1)`, gtk3 and
  libsoup-3. BuildRequire `/usr/bin/npm`, not `npm`: EL10 only ships
  nodejs-npm. npm 11 blocks postinstall scripts, but esbuild/swc pull their
  platform binaries as optional deps, so the Vite build still works; export
  `NX_DAEMON=false` so Nx does not fork a daemon into the build chroot.
  (Notes from artcraft, removed pending a dual-licensed release — kept for
  the next Tauri app.)
- Plain-`cargo` Tauri builds (quiver-launcher) must enable the `custom-protocol`
  feature: tauri's build script sets `dev = !custom-protocol`, and a dev
  build loads the vite `devUrl` (`localhost:<port>`) instead of the bundled
  frontend — blank window, "Could not connect to localhost". `cargo tauri
  build` passes the feature implicitly; a spec must add
  `--features tauri/custom-protocol` itself.
- The pnpm-workspace Tauri shape (quiver-launcher): `pnpm install` at the
  workspace root through npx, build the app member's frontend before cargo,
  and substitute the upstream flatpak metainfo placeholders (version and
  release date) in install. pnpm 10 blocks postinstall scripts by default — a no-op here,
  upstream CI runs the same way. The v4 updater classifies distro installs
  as `Elsewhere` and never self-replaces: no update-guard wrapper needed
  (v3's dotnet package needed one for its in-app updater). The crate can sit
  nested (apps/launcher/src-tauri): vendor-sources.py finds the manifest+
  lock pair, and building from the spec root via `--manifest-path` picks up
  the top-level .cargo config — but cargo anchors target/ at the manifest's
  package root, so the artifact lands at <crate>/target/rpm/ and the prep
  macro's top-level target/release symlink does not apply.
