# pi coding agent extension: the npm payload (runtime deps vendored at build
# time) installs under the system share dir. pi has no fish-style vendor
# auto-discovery, so each user enables the extension once with
# "pi install /usr/share/pi-coding-agent/extensions/pi-web-access"; pi
# records the path and loads it in place, so RPM updates flow without copying.
%global extdir %{_datadir}/pi-coding-agent/extensions/%{name}

Name:           pi-web-access
Version:        0.49.0
Release:        1%{?dist}
Summary:        Web access tools for the pi coding agent (search, fetch, PDF, YouTube)
BuildArch:      noarch

License:        MIT
URL:            https://github.com/nicobailon/pi-web-access
Source0:        https://registry.npmjs.org/%{name}/-/%{name}-%{version}.tgz

BuildRequires:  pi-coding-agent
BuildRequires:  nodejs24-npm
Requires:       pi-coding-agent
# spawned from PATH for local video analysis / frame extraction; yt-dlp for
# YouTube transcripts (unmet Recommends are skipped by dnf, e.g. ffmpeg in
# official Fedora comes from RPM Fusion only)
Recommends:     ffmpeg
Recommends:     yt-dlp

%description
Web search, URL fetching with readable extraction, GitHub repository
cloning, PDF extraction, YouTube video understanding and local video
analysis for the pi coding agent. Supports around 40 search providers
(DuckDuckGo needs no API key; Brave, Tavily, Kagi, Perplexity, SearXNG,
Jina, TinyFish and more with keys).

Each user enables this extension once:

    pi install /usr/share/pi-coding-agent/extensions/pi-web-access

Pi loads the extension from that path in place; RPM updates apply directly.

%prep
%autosetup -n package
# demo media only (the pi manifest links the video at upstream, not here)
rm -f banner.png pi-web-fetch-demo.mp4

%build
# --legacy-peer-deps is the one deviation from the openclaw flag set: the
# peers (typebox and the pi runtime packages) are host-provided by pi
export npm_config_cache=%{_builddir}/.npm
%{_bindir}/npm-24 install --omit=dev --ignore-scripts --no-audit --no-fund --legacy-peer-deps

%install
install -d %{buildroot}%{extdir}
cp -a . %{buildroot}%{extdir}/

%check
# pi exits 0 even when extension loading fails, so gate on the stderr marker
# (no model or network needed; exercises the same settings.json activation
# path a user gets from "pi install")
checkhome=%{_builddir}/pi-ext-check
install -d "$checkhome/agent"
printf '{"packages":["%{buildroot}%{extdir}"]}\n' > "$checkhome/agent/settings.json"
HOME="$checkhome" PI_CODING_AGENT_DIR="$checkhome/agent" timeout 120 pi --list-models \
    >/dev/null 2>"$checkhome/err" || true
if grep -q "Failed to load extension" "$checkhome/err"; then
    cat "$checkhome/err" >&2
    exit 1
fi

%post
echo "Enable this extension for your user with:"
echo "    pi install %{extdir}"

%files
%license LICENSE
%doc README.md
%dir %{_datadir}/pi-coding-agent
%dir %{_datadir}/pi-coding-agent/extensions
%{extdir}

%changelog
* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.49.0-1
- Update to 0.49.0

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 0.48.0-2
- Print the per-user activation command at install time

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 0.48.0-1
- Initial package
