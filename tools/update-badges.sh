#!/usr/bin/env bash
# Refresh COPR status artifacts:
#   badges/*.json  — shields.io endpoint JSON (per-chroot semaphores, package
#                    count, highlighted package versions)
#   README.md      — the build-status block between the begin/end markers
# Data sources: api_3/monitor (per package x chroot state, attempted version)
# and the chroot repodata primary.xml (published = actually installable
# version; the last failed build never enters the repo).
set -euo pipefail

project="${1:-}"
owner="${project%%/*}"
name="${project#*/}"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=host.sh
source "$root/tools/host.sh"
# shellcheck source=lib.sh
source "$root/tools/lib.sh"
# No args: derive the repo side from the origin remote and the COPR owner
# from COPR_OWNER (same env the justfile honors; default must stay in sync
# with the owner default there)
[ -n "$project" ] || {
  project="${COPR_OWNER:-caiobruno}/${GIT_REPO_CLEAN:-fedora-packages}"
  owner="${project%%/*}"
  name="${project#*/}"
}
# COPR owner/name and the repo identity differ in this repo: badges link to
# raw/web (repo owner) but to the COPR monitor (COPR owner).
github="${2:-${GIT_SLUG}}"
gowner="${github%%/*}"
gname="${github#*/}"

# pkg -> upstream homepage for the README badge links: the `upstream` file
# when it resolves (GitHub/GitLab/Codeberg/forgejo/npm/URL), else the spec's
# URL: tag, else nothing (the badge falls back to our package directory)
links_file="$(mktemp)"
trap 'rm -f "$links_file"' EXIT
for dir in "$root"/packages/*/; do
  pkg="$(basename "$dir")"
  spec=("$dir"/*.spec)
  link=""
  [ -f "$dir/upstream" ] && link="$(upstream_home "$(cat "$dir/upstream")")"
  if [ -z "$link" ] && [ -e "${spec[0]}" ]; then
    link="$(sed -n 's/^URL:[[:space:]]*//p' "${spec[0]}" | head -1 | tr -d '[:space:]')"
  fi
  [ -n "$link" ] && printf '%s\t%s\n' "$pkg" "$link" >>"$links_file"
done

python3 - "$root" "$owner" "$name" "$gowner" "$gname" "$GIT_RAW_BASE" "$GIT_WEB_BASE" "$links_file" <<'PY'
import json, gzip, os, re, sys, time, urllib.request

root, owner, project, gowner, gproject, git_raw_base, git_web_base, links_file = sys.argv[1:9]

links = {}
for line in open(links_file):
    pkg, url = line.rstrip("\n").split("\t", 1)
    links[pkg] = url
base = f"https://download.copr.fedorainfracloud.org/results/{owner}/{project}"
copr = f"https://copr.fedorainfracloud.org/coprs/{owner}/{project}"
raw = f"{git_raw_base}/{gowner}/{gproject}/main/badges"

BADGE_REV = 2  # bump to force GitHub camo to re-fetch every badge URL

retries = 0

def get(url, tries=5):
    # the results CDN (CloudFront -> packages.redhat.com/S3 redirects) drops
    # or mis-serves occasional requests, and runner networking can blip
    # "Network is unreachable" for tens of seconds (seen 2026-11-26 killing
    # the monitor fetch); retry with growing backoff. Each retry is printed
    # (host+path, no cache-buster query) so CDN flakiness is visible in the
    # run log, not just a silent delay
    global retries
    short = re.sub(r"^[a-z]+://", "", url).split("?")[0]
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "update-badges"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            if attempt == tries - 1:
                raise
            retries += 1
            print(f"WARNING: retry {attempt + 1}/{tries} for {short}")
            time.sleep(min(30, 3 * 2 ** attempt))

def fetch_mon():
    return json.loads(get(
        f"https://copr.federainfracloud.org/api_3/monitor"
        f"?ownername={owner}&projectname={project}"
    ))["packages"]

mon = fetch_mon()

def iter_cells():
    for pkg in mon:
        for chroot, c in pkg["chroots"].items():
            yield {"name": pkg["name"], "chroot": chroot, **c}

# ---- per-chroot semaphores -------------------------------------------------
chroots = {}
for cell in iter_cells():
    chroots.setdefault(cell["chroot"], []).append(cell)

def sort_key(c):
    m = re.match(r"fedora-(\d+)", c)
    return (0, int(m.group(1))) if m else ((1, 0) if "rawhide" in c else (2, 0))

