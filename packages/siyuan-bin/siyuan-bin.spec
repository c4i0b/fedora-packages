# Upstream ships a Linux RPM whose Electron bundle IS the product (-bin
# policy); it is repackaged into the Fedora layout under /usr/lib64 with our
# wrapper instead of the upstream /opt payload.
#
# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/siyuan/.*$
%global __requires_exclude_from ^%{_libdir}/siyuan/.*$

ExclusiveArch:  x86_64 aarch64

Name:           siyuan-bin
Version:        3.9.1
Release:        1%{?dist}
Summary:        Privacy-first personal knowledge management system (Electron)

License:        AGPL-3.0-only
URL:            https://github.com/siyuan-note/siyuan
Source0:        %{url}/releases/download/v%{version}/siyuan-%{version}-linux.rpm
Source1:        %{url}/releases/download/v%{version}/siyuan-%{version}-linux-arm64.rpm

BuildRequires:  desktop-file-utils

# Electron shared libraries (the bundle carries its own runtime, so its
# NEEDED entries are excluded and must be declared here)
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
SiYuan is a privacy-first personal knowledge management system: block-based
notes, a built-in mind map, and local-first storage. Bundles its own Electron
runtime and kernel.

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
appdir=%{buildroot}%{_libdir}/siyuan
install -d "$appdir"
cp -a opt/SiYuan/. "$appdir"/
rm -f "$appdir"/resources/app-update.yml
# canonical notices at the buildroot root; the payload copies are unreferenced
mv "$appdir"/LICENSE "$appdir"/LICENSE.electron.txt \
   "$appdir"/LICENSES.chromium.html "$appdir"/THIRD_PARTY_NOTICES.md .

[ -x "$appdir"/siyuan ] || { echo "upstream bundle lacks siyuan (renamed?)" >&2; exit 1; }

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/siyuan <<EOF
#!/bin/sh
exec %{_libdir}/siyuan/siyuan "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/siyuan

# Upstream desktop Exec points into /opt; rewrite to our wrapper and keep
# upstream's file names (they follow the app id)
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=siyuan %U|' "$desktop"
  grep -q '^Exec=siyuan' "$desktop" || exit 1
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done

for png in usr/share/icons/hicolor/*/apps/*.png; do
  install -Dpm644 "$png" "%{buildroot}%{_datadir}/icons/hicolor/${png#*hicolor/}"
done

for mime in usr/share/mime/packages/*.xml; do
  install -Dpm644 "$mime" "%{buildroot}%{_datadir}/mime/packages/${mime##*/}"
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE LICENSE.electron.txt LICENSES.chromium.html THIRD_PARTY_NOTICES.md
%{_bindir}/siyuan
%{_libdir}/siyuan/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png
%{_datadir}/mime/packages/*.xml

%changelog
* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 3.9.1-1
- Update to 3.9.1

* Fri Dec 11 2026 Caio Bruno <cbrunofb@gmail.com> - 3.9.0-1
- Initial package (upstream Linux Electron RPM repackaged, -bin policy)
