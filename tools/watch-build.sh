#!/usr/bin/env bash
# Watch in-flight COPR builds until they finish.
# Exit 0 only if every watched build succeeded; 1 if any failed.
# Fails fast: the first chroot that fails ends the watch, without waiting
# for the remaining chroots of the same build (their logs keep building).
#
# usage: watch-build.sh <owner/project> [package] [interval_seconds]
# The watched set is fixed on the first poll (builds submitted later are not
# added), so "green then push then watch" gives a clean signal per iteration.

set -uo pipefail

project="${1:?usage: watch-build.sh <owner/project> [package] [interval]}"
pkg="${2:-}"
interval="${3:-90}"

ownername="${project%%/*}"
projectname="${project#*/}"
api="https://copr.fedorainfracloud.org/api_3/build/list?ownername=${ownername}&projectname=${projectname}"

states() {
  curl -fsSL "$api" | python3 -c "
import json, sys
pkg = '''$pkg'''
watched = set()
items = json.load(sys.stdin).get('items', [])
inflight = []
# only the newest in-flight build per package: a still-running older build
# (e.g. a superseded one being canceled) would otherwise pollute the signal
newest = {}
for b in items:
    name = (b.get('source_package') or {}).get('name', '')
    state = b['state']
    if pkg and name != pkg:
        continue
    # state machine: pending -> starting -> running (srpm) -> importing
    # (srpm handed to the chroots) -> running -> succeeded/failed; a build
    # in the importing state is still in flight (a big vendor.tar.zst can
    # keep it there for a whole poll cycle or more)
    if state in ('pending', 'starting', 'running', 'importing'):
        if name not in newest or b['id'] > newest[name]:
            newest[name] = b['id']
inflight = [(bid, name) for name, bid in newest.items()]
print('\n'.join(f'{i} {n}' for i, n in inflight))
print('IDS ' + ' '.join(str(i) for i in watched | {b for b in newest.values()}))
"
}

# per-build detail plus its chroot states, one "<chroot> <state>" line each;
# prints "FAILED <chroot>" lines so the caller can fail fast on them
build_report() {
  curl -fsSL "https://copr.fedorainfracloud.org/api_3/build/$1" \
    | python3 -c "import json,sys; d=json.load(sys.stdin); sp=d.get('source_package') or {}; print(f\"  {d['id']} {(sp.get('name') or '?'):24} {d['state']}\")" 2>/dev/null \
    || { echo "  $1 ? (deleted mid-watch or API error)"; return; }
  curl -fsSL "https://copr.fedorainfracloud.org/api_3/build-chroot/list?build_id=$1" \
    | python3 -c "
import json, sys
for t in json.load(sys.stdin).get('items', []):
    print(f\"      {t['name']:24} {t['state']}\")
    if t['state'] == 'failed':
        print(f\"FAILED {t['name']}\")
" 2>/dev/null || true
}

watched=""
while true; do
  out="$(states)" || { echo "watch: API error, retrying in ${interval}s" >&2; sleep "$interval"; continue; }
  inflight="$(grep -v '^IDS ' <<<"$out" || true)"
  ids="$(grep '^IDS ' <<<"$out" | cut -d' ' -f2- || true)"

  if [ -z "$watched" ]; then
  # first poll: lock the watched set
    watched="$ids"
    if [ -z "$watched" ]; then
      echo "no builds in flight${pkg:+ for $pkg}"
      exit 0
    fi
  fi

  echo "$(date '+%H:%M:%S')"
  report=""
  for id in $watched; do
    # 2>/dev/null: a build deleted mid-watch makes the API 404 and python
    # would spam a JSONDecodeError traceback before the || fallback runs
    report+="$(build_report "$id" 2>/dev/null)"$'\n'
  done
  grep -v '^$' <<<"$report"

  failed_chroot="$(grep '^FAILED ' <<<"$report" | head -1 | cut -d' ' -f2 || true)"
  if [ -n "$failed_chroot" ]; then
    echo
    echo "fail fast: chroot $failed_chroot failed; not waiting for the rest"
    exit 1
  fi

  # done when none of the watched ids is pending/starting/running anymore
  busy="$(grep -v '^IDS ' <<<"$out" | awk -v ids="$watched" 'BEGIN{split(ids,a," ")} {for(i in a) if ($1==a[i]) print}' | wc -l)"
  [ "$busy" -eq 0 ] && break
  sleep "$interval"
done

echo
echo "watched builds finished:"
rc=0
for id in $watched; do
  state="$(curl -fsSL "https://copr.fedorainfracloud.org/api_3/build/$id" \
    | python3 -c "import json,sys; print(json.load(sys.stdin)['state'])" 2>/dev/null || true)"
  [ -n "$state" ] || state="unknown (deleted mid-watch?)"
  echo "  $id $state"
  [ "$state" = "succeeded" ] || rc=1
done
exit "$rc"