# chroot naming is arch-aware: with a single arch per base, names/labels stay
# as today ("fedora 43"); once another arch joins, files and labels
# disambiguate ("fedora-43-aarch64" / "fedora 43 x86_64")
ARCH_RE = re.compile(r"-(x86_64|aarch64|ppc64le|s390x|riscv64)$")

def split_chroot(c):
    m = ARCH_RE.search(c)
    return (c[:m.start()], m.group(1)) if m else (c, "")

arches_by_base = {}
for c in chroots:
    cbase, carch = split_chroot(c)
    arches_by_base.setdefault(cbase, set()).add(carch)

def bname(c):
    base, arch = split_chroot(c)
    return f"{base}-{arch}" if len(arches_by_base[base]) > 1 else base

def label(c):
    base, arch = split_chroot(c)
    txt = (base.replace("fedora-", "fedora ").replace("epel-", "epel ")
               .replace("fedora-rawhide", "rawhide"))
    return f"{txt} {arch}" if len(arches_by_base[base]) > 1 else txt

os.makedirs(f"{root}/badges", exist_ok=True)

# per-badge state transitions since the last refresh (the previous JSONs sit
# in the worktree): what moved is the interesting signal, current state alone
# is already public in the README
changes = []
# any content move (transition, new badge, prune) is a state change too: the
# Updated stamp must move with color/version flips, not only the failures
# table (red: opensuse-packages 2026-12-01 — colors flipped yellow-to-blue
# at 23:11 while the stamp stayed at 09:05 because only the table compared)
content_moved = False

def badge(fname, lbl, message, color):
    global content_moved
    p = f"{root}/badges/{fname}.json"
    old = None
    if os.path.exists(p):
        try:
            d = json.load(open(p))
            old = (d.get("message"), d.get("color"))
        except ValueError:
            pass
    if old != (message, color):
        content_moved = True
        if old is not None:
            changes.append((fname, old, (message, color)))
    with open(p, "w") as f:
        json.dump({"schemaVersion": 1, "label": lbl,
                   "message": message, "color": color}, f)
        f.write("\n")

# non-terminal monitor states; anything else (canceled, unknown) is idle, NOT
# in flight — a subtraction would paint canceled builds yellow forever
INFLIGHT_STATES = frozenset(
    ("waiting", "pending", "starting", "importing", "running"))

# settle phase (env-gated; event-triggered runs only): GitHub's scheduler
# drops scheduled runs for hours (red: 2026-12-02 — every slot missed while
# autoupdate, on an untouched cron, still delivered), so build-wave events
# are the reliable trigger — but they land right as the wave starts. Poll
# until every cell is final (two consecutive quiet polls absorb the
# push-to-schedule gap) so one run captures outcomes, not a mid-wave
# yellow snapshot
settle_min = int(os.environ.get("BADGES_SETTLE_MINUTES", "0"))
if settle_min:
    deadline = time.time() + settle_min * 60
    quiet = 0
    polls = 0
    while time.time() < deadline:
        live = sum(1 for pkg in mon for c in pkg["chroots"].values()
                   if c["state"] in INFLIGHT_STATES)
        polls += 1
        print(f"settle poll {polls}: {live} in-flight cells", flush=True)
        if live == 0:
            quiet += 1
            if quiet >= 2:
                break
        else:
            quiet = 0
        time.sleep(45)
        mon = fetch_mon()

for chroot, cell_list in sorted(chroots.items(), key=lambda kv: sort_key(kv[0])):
    ok = sum(c["state"] == "succeeded" for c in cell_list)
    bad = sum(c["state"] == "failed" for c in cell_list)
    inflight = sum(c["state"] in INFLIGHT_STATES for c in cell_list)
    # ok alone: the packages badge already carries the total; only the color
    # flags failures/in-flight
    msg = str(ok)
    color = "red" if bad else ("yellow" if inflight else "brightgreen")
    badge(bname(chroot), label(chroot), msg, color)

packages = sorted({c["name"] for c in mon})
badge("packages", "packages", str(len(packages)), "blue")

expected = {bname(c) for c in chroots} | set(packages) | {"packages"}
d = f"{root}/badges"
for f in os.listdir(d):
    if f.endswith(".json") and f[:-len(".json")] not in expected:
        os.remove(os.path.join(d, f))
        content_moved = True
        print(f"pruned stale badge: {f}")

