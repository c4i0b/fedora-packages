# Automatic updates

Schedule slots are sized from measured bump yield per slot (90 days of
run history, catch-up runs excluded), not even spacing; the same slots
apply repo-family-wide (opensuse-packages). Badges refresh on their own
cadence, read it in `.github/workflows/badges.yml` (scheduled runs plus
event-driven refresh when autoupdate/auto-merge/validate complete).

- `packages/<name>/upstream` selects the tracker: `owner/repo` → GitHub
  Releases latest (leading `v` stripped), `tags:owner/repo` → latest git tag
  via `ls-remote` (tags-only repos, any forge, zero API quota) or
  `npm:<package>` → npm dist-tag `latest`.
- Resolution lives in `.github/scripts/resolve.py`; `autoupdate.sh` only
  orchestrates (branch, commits, gate). Tag selection is strict-first:
  plain `v<version>` tags win, component tags like `vscode-v1.0.0` or
  ghostty's `vt-1.0.0` only feed a fallback pass (mixed-tag repos:
  anomalyco/opencode, jdx/mise, Faugus/faugus-launcher). A downgrade guard
  (`sort -V` against the spec Version) blocks publish-ordered
  `releases/latest` surprises — never remove it without replacing it.
  The pure selection logic is unit-tested in `tools/tests/` (real tag
  lists as fixtures, no network); `tools/test.sh` runs the suite inside
  the gate because the SRPM gate alone would happily build a
  semantically wrong bump whose tarball exists.
- JSON responses are parsed with `json.loads` in the resolver (the old
  `grep -oE` trick died with the bash version; do not resurrect it).
- Before a candidate bump is written to a branch, every `SourceN` URL whose
  path contains `%{version}`/`%{tag}` is HEAD-probed (`resolve.py`): a new
  release can exist while its spec-named asset does not (levyra-bin 3.2.10
  shipped APK/Windows only, so `LEVYRA-Linux-…-x64.rpm` 404'd and the in-job
  gate failed). A definitive 404/410 skips that one package with a
  `::warning::[asset-missing]` and an `ASSET`/`SKIP` stat line — counted as
  `asset_skips` in `[rate-summary]` — instead of turning every bump in the
  run red. Only 404/410 skip; throttled (403/429, retried) or other
  inconclusive probes are left to the SRPM gate. `rpm_version()` must stay
  in sync with bump.sh's `-`/space sanitization. Keep this preflight pure
  logic unit-tested in `tools/tests/` (real spec shapes, no network).
- Scheduled multiple times per day (see `autoupdate.yml` for the cron); an
  in-script empty-commit keepalive (only after 45 idle days) defeats
  GitHub's 60-day inactivity rule — do not use keepalive-workflow actions
  (the popular one is ToS-blocked and breaks workflows). The workflow checks
  out `ref: main`, never the event SHA: a delayed/re-run `schedule` carries
  a stale `GITHUB_SHA` (commit at queue time), and replaying it would re-bump
  releases already fixed on main — a stale 2026-12-09 cycle bumped
  levyra-bin to 3.2.10 (no Linux asset) and its pushed gate-failure branch
  fired a red COPR build. The ff-only merge still guards a main that moves
  during the gate.
- Renovate was evaluated and rejected — do not reintroduce without
  discussion.
- One push per bump: the COPR webhook fires on pushes of any ref, so the
  bump branch is never pushed pre-gate (the workflow publishes it only
  when the gate fails, for inspection). Pushing it would build every
  bumped package twice (branch push + merge push).
- To skip or downgrade a release: never add Epoch; push a commit message
  `autoupdate: override <version>` on the package (the bot respects it).
- No `upstream` file = manual pin. Legitimate when the forge has no
  parseable tags/releases or tracking would mis-bump (version-scheme
  mismatch, feature bands); say so in a leading spec comment. Current
  manual-update packages: asleap, ccze, cozette-fonts, crunch,
  press-start-2p-fonts, aesthetic-wallpapers, dotnet-msft, fish-hydro,
  fish-z, hostapd-wpe, unimatrix, wezterm. Floating branch-head URLs are
  never acceptable — pin a commit (`%global commit`).
