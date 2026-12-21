# pi coding agent extension: the npm payload (runtime deps vendored at build
# time) installs under the system share dir. pi has no fish-style vendor
# auto-discovery, so each user enables the extension once with
# "pi install /usr/share/pi-coding-agent/extensions/pi-subagents"; pi
# records the path and loads it in place, so RPM updates flow without copying.
%global extdir %{_datadir}/pi-coding-agent/extensions/%{name}

Name:           pi-subagents
Version:        0.91.0
Release:        1%{?dist}
Summary:        Subagent delegation and scripted workflows for the pi coding agent
BuildArch:      noarch

License:        MIT
URL:            https://github.com/nicobailon/pi-subagents
Source0:        https://registry.npmjs.org/%{name}/-/%{name}-%{version}.tgz

BuildRequires:  pi-coding-agent
BuildRequires:  nodejs24-npm
Requires:       pi-coding-agent

%description
Single-agent delegation and scripted multi-agent workflows for the pi
coding agent: spawn subagents with their own prompt and scope, run chains
and parallel execution, steer mid-run. Pi is minimal on purpose (no
subagents or plan mode built in); this extension closes that gap and also
ships companion skills and prompts.

Each user enables this extension once:

    pi install /usr/share/pi-coding-agent/extensions/pi-subagents

Pi loads the extension from that path in place; RPM updates apply directly.

%prep
%autosetup -n package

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
%doc README.md CHANGELOG.md
%dir %{_datadir}/pi-coding-agent
%dir %{_datadir}/pi-coding-agent/extensions
%{extdir}

%changelog
* Mon Dec 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.91.0-1
- Update to 0.91.0

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 0.90.0-2
- Print the per-user activation command at install time

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 0.90.0-1
- Initial package
