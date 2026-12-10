# Upstream ships an Electron bundle with scrcpy/adb/fastboot/gnirehtet under
# resources/extra: the bundled runtime is the product (and Fedora packages
# neither electron nor scrcpy), so this is a -bin package (see AGENTS.md)
#
# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/escrcpy/.*$
%global __requires_exclude_from ^%{_libdir}/escrcpy/.*$

ExclusiveArch:  x86_64 aarch64

Name:           escrcpy-bin
Version:        3.3.1
Release:        1%{?dist}
Summary:        Display and control Android devices graphically with scrcpy (Electron)

License:        Apache-2.0
URL:            https://github.com/viarotel-org/escrcpy
Source0:        %{url}/releases/download/v%{version}/Escrcpy-%{version}-linux-amd64.deb
Source1:        %{url}/releases/download/v%{version}/Escrcpy-%{version}-linux-arm64.deb
Source2:        %{url}/raw/refs/tags/v%{version}/LICENSE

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
Requires:       libstdc++
Requires:       mesa-libgbm
Requires:       systemd-libs
Requires:       xdg-utils
Recommends:     libappindicator-gtk3

%description
Escrcpy is a graphical frontend for scrcpy: it discovers Android devices
and mirrors or controls them with a visual configuration. The bundle ships
scrcpy, adb, fastboot and gnirehtet runtimes, so no PATH setup is required.
Bundles its own Electron runtime.

%prep
%setup -T -q -c
# The upstream Linux asset is a Debian package: unpack the ar container and
# stream its data member; no dpkg in the buildroot
%ifarch x86_64
ar p %{SOURCE0} data.tar.xz | tar -xJf -
%else
ar p %{SOURCE1} data.tar.xz | tar -xJf -
%endif

%build

%install
appdir=%{buildroot}%{_libdir}/escrcpy
install -d "$appdir"
cp -a "opt/Escrcpy/." "$appdir"/
rm -f "$appdir"/resources/app-update.yml
# Separate helper ELFs can lose debug/symtab; the Electron ELF must not be touched
for p in "$appdir"/resources/extra/linux-*/scrcpy/{scrcpy,adb,fastboot}; do
  [ -f "$p" ] || exit 1
  strip --strip-unneeded "$p"
done
strip --strip-unneeded "$appdir"/libvulkan.so.1

[ -x "$appdir"/escrcpy ] || { echo "upstream bundle lacks escrcpy (renamed?)" >&2; exit 1; }

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/escrcpy <<EOF
#!/bin/sh
exec %{_libdir}/escrcpy/escrcpy "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/escrcpy

# Upstream renames the desktop/app-id and icon names between releases: ship
# whatever the bundle carries and only rewrite Exec
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=escrcpy %U|' "$desktop"
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done
for png in usr/share/icons/hicolor/*/apps/*.png; do
  install -Dpm644 "$png" "%{buildroot}%{_datadir}/icons/hicolor/${png#*hicolor/}"
done

install -pm644 %{SOURCE2} LICENSE
install -pm644 "$appdir"/LICENSE.electron.txt "$appdir"/LICENSES.chromium.html .
# appdir keeps unreferenced duplicates of the license files installed above
rm -f "$appdir"/LICENSE.electron.txt "$appdir"/LICENSES.chromium.html

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE LICENSE.electron.txt LICENSES.chromium.html
%{_bindir}/escrcpy
%{_libdir}/escrcpy/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png

%changelog
* Sun Dec 06 2026 Caio Bruno <cbrunofb@gmail.com> - 3.3.1-1
- Initial package