# ---- per-package version badges (any succeeded chroot wins) ----------------
# pkg_version is None for fresh/queued builds
latest, attempted, known, has_fail, inflight = {}, {}, {}, set(), set()
ok_count, cell_count = {}, {}

def published_versions(chroot):
    """name -> version of packages actually in the chroot binary repo.
    Returns None when the repodata cannot be fetched/parsed (so callers can
    tell 'fetch failed' from 'package not in repo'); the cache-buster works
    around the results CDN serving stale content."""
    url = f"{base}/{chroot}/repodata/repomd.xml?nc={time.time_ns()}"
    try:
        repomd = get(url).decode()
        href = re.search(r'href="(repodata/[^"]*primary\.xml\.gz)"', repomd).group(1)
        xml = gzip.decompress(
            get(f"{base}/{chroot}/{href}?nc={time.time_ns()}")).decode(errors="replace")
        return dict(re.findall(
            r'<name>([^<]+)</name>.*?<version[^>]*?ver="([^"]+)"', xml, re.S))
    except Exception as e:
        print(f"WARNING: repodata fetch failed for {chroot}: {e}")
        return None

pub_cache = {}
# name -> version actually installable; once a rebuild is submitted the
# monitor stops reporting the previous succeeded state, so the repodata is
# the only source for "last complete build" while one is in flight
published = {}
for chroot in chroots:
    pub_cache.setdefault(chroot, published_versions(chroot) or {})
    for pkg_name, ver in pub_cache[chroot].items():
        published.setdefault(pkg_name, ver)
for c in iter_cells():
    pkg, ver = c["name"], (c["pkg_version"] or "").rsplit("-", 1)[0]
    cell_count[pkg] = cell_count.get(pkg, 0) + 1
    if c["state"] == "succeeded":
        ok_count[pkg] = ok_count.get(pkg, 0) + 1
    if c["state"] == "succeeded" and pkg not in latest:
        latest[pkg] = ver
    if c["state"] == "failed":
        has_fail.add(pkg)
    if c["state"] in INFLIGHT_STATES:
        inflight.add(pkg)
    if c["state"] != "succeeded" and ver:
        # last attempted (failed, canceled or in flight) for the right side
        attempted.setdefault(pkg, ver)
    if ver and pkg not in known:
        known[pkg] = ver
badge_lines = []
url = (f"https://img.shields.io/endpoint?url="
       + raw.replace(":", "%3A").replace("/", "%2F"))
for pkg in packages:
    # red = any chroot failed; yellow = any build live; blue = every chroot
    # succeeded; grey = idle (canceled, no failure). Message convention, same
    # for every state: left side is what is installable, right side the last
    # attempt (in flight, failed or canceled); color carries the outcome.
    # Blue prefers the monitor's succeeded version: repodata can lag right
    # after publishing
    pub = latest.get(pkg) or published.get(pkg, known.get(pkg))
    att = attempted.get(pkg)
    msg = (f"v{pub} → v{att}" if pub and att and pub != att
           else f"v{pub or att or '?'}")
    color = ("red" if pkg in has_fail
             else "yellow" if pkg in inflight
             else "blue" if ok_count.get(pkg) == cell_count.get(pkg)
             else "lightgrey")
    badge(pkg, pkg, msg, color)
    ver = (latest.get(pkg) or attempted.get(pkg) or published.get(pkg)
           or known.get(pkg) or "?")
    gh_pkg_url = f"{git_web_base}/{gowner}/{gproject}/tree/main/packages/{pkg}"
    badge_lines.append(
        f"[![{pkg}]({url}"
        f"%2F{pkg}.json%3Fv%3D{ver}%2Er{BADGE_REV})"
        f"]({links.get(pkg) or gh_pkg_url}/)")

# ---- failures table --------------------------------------------------------
# One line per failing chroot, "label: from → to"; "from" is the version
# still installable there (chroot repodata — a failed build never enters the
# repo), omitted when the chroot has nothing published. Succeeded chroots do
# not appear: the table is about failures.
failed = {}
for c in iter_cells():
    if c["state"] == "failed":
        failed.setdefault(c["name"], []).append(c)

