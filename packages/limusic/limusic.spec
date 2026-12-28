Name:           limusic
Version:        2.0.1
Release:        1%{?dist}
Summary:        Native desktop YouTube Music client (Rust + GPUI)

License:        GPL-3.0-or-later
URL:            https://github.com/SimoHypers/limusic
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst
# 2.0.0 rewrote the app on GPUI: native/ is its own workspace + Cargo.lock
# while the sign-in helper (limusic-login) lives in the root workspace; vendor
# both dependency closures into vendor-deps
# cargo-sync: native/Cargo.toml

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc-c++
BuildRequires:  desktop-file-utils
BuildRequires:  pkgconfig(gtk+-3.0)
BuildRequires:  pkgconfig(webkit2gtk-4.1)
BuildRequires:  pkgconfig(mpv)
BuildRequires:  pkgconfig(openssl)
BuildRequires:  pkgconfig(dbus-1)
BuildRequires:  pkgconfig(fontconfig)
BuildRequires:  pkgconfig(freetype2)
BuildRequires:  pkgconfig(xkbcommon)
BuildRequires:  pkgconfig(xkbcommon-x11)
BuildRequires:  pkgconfig(wayland-client)

# Bin-only workspaces: do not install sources into the cargo registry
%global cargo_install_lib false
# GPUI + wgpu + V8/WebKitGTK tree sits at the COPR 5 h timeout edge
%global rustflags_codegen_units 16
%global rustflags_debuginfo 0
%global debug_package %{nil}

# rustix 0.37 (souvlaki -> zbus 3 -> async-io 1) predates rustc's reserved
# rustc_* attributes and has no fixed 0.37.x; force its libc backend — see
# docs/packaging/rust.md
%global build_rustflags %{build_rustflags} --cfg=rustix_use_libc

# libmpv2-sys links -lmpv; wgpu/GPUI dlopen Vulkan and Wayland at runtime
Requires:       mpv-libs%{?_isa}
Requires:       libwayland-client%{?_isa}
Requires:       vulkan-loader%{?_isa}
Requires:       libxkbcommon%{?_isa}
Requires:       libxkbcommon-x11%{?_isa}
# WebKitWebProcess SIGABRTs on the first media element (Google sign-in)
# without gst autoaudiosink — upstream #430; Recommends is not pulled on
# minimal/container installs
Requires:       gstreamer1-plugins-good%{?_isa}
# WebKitGTK plays music videos through gstreamer (Rust declares no auto-deps)
Recommends:     gstreamer1-plugins-bad-free%{?_isa}

%description
Limusic is a feature-rich, native desktop YouTube Music client built with
Rust and GPUI: no bundled browser runtime, no backend server, no ads in the
audio. It talks directly to YouTube's internal API, plays through libmpv with
gapless playback and loudness normalization, and ships synced lyrics, Discord
Rich Presence, Last.fm/ListenBrainz scrobbling and Listen Together rooms.
Google sign-in runs in a small WebKitGTK helper (limusic-login) so the app
itself runs without a webview.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
# Root workspace: the sign-in helper. %%cargo_build cannot select a member
# (-n is --no-default-features); invoke cargo directly.
%{__cargo} build %{?_smp_mflags} -Z avoid-dev-deps --profile rpm -p limusic-login
# native/ has its own workspace and .cargo/config.toml (target-dir ../target
# keeps both binaries together); the root .cargo/config.toml still supplies
# the offline vendored sources and profile.rpm when cargo runs from there
(cd native && %{__cargo} build %{?_smp_mflags} -Z avoid-dev-deps --profile rpm)

%install
# The app finds limusic-login beside its real executable (current_exe).
appdir=%{buildroot}%{_libexecdir}/limusic-native
install -Dpm755 target/release/limusic-native "$appdir/limusic-native"
install -Dpm755 target/release/limusic-login "$appdir/limusic-login"
install -d %{buildroot}%{_bindir}
ln -s %{_libexecdir}/limusic-native/limusic-native %{buildroot}%{_bindir}/limusic-native
# upstream's package also keeps the old launcher name; /usr/bin/limusic keeps
# our previous package's command working on upgrade
ln -s limusic-native %{buildroot}%{_bindir}/limusic-app
ln -s limusic-native %{buildroot}%{_bindir}/limusic

desktop=native/packaging/linux/limusic-native.desktop
install -Dpm644 "$desktop" %{buildroot}%{_datadir}/applications/limusic.desktop
# app-id/portal lookup wants a desktop file named after the window class,
# hidden and without the URL handler (which limusic.desktop owns)
sed -e 's|^StartupWMClass=.*|NoDisplay=true|' -e '/^MimeType=/d' "$desktop" \
  > %{buildroot}%{_datadir}/applications/limusic-native.desktop
grep -q '^NoDisplay=true$' %{buildroot}%{_datadir}/applications/limusic-native.desktop \
  || { echo "error: upstream desktop entry lost StartupWMClass" >&2; exit 1; }
chmod 644 %{buildroot}%{_datadir}/applications/limusic-native.desktop

# icons are named by their pixel size (128x128@2x is 256); icon.png is 512
for png in assets/icons/*.png; do
  base=$(basename "$png" .png)
  case "$base" in
    icon) size=512 ;;
    *x*)
      size=$(printf '%s\n' "$base" | cut -dx -f1)
      [ "${base#*@}" = "$base" ] || size=$((size * 2)) ;;
    *) continue ;;
  esac
  install -Dpm644 "$png" \
    "%{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps/limusic-native.png"
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop
%{buildroot}%{_libexecdir}/limusic-native/limusic-native --self-check

%files
%license LICENSE THIRD-PARTY-NOTICES.md native/assets/LICENSE-HugeIcons.md native/assets/fonts/OFL-*.txt
%doc README.md
%{_bindir}/limusic
%{_bindir}/limusic-app
%{_bindir}/limusic-native
%{_libexecdir}/limusic-native/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/limusic-native.png

%changelog
* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.0.1-1
- Update to 2.0.1

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.0.0-1
- Update to 2.0.0

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 1.5.0-1
- Update to 1.5.0

* Fri Nov 20 2026 Caio Bruno <cbrunofb@gmail.com> - 1.4.1-2
- Enable tauri/custom-protocol: plain cargo builds default to dev mode and
  load the vite devUrl instead of the bundled frontend

* Fri Nov 20 2026 Caio Bruno <cbrunofb@gmail.com> - 1.4.1-1
- Update to 1.4.1

* Thu Nov 19 2026 Caio Bruno <cbrunofb@gmail.com> - 1.4.0-1
- Initial package
