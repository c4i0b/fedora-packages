# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/opencode-desktop/.*$
%global __requires_exclude_from ^%{_libdir}/opencode-desktop/.*$

ExclusiveArch:  x86_64 aarch64

Name:           opencode-desktop-bin
Version:        2.6.1
Release:        1%{?dist}
Summary:        Desktop app for OpenCode, the open source AI coding agent (Electron)
Obsoletes:      opencode-desktop

License:        MIT
URL:            https://opencode.ai
Source0:        https://github.com/anomalyco/opencode/releases/download/v%{version}/opencode-desktop-linux-x86_64.rpm
Source1:        https://github.com/anomalyco/opencode/releases/download/v%{version}/opencode-desktop-linux-aarch64.rpm
Source2:        https://raw.githubusercontent.com/anomalyco/opencode/v%{version}/LICENSE

BuildRequires:  desktop-file-utils

Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver
Recommends:     opencode

%description
Official desktop application (beta) for OpenCode, the open source AI coding
agent. Bundles its own Electron runtime.

%prep
%setup -T -q -c
# libarchive/bsdtar cannot parse RPMv4 payloads and old (EL10) cpio
# misreads payload sizes; rpm2archive streams a tar on every rpm version
%ifarch x86_64
rpm2archive %{SOURCE0} > payload.tgz
%else
rpm2archive %{SOURCE1} > payload.tgz
%endif
tar -xzf payload.tgz

%build

%install
appdir=%{buildroot}%{_libdir}/opencode-desktop
install -d "$appdir"
cp -a opt/OpenCode/. "$appdir"/
rm -f "$appdir"/resources/app-update.yml
# duplicate license notices: canonical copies are shipped at the buildroot root
rm -f "$appdir"/LICENSE.electron.txt "$appdir"/LICENSES.chromium.html

# Upstream renamed the bundled executable in 2.4 (ai.opencode.desktop ->
# ai.opencode); take it from the desktop entry so the next rename is free
appbin="$(sed -n 's|^Exec=/opt/OpenCode/\([^ "]*\).*|\1|p' usr/share/applications/*.desktop | head -n1)"
if [ -z "$appbin" ] || [ ! -x "opt/OpenCode/$appbin" ]; then
  echo "cannot resolve the bundled executable from upstream desktop entries" >&2
  exit 1
fi

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/opencode-desktop <<EOF
#!/bin/sh
exec %{_libdir}/opencode-desktop/$appbin "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/opencode-desktop

# Upstream desktop Exec points into the bundle; rewrite to our wrapper and
# keep upstream's file names (they follow the app id)
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=opencode-desktop %U|' "$desktop"
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done

for png in usr/share/icons/hicolor/*/apps/*.png; do
  install -Dpm644 "$png" "%{buildroot}%{_datadir}/icons/hicolor/${png#*hicolor/}"
done

# Upstream-shipped metainfo; validated upstream, not gated here
install -Dpm644 usr/share/metainfo/ai.opencode.desktop.metainfo.xml \
  %{buildroot}%{_datadir}/metainfo/ai.opencode.desktop.metainfo.xml

install -pm644 %{SOURCE2} LICENSE
cp -a opt/OpenCode/LICENSE.electron.txt opt/OpenCode/LICENSES.chromium.html .

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE LICENSE.electron.txt LICENSES.chromium.html
%{_bindir}/opencode-desktop
%{_libdir}/opencode-desktop/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png
%{_datadir}/metainfo/ai.opencode.desktop.metainfo.xml


%changelog
* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.6.1-1
- Update to 2.6.1

* Thu Dec 10 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.5.1-1
- Update to 2.5.1

* Wed Dec 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.5.0-1
- Update to 2.5.0

* Tue Dec 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.6-1
- Update to 2.4.6

* Sat Dec 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.5-1
- Update to 2.4.5

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.4-1
- Update to 2.4.4

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 1.19.6-1
- Renamed from opencode-desktop (upstream binary bundle as-is; bundled runtime is the product, -bin policy)
