Name:           quiver-launcher
Version:        4.4.1
Release:        1%{?dist}
Summary:        Launcher for downloading and playing static recompilation ports of classic games

# Upstream 4.x swapped MIT for the Business Source License 1.1: unmodified
# builds may be redistributed, but production use of third-party-distributed
# builds is not granted until each version's change date (MIT one year after
# first publication). Name and icons are trademark assets permitted to keep,
# unchanged, in unmodified builds (TRADEMARKS.md, shipped as doc below).
License:        BSL-1.1
URL:            https://github.com/tgeorgiadis/quiver-launcher
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst

# 4.0.0 rewrote the app from Avalonia/.NET to Tauri 2 (Rust + pnpm/React).
BuildRequires:  cargo-rpm-macros
# SDL3 (sdl3-sys build-from-source-static) builds through cmake; unrar is C++
BuildRequires:  cmake
BuildRequires:  gcc-c++
# SDL's hidapi joystick backend links udev
BuildRequires:  systemd-devel
BuildRequires:  desktop-file-utils
# frontend build: pnpm is not packaged in Fedora, pull it through npx (pinned
# major; deps themselves come from the frozen pnpm-lock.yaml)
BuildRequires:  /usr/bin/npm
BuildRequires:  pkgconfig(webkit2gtk-4.1)
BuildRequires:  pkgconfig(gtk+-3.0)
BuildRequires:  pkgconfig(libsoup-3.0)
# quiver-specific Wayland integration (gdkwayland-sys, wayland-client with
# the system backend) — not covered by the webkit/gtk dep chain
BuildRequires:  pkgconfig(gdk-wayland-3.0)
BuildRequires:  pkgconfig(wayland-client)

# tauri + WebKitGTK + SDL3-from-source tree sits at the COPR 5 h timeout edge
%global rustflags_codegen_units 16
%global rustflags_debuginfo 0
%global debug_package %{nil}

# WebKitWebProcess needs gst autoaudiosink for any in-app media; Recommends
# is not pulled on minimal/container installs (limusic)
Requires:       gstreamer1-plugins-good%{?_isa}
# WebKitGTK plays catalog media through gstreamer (Rust declares no auto-deps)
Recommends:     gstreamer1-plugins-bad-free%{?_isa}
# tauri-plugin-dialog goes through the portal, not rfd's GTK dialogs
Recommends:     xdg-desktop-portal
# Quiver launches Windows-only recomp ports through Wine when the release
# ships no native Linux asset
Recommends:     wine

%description
Quiver Launcher is a launcher for static recompilation and decompilation ports
of classic games. It downloads, installs, updates and runs those ports, with a
personal library, a community catalog, tag filtering, Windows-asset support
via Wine/Proton and mod management (Thunderstore, GameBanana).

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
export npm_config_cache="$PWD/.npm"
# pnpm workspace: install at the root, then build the launcher's frontend
# (tsc + vite) into apps/launcher/dist, which tauri's build script embeds
npx --yes --package=pnpm@10 pnpm install --frozen-lockfile
npx --yes --package=pnpm@10 pnpm --filter @quiver/launcher run build
# Plain-cargo Tauri builds must enable custom-protocol or the binary runs in
# dev mode and loads the vite devUrl instead of the bundled frontend; tauri's
# CLI passes the feature implicitly (see docs/packaging/npm.md). Built from
# the spec root so the cargo config the prep macro wrote (vendored sources,
# rpm profile) is picked up from the top-level .cargo dir.
%{__cargo} build %{?_smp_mflags} -Z avoid-dev-deps --profile rpm \
    --manifest-path apps/launcher/src-tauri/Cargo.toml \
    --bins --features tauri/custom-protocol

%install
# cargo anchors target/ at the manifest's package root (apps/launcher/
# src-tauri), not the invocation directory, so the prep macro's top-level
# target/release symlink does not apply here: profile artifacts land at
# <crate>/target/rpm/
install -Dm755 apps/launcher/src-tauri/target/rpm/quiver-launcher \
    %{buildroot}%{_bindir}/%{name}

# upstream flatpak assets: desktop file as-is; metainfo carries the
# @VERSION@/@DATE@ placeholders release.yml substitutes
install -Dm644 apps/launcher/flatpak/com.quiverlauncher.QuiverLauncher.desktop \
    %{buildroot}%{_datadir}/applications/com.quiverlauncher.QuiverLauncher.desktop
install -d %{buildroot}%{_datadir}/metainfo
sed -e "s/@VERSION@/%{version}/g" -e "s/@DATE@/2026-12-01/g" \
    apps/launcher/flatpak/com.quiverlauncher.QuiverLauncher.metainfo.xml \
    > %{buildroot}%{_datadir}/metainfo/com.quiverlauncher.QuiverLauncher.metainfo.xml

for pair in 32x32.png:32x32 128x128.png:128x128 128x128@2x.png:256x256 icon.png:512x512; do
  src="${pair%%:*}"; size="${pair##*:}"
  install -Dpm644 "apps/launcher/src-tauri/icons/$src" \
    "%{buildroot}%{_iconsdir}/hicolor/$size/apps/com.quiverlauncher.QuiverLauncher.png"
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE
%doc README.md TRADEMARKS.md
%{_bindir}/%{name}
%{_datadir}/applications/*.desktop
%{_datadir}/metainfo/*.metainfo.xml
%{_iconsdir}/hicolor/*/apps/*.png

%changelog
* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.4.1-1
- Update to 4.4.1

* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.4.0-1
- Update to 4.4.0

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.3.0-1
- Update to 4.3.0

* Sun Dec 06 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.2.1-1
- Update to 4.2.1

* Sat Dec 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.2.0-1
- Update to 4.2.0

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 4.1.0-1
- Update to 4.1.0

* Tue Dec 01 2026 Caio Bruno <cbrunofb@gmail.com> - 4.0.0-1
- 4.0.0 is a Tauri rewrite: rebuild the spec for the pnpm/cargo WebKitGTK
  flow (limusic shape), dropping the .NET runtime payload and the
  update-guard wrapper (v4 classifies distro installs as Elsewhere and never
  self-replaces); the upstream license changed from MIT to BSL-1.1
