# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true
# bundled python stdlib ships "#!/usr/bin/env python" shebangs brp-mangle rejects
%global __brp_mangle_shebangs %{nil}

# Bundled Electron + Python runtime must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/hydra-launcher/.*$
%global __requires_exclude_from ^%{_libdir}/hydra-launcher/.*$

ExclusiveArch:  x86_64

Name:           hydra-launcher-bin
Version:        4.4.3
Release:        1%{?dist}
Summary:        Game launcher with a self-hosted torrent library source
Obsoletes:      hydra-launcher

License:        MIT AND GPL-3.0-only
URL:            https://github.com/hydralauncher/hydra
Source0:        %{url}/releases/download/v%{version}/hydralauncher-%{version}.x86_64.rpm
Source1:        %{url}/raw/refs/tags/v%{version}/LICENSE

BuildRequires:  desktop-file-utils
BuildRequires:  binutils

Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver

%description
Hydra is a game launcher that lets you organize and launch your library,
track playtime, achievements and leaderboards, and download games from
self-hosted torrent library sources. Also launches Epic titles via the
bundled Legendary and runs Windows games through umu/proton.
Bundles its own Electron and Python runtimes.

%prep
%setup -T -q -c
# libarchive/bsdtar cannot parse RPMv4 payloads and old (EL10) cpio
# misreads payload sizes; rpm2archive streams a tar on every rpm version
rpm2archive %{SOURCE0} > payload.tgz
tar -xzf payload.tgz

%build
# The app's own i18n is JS; Chromium locale paks only cover Electron-internal
# strings and fall back to en-US — keep the majors
for pak in opt/Hydra/locales/*.pak; do
  case "$(basename "$pak" .pak)" in
    en-US|en-GB|pt-BR|pt-PT|es|es-419|fr|de|it|ja|ko|ru|pl|nl|tr|uk|zh-CN|zh-TW|cs|el|hu|id|ro|sv|th|vi|ar|hi) ;;
    *) rm -f "$pak" ;;
  esac
done

# strip symtab/debug from the bundled native ELFs (Rust addon, sharp/libvips,
# classic-level prebuilds). Never the Electron binary or its snapshot —
# stripping corrupts those, see the globals. resources/legendary must stay
# untouched: the app verifies that tree against .runtime-files.json on startup.
strip --strip-unneeded \
  opt/Hydra/resources/hydra-native/hydra-native.node \
  opt/Hydra/resources/hydra-native/libhydra_torrent_bridge.so
# classic-level prebuilds ship every architecture; keep the x86-64 one
rm -rf opt/Hydra/resources/app.asar.unpacked/node_modules/classic-level/prebuilds/{linux-arm64,linux-arm,darwin-x64+arm64,android-arm64,android-arm}
# sharp prebuilds ship glibc and musl variants; Fedora is glibc
rm -rf opt/Hydra/resources/app.asar.unpacked/node_modules/@img/{sharp-linuxmusl-x64,sharp-libvips-linuxmusl-x64}
find opt/Hydra/resources/app.asar.unpacked -name '*.node' -o -name '*.so*' \
  | xargs -r strip --strip-unneeded 2>/dev/null || :

%install
# bundled Python runtime (legendary) ships tcl/tk libs with a nonexistent
# build-machine rpath (/tools/deps/lib); harmless in a bundled payload
export QA_RPATHS=0x0002
appdir=%{buildroot}%{_libdir}/hydra-launcher
install -d "$appdir"
cp -a opt/Hydra/. "$appdir"/
rm -f "$appdir"/resources/app-update.yml
# Chromium license is installed as an rpm license file; drop the payload duplicate
rm -f "$appdir"/LICENSES.chromium.html

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/hydralauncher <<EOF
#!/bin/sh
exec %{_libdir}/hydra-launcher/hydralauncher "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/hydralauncher

# Upstream desktop Exec points into the bundle; rewrite to our wrapper and
# keep upstream's file names (they follow the app id)
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=hydralauncher %U|' "$desktop"
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done

for png in usr/share/icons/hicolor/*/apps/*.png; do
  install -Dpm644 "$png" "%{buildroot}%{_datadir}/icons/hicolor/${png#*hicolor/}"
done

install -pm644 %{SOURCE1} LICENSE
cp -a opt/Hydra/LICENSE.electron.txt opt/Hydra/LICENSES.chromium.html .
cp -a opt/Hydra/resources/legendary/LICENSE legendary-LICENSE
cp -a opt/Hydra/resources/legendary/NOTICE.md legendary-NOTICE.md

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE LICENSE.electron.txt LICENSES.chromium.html legendary-LICENSE legendary-NOTICE.md
%{_bindir}/hydralauncher
%{_libdir}/hydra-launcher/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png


%changelog
* Thu Dec 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.4.3-1
- Update to 4.4.3

* Mon Nov 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.4.2-1
- Update to 4.4.2

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 4.4.1-1
- Renamed from hydra-launcher (upstream binary bundle as-is; bundled runtime is the product, -bin policy)
