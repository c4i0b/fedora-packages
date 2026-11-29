# pi coding agent extension: the plain npm payload installs under the system
# share dir (no runtime deps to vendor). pi has no fish-style vendor
# auto-discovery, so each user enables the extension once with
# "pi install /usr/share/pi-coding-agent/extensions/pi-simplify"; pi records
# the path and loads it in place, so RPM updates flow without copying.
%global extdir %{_datadir}/pi-coding-agent/extensions/%{name}

Name:           pi-simplify
Version:        0.2.3
Release:        2%{?dist}
Summary:        Code review of recent changes for the pi coding agent
BuildArch:      noarch

License:        MIT
URL:            https://github.com/MattDevy/pi-extensions
Source0:        https://registry.npmjs.org/%{name}/-/%{name}-%{version}.tgz

BuildRequires:  pi-coding-agent
Requires:       pi-coding-agent

%description
A pi coding agent extension that reviews recently changed code for
clarity, consistency and maintainability after a task: a passive reviewer
that flags unnecessary complexity before the human git diff.

Each user enables this extension once:

    pi install /usr/share/pi-coding-agent/extensions/pi-simplify

Pi loads the extension from that path in place; RPM updates apply directly.

%prep
%autosetup -n package

%build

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
# no license file ships in the npm tarball; MIT is declared in package.json
# and in the source repository
%doc README.md
%dir %{_datadir}/pi-coding-agent
%dir %{_datadir}/pi-coding-agent/extensions
%{extdir}

%changelog
* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 0.2.3-2
- Print the per-user activation command at install time

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 0.2.3-1
- Initial package
