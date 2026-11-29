# pi coding agent extension: the npm payload (runtime deps vendored at build
# time when the vendor bcond is on) installs under the system share dir.
# pi has no fish-style vendor auto-discovery, so each user enables the
# extension once with "pi install <path below>"; pi records the path and
# loads it in place, so RPM updates flow through without copying.
%global extdir %{_datadir}/pi-coding-agent/extensions/%{name}

# flip to bcond_without when the upstream package.json lists runtime deps
%bcond_with vendor

%if %{with vendor}
%global debug_package %{nil}
# vendored npm payload ships env-node shebangs and upstream prebuilt binaries
%global __brp_mangle_shebangs %{nil}
%endif

Name:           __NAME__
Version:        __VERSION__
Release:        1%{?dist}
Summary:        __SUMMARY__
BuildArch:      noarch

License:        __LICENSE__
URL:            __URL__
Source0:        __SOURCE0__

BuildRequires:  pi-coding-agent
%if %{with vendor}
BuildRequires:  nodejs24-npm
%endif
Requires:       pi-coding-agent

%description
__SUMMARY__

Each user enables this extension once:

    pi install /usr/share/pi-coding-agent/extensions/__NAME__

Pi loads the extension from that path in place; RPM updates apply directly.

%prep
%autosetup -n package

%build
%if %{with vendor}
# --legacy-peer-deps is the one deviation from the openclaw flag set: the
# peers (typebox and the pi runtime packages) are host-provided by pi
export npm_config_cache=%{_builddir}/.npm
%{_bindir}/npm-24 install --omit=dev --ignore-scripts --no-audit --no-fund --legacy-peer-deps
%endif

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
# pi has no system-wide auto-discovery; dnf prints the activation hint
# (the user runs it once, then loads persist across updates)
echo "Enable this extension for your user with:"
echo "    pi install %{extdir}"

%files
%license __LICENSEFILE__
%doc README.md
%dir %{_datadir}/pi-coding-agent
%dir %{_datadir}/pi-coding-agent/extensions
%{extdir}

%changelog
* __DATE__ __PACKAGER__ - __VERSION__-1
- Initial package
