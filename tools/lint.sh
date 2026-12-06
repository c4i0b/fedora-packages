#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib.sh
source "$root/tools/lib.sh"

# args restrict linting to those packages (CI validates only what changed);
# no args lints everything
fail=0

# Repo gate: committable content should stay below 5 MB.
# Large fetched payloads are allowed when ignored by Git.
while IFS= read -r -d '' f; do
  size=$(stat -c%s "$f")
  [ "$size" -gt $((5*1024*1024)) ] || continue

  # Distinguish ignored files (exit 0), non-ignored files (exit 1),
  # and actual Git errors (exit >1).
  if git -c safe.directory="$root" -C "$root" check-ignore -q -- "$f"; then
    continue
  else
    rc=$?
    if [ "$rc" -ne 1 ]; then
      echo "FAIL: git check-ignore failed (exit $rc): $f" >&2
      fail=1
      continue
    fi
  fi

  echo "FAIL: oversize payload $f ($(($size/1024/1024)) MB, >5 MB ceiling, committable — GH001 at push)" >&2
  fail=1
done < <(find "$root/packages" -type f -print0)

if [ "$#" -gt 0 ]; then
  for name in "$@"; do
    for spec in "$root"/packages/"$name"/*.spec; do
      [ -f "$spec" ] || { echo "FAIL: no spec for $name" >&2; fail=1; continue; }
      lint_spec "$spec" || fail=1
    done
  done
  exit "$fail"
fi

for spec in "$root"/packages/*/*.spec; do
  lint_spec "$spec" || fail=1
done

exit "$fail"
