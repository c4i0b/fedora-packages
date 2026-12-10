# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/heroic/.*$
%global __requires_exclude_from ^%{_libdir}/heroic/.*$

ExclusiveArch:  x86_64 aarch64

Name:           heroic-bin
Version:        2.22.4
Release:        1%{?dist}
Summary:        Open source game launcher for GOG, Epic Games and Amazon Games
Obsoletes:      heroic

License:        GPL-3.0-only
URL:            https://github.com/Heroic-Games-Launcher/HeroicGamesLauncher
Source0:        %{url}/releases/download/v%{version}/Heroic-%{version}-linux-x86_64.rpm
Source1:        %{url}/releases/download/v%{version}/Heroic-%{version}-linux-aarch64.rpm
Source2:        %{url}/raw/refs/tags/v%{version}/COPYING

BuildRequires:  desktop-file-utils

Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver

%description
Heroic is an Open Source Game Launcher for Linux, Windows and macOS. It
launches GOG, Epic Games and Amazon Games titles (native and via Wine/Proton).
Bundles its own Electron runtime.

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
appdir=%{buildroot}%{_libdir}/heroic
install -d "$appdir"
cp -a opt/Heroic/. "$appdir"/
rm -f "$appdir"/resources/app-update.yml

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/heroic <<EOF
#!/bin/sh
exec %{_libdir}/heroic/heroic "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/heroic

# Upstream desktop Exec points into the bundle; rewrite to our wrapper and
# keep upstream's file names (they follow the app id)
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=heroic %U|' "$desktop"
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done

for png in usr/share/icons/hicolor/*/apps/*.png; do
  install -Dpm644 "$png" "%{buildroot}%{_datadir}/icons/hicolor/${png#*hicolor/}"
done

install -pm644 %{SOURCE2} COPYING
cp -a opt/Heroic/LICENSE.electron.txt opt/Heroic/LICENSES.chromium.html .
# Canonical copies are installed as licenses; the bundle copies are
# unreferenced duplicates (no consumer in the ELF or the asar).
rm -f "$appdir"/LICENSE.electron.txt "$appdir"/LICENSES.chromium.html

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license COPYING LICENSE.electron.txt LICENSES.chromium.html
%{_bindir}/heroic
%{_libdir}/heroic/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png


%changelog
* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 2.22.4-1
- Renamed from heroic (upstream binary bundle as-is; bundled runtime is the product, -bin policy)
