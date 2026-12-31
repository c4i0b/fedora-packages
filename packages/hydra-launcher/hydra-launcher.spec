# Upstream builds its own pinned FFmpeg 8.0.1 prefix (tools/package/build-ffmpeg-linux.sh)
%global ffmpeg_version 8.0.1
%global ffmpeg_sha256 05ee0b03119b45c0bdb4df654b96802e909e0a752f72e4fe3794f487229e5a41
%global ffmpeg_prefix %{_builddir}/ffmpeg-prefix
%global appdir %{_libdir}/hydra-launcher

# webkit2gtk4.1-devel is missing on EPEL 10; the COPR package denylists epel-*
Name:           hydra-launcher
Version:        5.0.4
Release:        1%{?dist}
Summary:        Native game launcher with library, downloads and cloud saves

License:        Apache-2.0 AND LicenseRef-Commons-Clause AND GPL-3.0-or-later AND LGPL-2.1-or-later AND OFL-1.1
URL:            https://github.com/hydralauncher/hydra
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        https://ffmpeg.org/releases/ffmpeg-%{ffmpeg_version}.tar.xz
Source2:        vendor.tar.zst

Obsoletes:      hydra-launcher-bin < %{version}
Provides:       hydra-launcher-bin = %{version}-%{release}
ExclusiveArch:  x86_64

BuildRequires:  cargo-rpm-macros
BuildRequires:  clang-devel
BuildRequires:  cmake
BuildRequires:  desktop-file-utils
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  nasm
BuildRequires:  patchelf
BuildRequires:  pkgconfig
BuildRequires:  pkgconfig(alsa)
BuildRequires:  pkgconfig(dav1d)
BuildRequires:  pkgconfig(dbus-1)
BuildRequires:  pkgconfig(fontconfig)
BuildRequires:  pkgconfig(gtk+-3.0)
BuildRequires:  pkgconfig(libpipewire-0.3)
BuildRequires:  pkgconfig(libudev)
BuildRequires:  pkgconfig(libva)
BuildRequires:  pkgconfig(vdpau)
BuildRequires:  pkgconfig(libsoup-3.0)
BuildRequires:  pkgconfig(openssl)
BuildRequires:  pkgconfig(webkit2gtk-4.1)
BuildRequires:  pkgconfig(xkbcommon)
BuildRequires:  pkgconfig(zlib)

# Bin-only crate: do not install sources into the cargo registry
%global cargo_install_lib false
# prebuilt sidecars must not be stripped; heavy workspace skips DWARF
%global debug_package %{nil}
%global __strip /bin/true
# COPR's 5 h cap on slow workers
%global rustflags_codegen_units 16
%global rustflags_debuginfo 0
# bundled FFmpeg libs are not system ABI providers/requires
%global __provides_exclude ^lib(avcodec|avdevice|avfilter|avformat|avutil|swresample|swscale)\.so.*$
%global __requires_exclude ^lib(avcodec|avdevice|avfilter|avformat|avutil|swresample|swscale)\.so.*$

%description
Hydra Launcher is a native game launcher written in Rust with a GPUI CE UI.
It manages a game library across Steam, Epic and emulators, downloads and
seeds games, tracks playtime and achievements, syncs cloud saves, and offers
an in-game overlay and Big Picture mode.

%prep
%autosetup -n hydra-%{version} -p1 -a 2
%cargo_prep -v vendor-deps
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
mkdir -p ffmpeg-src ffmpeg-prefix
tar -xf %{SOURCE1} -C ffmpeg-src --strip-components=1
pushd ffmpeg-src
./configure --prefix=%{ffmpeg_prefix} --libdir=%{ffmpeg_prefix}/%{_lib} \
  --enable-shared --disable-static --disable-programs --disable-doc --disable-debug \
  --disable-autodetect --enable-zlib --enable-openssl --enable-libdav1d \
  --enable-vaapi --enable-vdpau
%make_build
make install
popd
export PKG_CONFIG_PATH="%{ffmpeg_prefix}/%{_lib}/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
export LD_LIBRARY_PATH="%{ffmpeg_prefix}/%{_lib}:${LD_LIBRARY_PATH:-}"
%cargo_build

%install
install -d %{buildroot}%{appdir}
install -pm755 target/release/hydra %{buildroot}%{appdir}/hydra
mkdir -p %{buildroot}%{_bindir}
ln -s %{appdir}/hydra %{buildroot}%{_bindir}/hydralauncher
ln -s hydralauncher %{buildroot}%{_bindir}/hydra-neo

# sidecars resolved beside the executable (current_exe's folder)
install -pm755 crates/hydra-torrent/bridge/prebuilt/x64-linux/lib/libhydra_torrent_bridge.so \
  %{buildroot}%{appdir}/
install -pm755 binaries/7zzs binaries/umu/umu-run %{buildroot}%{appdir}/
for lib in target/release/libhydra_overlay_*.so; do
  install -pm755 "$lib" %{buildroot}%{appdir}/
done
for lib in %{ffmpeg_prefix}/%{_lib}/lib*.so.*; do
  install -pm755 "$lib" %{buildroot}%{appdir}/
done

install -Dpm644 crates/hydra-epic/data/epic-umu-map.json %{buildroot}%{appdir}/epic/epic-umu-map.json
install -pm644 crates/hydra-epic/data/UMU-DATABASE-LICENSE \
  crates/hydra-epic/data/UMU-DATABASE-NOTICE.md %{buildroot}%{appdir}/epic/

desktop_file=$(basename packaging/linux/*.desktop)
desktop="%{buildroot}%{_datadir}/applications/$desktop_file"
sed -e 's|^Exec=.*|Exec=hydralauncher %U|' \
    -e 's|^StartupWMClass=.*|StartupWMClass=hydra-neo|' \
    "packaging/linux/$desktop_file" > "$desktop"
grep -q '^Exec=hydralauncher %U$' "$desktop" \
  && grep -q '^StartupWMClass=hydra-neo$' "$desktop" \
  || { echo "error: upstream desktop entry drifted" >&2; exit 1; }
install -Dpm644 crates/hydra-gpui/resources/hydra.png \
  %{buildroot}%{_datadir}/icons/hicolor/256x256/apps/hydralauncher.png

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE NOTICE binaries/7-Zip-License-24.09.txt binaries/7-Zip-NOTICE.txt \
  binaries/LGPL-2.1.txt crates/hydra-archive/LICENSE-UNRAR \
  crates/hydra-gpui/assets/fonts/OFL.txt crates/hydra-gpui/assets/fonts/OFL-SpaceGrotesk.txt
%doc README.md
%{_bindir}/hydralauncher
%{_bindir}/hydra-neo
%{_libdir}/hydra-launcher/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/256x256/apps/hydralauncher.png

%changelog
* Thu Dec 31 2026 Caio Bruno <cbrunofb@gmail.com> - 5.0.4-1
- Initial source package replacing hydra-launcher-bin (upstream rewrote on Rust + GPUI CE)
