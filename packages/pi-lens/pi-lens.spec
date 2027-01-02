# pi coding agent extension: the npm payload (runtime deps vendored at build
# time) installs under the system share dir. pi has no fish-style vendor
# auto-discovery, so each user enables the extension once with
# "pi install /usr/share/pi-coding-agent/extensions/pi-lens"; pi records the
# path and loads it in place, so RPM updates flow without copying.
# Archful (unlike most pi extensions): the vendored deps carry prebuilt
# ELF binaries (ast-grep native bindings and CLI); npm installs the right
# platform packages per build arch, so no manual platform trimming.
%global extdir %{_datadir}/pi-coding-agent/extensions/%{name}

# upstream prebuilt ELFs carry no build ids
%global debug_package %{nil}
%global _missing_build_ids_terminate_build 0
# vendored npm payload ships env-node shebangs and upstream prebuilt binaries
%global __brp_mangle_shebangs %{nil}

ExclusiveArch:  x86_64 aarch64

Name:           pi-lens
Version:        4.9.2
Release:        1%{?dist}
Summary:        Real-time code feedback for the pi coding agent (LSP, linters, analysis)

License:        MIT
URL:            https://github.com/apmantza/pi-lens
Source0:        https://registry.npmjs.org/%{name}/-/%{name}-%{version}.tgz

BuildRequires:  pi-coding-agent
BuildRequires:  nodejs24-npm
Requires:       pi-coding-agent
# lens probes PATH for these before its managed downloads; ast-grep ships
# vendored in node_modules (not in Fedora), so it is not listed here
Recommends:     ruff
Recommends:     typescript

%description
Real-time code feedback for the pi coding agent: LSP diagnostics, linters,
formatters, type checking and structural analysis run on the code the agent
just edited, so the agent sees its own diagnostics and self-corrects.
Includes symbol search, project and module reports, plus a companion skill.

Each user enables this extension once:

    pi install /usr/share/pi-coding-agent/extensions/pi-lens

Pi loads the extension from that path in place; RPM updates apply directly.

%prep
%autosetup -n package
# demo media only
rm -f banner.png banner.svg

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
* Sat Jan 02 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.9.2-1
- Update to 4.9.2

* Thu Dec 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.9.1-1
- Update to 4.9.1

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.9.0-1
- Update to 4.9.0

* Wed Dec 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.8.0-1
- Update to 4.8.0

* Sat Dec 19 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.7.0-1
- Update to 4.7.0

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.6.2-1
- Update to 4.6.2

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.6.1-1
- Update to 4.6.1

* Tue Dec 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.6.0-1
- Update to 4.6.0

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 4.5.3-2
- Print the per-user activation command at install time

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 4.5.3-1
- Initial package
