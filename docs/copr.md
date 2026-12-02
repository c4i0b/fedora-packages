# COPR integration

The GitHub repo is the source of truth: COPR clones it, produces SRPMs via
`.copr/Makefile` and rebuilds packages through a webhook on every push. There
is no CI-side building.

## CI workflow roles

The pipeline shape is bump → gate → (builder pulls) → report; workflow
names follow it (file name always equals `name:`):

- `autoupdate` — scheduled version bumps.
- `validate` — the git-side gate (PR/push): invariants, SRPM pre-flight.
- `ci-image` — builds and pushes the pre-baked CI container (ghcr) the
  other jobs run in; weekly rebuild keeps base and packages fresh.
  Bootstrap note: the first publish ends with one manual step — flip the
  package to public in its settings (the CI token can push but cannot
  change visibility, and job `container:` pulls carry no token).
- (delivery) — none: COPR pulls via webhook on push.
- `badges` — status-artifact refresh. `just badges` does the same locally
  (README blocks, timestamp and failure table).
- `auto-merge` — Dependabot PRs for Actions updates (pinned SHAs included),
  YAML-validated, merged after validate's checks (paths-skipped PRs have
  none and merge immediately).

Generic workflow conventions (pinned SHAs, bash-invoked scripts, timeouts,
concurrency, push-retry, GITHUB_TOKEN semantics) live in the
gh-actions-conventions skill. `just analyze-logs [workflow] [days] [pattern]`
digests CI log telemetry (rate summaries) from recent runs.

## make_srpm contract

- COPR invokes `make -f .copr/Makefile srpm outdir=... spec=...` with cwd in
  the package directory and `spec=` pointing at the **subdirectory**, not the
  .spec file. The Makefile resolves both — do not simplify it away.
- The SRPM builder chroot has an **arbitrary architecture** (aarch64
  observed). Source URLs must never depend on the build arch: ship one
  `Source` per arch and select with `%ifarch` in `%prep` (see any -bin
  package).
- `_disable_source_fetch 0` is what lets rpmbuild download URL sources
  (COPR sets it; the Makefile defines it for local parity).

## Webhook semantics (verified in COPR source code)

- A push rebuilds a package **only if the commit touches files under its
  `packages/<name>/` directory**. Empty commits trigger nothing.
- Renaming a package leaves the old COPR package row behind: badges keep
  regenerating it (dead `packages/<old>/` link) while its stale RPMs keep
  being served. Delete the row with
  `copr-cli delete-package <project> --name <old>` — the new spec's
  `Obsoletes` swaps installed users on upgrade — then `just badges`.
- The webhook reacts to push events on **any ref** — a push of a side
  branch that touches packages builds them too. Deliverable pushes must
  touch `packages/` exactly once (that is why autoupdate keeps its bump
  branch local and pushes only the ff-merge to main).
- Pushes made with GITHUB_TOKEN trigger the COPR webhook but do NOT
  re-trigger GitHub Actions workflows — a direct bot push to main skips
  every GitHub-side gate yet still delivers, so autoupdate gates in-job
  and merges the exact gated SHA (gh-actions-conventions rule 11).
- Webhook is push events only, `application/json`, obtained from COPR
  Settings → Integrations.

## Build validation policy

- COPR is the only build validator: on new or changed packages, `just test`
  locally and push — the webhook builds.
- Never run `just build-local` preemptively; reserve it for when a COPR
  failure log is inconclusive and the build must be reproduced (mock runs
  with network, matching the project; rawhide + oldest stable by default).
- Do not block waiting for COPR builds. Continue working and check
  `just status` / `just watch` when finishing a task if any build is still
  unconfirmed.
- When a COPR build fails: follow the `diagnose-copr-failure` skill
  (`skills/diagnose-copr-failure/SKILL.md`) to fetch and read the builder
  log, fix, push. If the same class of failure bites twice, encode it as an
  invariant in `tools/test.sh`, a template, or a one-line comment — fix the
  class, not just the instance.
- When fixing a failed build, do not bump Release/changelog if that build
  never completed (a failed build never delivered the version).
- When a package cannot build on a chroot the project ships (build dep
  missing in EPEL): the spec comment is not enough — restrict the COPR
  package with `edit-package-scm --chroot-denylist 'epel-*'` (same flags
  as `just add-package`) and delete any stale failed build of that chroot
  (`delete-build`), else the monitor keeps a red row from the old spec
  forever (red: quiver-launcher 4.0.0, epel pinned to the failed
  pre-rewrite .NET build while all Fedora chroots were green). When EPEL
  later gains the dependency, clear the denylist (pass an empty
  `--chroot-denylist ''`), drop the spec comment and rebuild — that is
  how quiver-launcher and limusic returned to epel once webkit2gtk4.1
  landed there.
- `just setup` (create/update the COPR project) includes the latest EPEL
  chroot; there is no auto-branching there — re-run it after a major EPEL
  release, then poke builds once (adding a chroot rebuilds nothing).
- When `fedora-review` is enabled on the project, builds run slower than
  usual — that is expected, not a hang.