lines = []
for pkg in sorted(failed):
    cells = sorted(failed[pkg], key=lambda c: sort_key(c["chroot"]))
    for c in cells:
        if c["chroot"] not in pub_cache:
            pub_cache[c["chroot"]] = published_versions(c["chroot"])
    if all(pub_cache[c["chroot"]] is None for c in cells):
        # every lookup failed: bare target versions would claim those chroots
        # never published anything; fail the run, keep the previous table
        sys.exit(f"repodata unfetchable for every failing chroot of {pkg}")
    parts = []
    for c in cells:
        ch = c["chroot"]
        att = (c["pkg_version"] or "?").rsplit("-", 1)[0]
        pub = pub_cache[ch].get(pkg)
        parts.append(f"{label(ch)}: {f'{pub} → {att}' if pub else att}")
    build_id = max(c["build_id"] for c in cells)
    lines.append(f"| {pkg} | {'<br>'.join(parts)} "
                 f"| [#{build_id}]({copr}/build/{build_id}/) |")

from datetime import datetime, timezone
ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
if lines:
    body = ("### :x: build failures\n\n"
            "| package | chroots | build |\n"
            "|---|---|---|\n" + "\n".join(lines) + "\n")
    block = body + f"\n*Updated {ts} UTC*\n"
else:
    body = ""
    block = f"*Updated {ts} UTC*\n"

rp = f"{root}/README.md"
readme = open(rp).read()
begin, end = "<!-- build-status begin -->", "<!-- build-status end -->"
import hashlib
def bust(path):
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:8]

chroot_lines = []
chroot_lines.append(
    f"[![packages]({url}"
    f"%2Fpackages.json%3Fv%3D{bust(f'{root}/badges/packages.json')}%2Er{BADGE_REV})"
    f"]({copr}/packages/)")
for chroot in sorted(chroots, key=sort_key):
    b = bname(chroot)
    chroot_lines.append(
        f"[![{label(chroot)}]({url}"
        f"%2F{b}.json%3Fv%3D{bust(f'{root}/badges/{b}.json')}%2Er{BADGE_REV})"
        f"]({copr}/monitor/)")

cbegin, cend = "<!-- chroot-badges begin -->", "<!-- chroot-badges end -->"
if cbegin not in readme or cend not in readme:
    sys.exit("README.md is missing the chroot-badges markers")
head, rest = readme.split(cbegin, 1)
_, tail = rest.split(cend, 1)
readme = f"{head}{cbegin}\n" + "\n".join(chroot_lines) + f"\n{cend}{tail}"

pbegin, pend = "<!-- package-badges begin -->", "<!-- package-badges end -->"
if pbegin not in readme or pend not in readme:
    sys.exit("README.md is missing the package-badges markers")
head, rest = readme.split(pbegin, 1)
_, tail = rest.split(pend, 1)
readme = f"{head}{pbegin}\n" + "\n".join(badge_lines) + f"\n{pend}{tail}"

if begin not in readme or end not in readme:
    sys.exit("README.md is missing the build-status markers")
head, rest = readme.split(begin, 1)
_, tail = rest.split(end, 1)
# the "updated" note is a last-STATE-CHANGE timestamp: only rewrite the block
# when the status itself changed — the failures table OR any badge content
# (color/version flip, new badge, prune) — so refreshes with no change do not
# commit
current = rest.split(end, 1)[0]
def essence(t):
    # drop the whole markdown timestamp line; a bare text sub would leave
    # stray '*' making every refresh look like a state change
    t = re.sub(r"^.*Updated [0-9-]+ [0-9:]+ UTC( automatically by GitHub Actions)?.*$",
               "", t, flags=re.M)
    return "\n".join(l for l in t.split("\n") if l.strip()).strip()
# unchanged status keeps its existing timestamp; the chroot/package blocks are
# still rebuilt, so a plain file diff decides whether anything gets written
if essence(current) == essence(body) and not content_moved:
    print("build-status unchanged; keeping the existing timestamp")
    readme = f"{head}{begin}\n{current.lstrip()}{end}{tail}"
else:
    readme = f"{head}{begin}\n{block.rstrip()}\n{end}{tail}"
if readme != open(rp).read():
    open(rp, "w").write(readme)
print(f"badges refreshed: {len(chroots)} chroots, {len(packages)} packages, "
      f"{len(failed)} failing, retries={retries}")

summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a") as f:
        f.write("## badges\n\n")
        if changes:
            f.write("| badge | before | after |\n|---|---|---|\n")
            for name, old, new in changes:
                f.write(f"| {name} | {old[0]} ({old[1]}) | "
                        f"{new[0]} ({new[1]}) |\n")
        else:
            f.write("no changes since last refresh\n")
        f.write("\n")
PY
