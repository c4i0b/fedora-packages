# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/pear-desktop/.*$
%global __requires_exclude_from ^%{_libdir}/pear-desktop/.*$

ExclusiveArch:  x86_64 aarch64

Name:           pear-desktop-bin
Version:        3.12.1
Release:        1%{?dist}
Summary:        YouTube Music Desktop App including custom plugins (Electron)
Obsoletes:      pear-desktop

License:        MIT AND BSD-2-Clause AND BSD-3-Clause AND LGPL-2.1-or-later AND Apache-2.0 AND Zlib
URL:            https://github.com/pear-devs/pear-desktop
Source0:        https://github.com/pear-devs/pear-desktop/releases/download/v%{version}/youtube-music-%{version}.x86_64.rpm
Source1:        https://github.com/pear-devs/pear-desktop/releases/download/v%{version}/youtube-music-%{version}.aarch64.rpm
Source2:        https://raw.githubusercontent.com/pear-devs/pear-desktop/v%{version}/license

BuildRequires:  desktop-file-utils

Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver

%description
Pear Desktop is a YouTube Music Desktop App including custom plugins,
bringing a native look and feel to the YouTube Music streaming service.
It bundles its own Electron runtime.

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
appdir=%{buildroot}%{_libdir}/pear-desktop
install -d "$appdir"
cp -a "opt/YouTube Music/." "$appdir"/
rm -f "$appdir"/resources/app-update.yml
# Both notices ship as license files; the copies inside the payload are unreferenced
rm -f "$appdir"/LICENSE.electron.txt "$appdir"/LICENSES.chromium.html

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/pear-desktop <<EOF
#!/bin/sh
exec %{_libdir}/pear-desktop/youtube-music "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/pear-desktop

# Upstream desktop Exec points into the bundle; rewrite to our wrapper and
# keep upstream's file names (they follow the app id)
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=pear-desktop %U|' "$desktop"
  echo 'Keywords=pear;pear-desktop;music;player;' >> "$desktop"
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done

for png in usr/share/icons/hicolor/*/apps/*.png; do
  install -Dpm644 "$png" "%{buildroot}%{_datadir}/icons/hicolor/${png#*hicolor/}"
done

install -pm644 %{SOURCE2} LICENSE
cp -a "opt/YouTube Music/LICENSE.electron.txt" "opt/YouTube Music/LICENSES.chromium.html" .

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE LICENSE.electron.txt LICENSES.chromium.html
%{_bindir}/pear-desktop
%{_libdir}/pear-desktop/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png


%changelog
* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 3.12.1-1
- Renamed from pear-desktop (upstream binary bundle as-is; bundled runtime is the product, -bin policy)
