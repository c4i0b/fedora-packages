# Same packaging as Fedora rawhide's openclaw (npm tarball, /usr/lib layout):
# this COPR copy only exists to be newer and to cover stable/EPEL chroots
Name:           openclaw
Version:        2026.12.27
Release:        1%{?dist}
Summary:        OpenClaw CLI, a personal AI assistant (npm bundle)

License:        MIT
URL:            https://github.com/openclaw/openclaw
Source0:        https://registry.npmjs.org/openclaw/-/openclaw-%{version}.tgz

BuildArch:      noarch

Requires:       nodejs24
BuildRequires:  nodejs24
BuildRequires:  nodejs24-npm

# The npm tarball is not self-contained; remaining deps install at build time.
# env-node shebangs would be mangled to nonexistent /usr/bin/node — skip that BRP.
%global __brp_mangle_shebangs %{nil}

%description
OpenClaw is a personal AI assistant you run on your own devices: one agent,
persistent memory, and the channels you already use. This package ships the
official npm bundle with the openclaw CLI.

%prep
%autosetup -n package

%build
# --legacy-peer-deps: mistralai pins a conflicting peerOptional; --omit=optional
# drops the arch-specific fs-safe native addon (noarch)
export npm_config_cache=%{_builddir}/.npm
%{_bindir}/npm-24 install --omit=dev --omit=optional --ignore-scripts \
    --no-audit --no-fund --legacy-peer-deps

# Complete the postinstall lifecycle marker in-tree so users never trigger it
HOME=%{_builddir} OPENCLAW_FS_SAFE_NATIVE_MODE=off \
    %{_bindir}/node-24 ./openclaw.mjs --version

%install
install -d -m755 %{buildroot}%{_prefix}/lib/node_modules/openclaw
cp -a . %{buildroot}%{_prefix}/lib/node_modules/openclaw/
# the shipped lifecycle marker makes the CLI run postinstall scripts inside
# this (root-owned) tree on first run; completion above only happens when the
# chroot runtime passes the >=24.16 admission, so drop it unconditionally
rm -f %{buildroot}%{_prefix}/lib/node_modules/openclaw/.openclaw-lifecycle-pending

# Upstream tree ships arch payloads: prebuilt binaries in skills/, wasm and
# per-platform dirs in node_modules; drop them all to keep the payload noarch
# (same hygiene as the Fedora rawhide package)
find %{buildroot}%{_prefix}/lib/node_modules/openclaw -type f \
    -exec sh -c 'file -b "$1" | grep -qE "ELF|Mach-O|PE32|WebAssembly" && rm -f "$1"' _ {} \;
for plat in linux-arm64 linux-x64 linux-ia32 darwin-arm64 darwin-x64 win32-arm64 win32-x64; do
    find %{buildroot}%{_prefix}/lib/node_modules/openclaw -type d -name "$plat" \
        -exec rm -rf {} +
done

install -Dpm755 /dev/null %{buildroot}%{_bindir}/openclaw
cat > %{buildroot}%{_bindir}/openclaw <<'EOF'
#!/bin/sh
exec /usr/bin/node-24 %{_prefix}/lib/node_modules/openclaw/openclaw.mjs "$@"
EOF

%check
# Invoke node-24 directly: the wrapper hardcodes the installed path
HOME=%{_builddir} OPENCLAW_FS_SAFE_NATIVE_MODE=off \
    %{_bindir}/node-24 \
    %{buildroot}%{_prefix}/lib/node_modules/openclaw/openclaw.mjs --version

%files
%license LICENSE
%doc README.md
%{_bindir}/openclaw
%{_prefix}/lib/node_modules/openclaw/

%changelog
* Fri Jan 01 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.27-1
- Update to 2026.12.27

* Fri Jan 01 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.26-1
- Update to 2026.12.26

* Thu Dec 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.25-1
- Update to 2026.12.25

* Wed Dec 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.24-1
- Update to 2026.12.24

* Tue Dec 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.23-1
- Update to 2026.12.23

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.22-1
- Update to 2026.12.22

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.21-1
- Update to 2026.12.21

* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.20-1
- Update to 2026.12.20

* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.19-1
- Update to 2026.12.19

* Tue Dec 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.18-1
- Update to 2026.12.18

* Mon Dec 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.17-1
- Update to 2026.12.17

* Sat Dec 19 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.16-1
- Update to 2026.12.16

* Fri Dec 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.15-1
- Update to 2026.12.15

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.14-1
- Update to 2026.12.14

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.13-1
- Update to 2026.12.13

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.12-1
- Update to 2026.12.12

* Tue Dec 15 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.11-1
- Update to 2026.12.11

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.10-1
- Update to 2026.12.10

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.9-1
- Update to 2026.12.9

* Fri Dec 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.8-1
- Update to 2026.12.8

* Thu Dec 10 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.7-1
- Update to 2026.12.7

* Wed Dec 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.6-1
- Update to 2026.12.6

* Tue Dec 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.5-1
- Update to 2026.12.5

* Mon Dec 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.4-1
- Update to 2026.12.4

* Sat Dec 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.3-1
- Update to 2026.12.3

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.2-1
- Update to 2026.12.2

* Wed Dec 02 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.1-1
- Update to 2026.12.1

* Tue Dec 01 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.13-1
- Update to 2026.11.13

* Sun Nov 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.12-1
- Update to 2026.11.12

* Sat Nov 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.11-1
- Update to 2026.11.11

* Wed Nov 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.10-1
- Update to 2026.11.10

* Wed Nov 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.9-1
- Update to 2026.11.9

* Thu Nov 19 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.6-1
- Update to 2026.11.6

* Tue Nov 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.5-1
- Update to 2026.11.5

* Mon Nov 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.4-1
- Update to 2026.11.4

* Tue Nov 10 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.3-1
- Update to 2026.11.3

* Sun Nov 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.2-1
- Update to 2026.11.2

* Thu Nov 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.1-1
- Update to 2026.11.1

* Tue Nov 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.10.10-1
- Update to 2026.10.10

* Thu Oct 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.10.9-1
- Update to 2026.10.9

* Tue Oct 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.10.8-1
- Update to 2026.10.8

* Sat Oct 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.10.7-1
- Update to 2026.10.7

* Thu Oct 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.10.6-1
- Update to 2026.10.6

* Sun Oct 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.10.5-1
- Update to 2026.10.5

* Sat Oct 17 2026 Caio Bruno <cbrunofb@gmail.com> - 2026.10.4-1
- Initial package
