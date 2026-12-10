# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/winboat/.*$
%global __requires_exclude_from ^%{_libdir}/winboat/.*$

ExclusiveArch:  x86_64

Name:           winboat-bin
Version:        0.9.2
Release:        1%{?dist}
Summary:        Run Windows apps on Linux with seamless integration (Electron)
Obsoletes:      winboat

License:        MIT AND BSD-2-Clause AND BSD-3-Clause AND LGPL-2.1-or-later AND Apache-2.0 AND Zlib
URL:            https://github.com/winboat-org/winboat
Source0:        %{url}/releases/download/v%{version}/winboat-%{version}-x86_64.rpm

BuildRequires:  desktop-file-utils

Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver
Requires:       freerdp
# Windows VM runs in a container: either runtime satisfies (rich dep)
Requires:       (podman or docker)
Requires:       (podman-compose or docker-compose)

%description
WinBoat runs Windows applications on Linux with seamless desktop integration:
Windows runs as a VM inside a Docker/Podman container, apps are composited as
native windows via FreeRDP RemoteApp, and the home directory is shared between
both systems. Bundles its own Electron runtime and the WinBoat guest server.

%prep
%setup -T -q -c
# libarchive/bsdtar cannot parse RPMv4 payloads and old (EL10) cpio
# misreads payload sizes; rpm2archive streams a tar on every rpm version
rpm2archive %{SOURCE0} > payload.tgz
tar -xzf payload.tgz

%build

%install
appdir=%{buildroot}%{_libdir}/winboat
install -d "$appdir"
cp -a opt/winboat/. "$appdir"/
rm -f "$appdir"/resources/app-update.yml

# node-gyp-build only ever selects the host tuple, so keep just the linux-x64
# native prebuilds; libusb's C sources/docs are build-time only
for mod in usb argon2; do
  preb="$appdir"/resources/app.asar.unpacked/node_modules/$mod/prebuilds
  if [ -d "$preb" ]; then
    # fail loud if upstream changes the layout before we delete everything else
    [ -d "$preb/linux-x64" ] || exit 1
    find "$preb" -mindepth 1 -maxdepth 1 ! -name linux-x64 -exec rm -rf {} +
  fi
done
rm -rf "$appdir"/resources/app.asar.unpacked/node_modules/usb/libusb

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/winboat <<EOF
#!/bin/sh
exec %{_libdir}/winboat/winboat "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/winboat

# Upstream desktop Exec points into /opt; rewrite to our wrapper and keep
# upstream's file names (they follow the app id)
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=winboat %U|' "$desktop"
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done

for icon in usr/share/icons/hicolor/*/apps/*.svg; do
  install -Dpm644 "$icon" "%{buildroot}%{_datadir}/icons/hicolor/${icon#*hicolor/}"
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license opt/winboat/LICENSE.electron.txt opt/winboat/LICENSES.chromium.html
%{_bindir}/winboat
%{_libdir}/winboat/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.svg


%changelog
* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 0.9.2-1
- Renamed from winboat (upstream binary bundle as-is; bundled runtime is the product, -bin policy)
