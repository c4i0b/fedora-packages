# Upstream ships an Electron bundle with a verified scrcpy/adb runtime inside:
# bundled runtime is the product, so this is a -bin package (see AGENTS.md)
#
# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/scrcpy-gui/.*$
%global __requires_exclude_from ^%{_libdir}/scrcpy-gui/.*$

# Upstream only publishes a Linux x86_64 bundle
ExclusiveArch:  x86_64

Name:           scrcpy-gui-bin
Version:        2.5.0
Release:        1%{?dist}
Summary:        A simple, modern desktop interface for scrcpy (Electron)

License:        MIT AND Apache-2.0
URL:            https://github.com/SimonAKing/scrcpy-gui
Source0:        %{url}/releases/download/v%{version}/Scrcpy.GUI-%{version}-linux-amd64.deb

BuildRequires:  desktop-file-utils
BuildRequires:  binutils
BuildRequires:  xz

Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver
Requires:       libXtst
Requires:       libnotify
Requires:       at-spi2-core
Requires:       libuuid
Requires:       mesa-libgbm
Requires:       systemd-libs
Requires:       xdg-utils
Recommends:     libappindicator-gtk3

%description
Scrcpy GUI discovers Android devices over USB or wireless debugging and
launches scrcpy with a reliable, visual configuration. It supports several
devices at once, recording, audio, keyboard modes, cropping and window
placement. The bundle ships an official scrcpy and adb runtime, so no PATH
setup is required. Bundles its own Electron runtime.

%prep
%setup -T -q -c
# The upstream Linux asset is a Debian package: unpack the ar container and
# stream its data member; no dpkg in the buildroot
ar p %{SOURCE0} data.tar.xz | tar -xJf -

%build

%install
appdir=%{buildroot}%{_libdir}/scrcpy-gui
install -d "$appdir"
cp -a "opt/Scrcpy GUI/." "$appdir"/
rm -f "$appdir"/resources/app-update.yml
# Separate helper ELFs can lose debug/symtab; the Electron ELF must not be touched
for f in scrcpy adb; do
  p="$appdir"/resources/scrcpy/$f
  [ -f "$p" ] || exit 1
  strip --strip-unneeded "$p"
done
strip --strip-unneeded "$appdir"/libvulkan.so.1

[ -x "$appdir"/scrcpy-gui ] || { echo "upstream bundle lacks scrcpy-gui (renamed?)" >&2; exit 1; }

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/scrcpy-gui <<EOF
#!/bin/sh
exec %{_libdir}/scrcpy-gui/scrcpy-gui "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/scrcpy-gui

# Upstream renames the desktop/app-id and icon names between releases: ship
# whatever the bundle carries and only rewrite Exec
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=scrcpy-gui %U|' "$desktop"
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done
for png in usr/share/icons/hicolor/*/apps/*.png; do
  install -Dpm644 "$png" "%{buildroot}%{_datadir}/icons/hicolor/${png#*hicolor/}"
done

install -pm644 "$appdir"/resources/LICENSE.scrcpy-gui.txt LICENSE
install -pm644 "$appdir"/resources/scrcpy/LICENSE LICENSE.scrcpy
install -pm644 "$appdir"/resources/THIRD_PARTY_NOTICES.md THIRD_PARTY_NOTICES.md
install -pm644 "$appdir"/LICENSE.electron.txt .
install -pm644 "$appdir"/LICENSES.chromium.html .
# Chromium license is shipped as a license file; the unreferenced payload copy
# just duplicates it
rm -f "$appdir"/LICENSES.chromium.html

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE LICENSE.scrcpy LICENSE.electron.txt LICENSES.chromium.html THIRD_PARTY_NOTICES.md
%{_bindir}/scrcpy-gui
%{_libdir}/scrcpy-gui/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png

%changelog
* Sun Dec 06 2026 Caio Bruno <cbrunofb@gmail.com> - 2.5.0-1
- Initial package
