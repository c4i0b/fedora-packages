Name:           universal-android-debloater
Version:        1.3.1
Release:        1%{?dist}
Summary:        Cross-platform GUI and CLI to debloat non-rooted Android devices

License:        GPL-3.0-or-later
URL:            https://github.com/Universal-Debloater-Alliance/universal-android-debloater-next-generation
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst
Source2:        uad-ng.desktop

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  desktop-file-utils

# Bin-only workspace: do not install sources into the cargo registry
%global cargo_install_lib false

# iced/wgpu workspace sits at COPR's 5 h cap on slow workers: parallel
# codegen and no DWARF (no debug package is shipped anyway)
%global rustflags_codegen_units 16
%global rustflags_debuginfo 0
%global debug_package %{nil}

# adb is spawned at runtime, not linked
Requires:       android-tools

# winit/wgpu dlopen these at runtime; Rust binaries declare no auto-deps
Requires:       libX11%{?_isa}
Requires:       libXcursor%{?_isa}
Requires:       libXi%{?_isa}
Requires:       libXrandr%{?_isa}
Requires:       libxkbcommon%{?_isa}
Requires:       libxkbcommon-x11%{?_isa}
Requires:       libwayland-client%{?_isa}
Requires:       vulkan-loader%{?_isa}

%description
Universal Android Debloater Next Generation is a cross-platform tool that
removes unnecessary pre-installed packages from non-rooted Android devices
over ADB. It ships a graphical application (uad-ng) and a command-line
interface (uad).

%prep
%autosetup -n universal-android-debloater-next-generation-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
# %%cargo_build cannot pick workspace members; build the CLI with defaults
# and the GUI without the upstream GitHub self-updater (packages own updates)
%{__cargo} build %{?_smp_mflags} --profile rpm -p uad-cli
%{__cargo} build %{?_smp_mflags} --profile rpm -p uad-gui \
    --no-default-features --features wgpu,no-self-update,img

%install
install -Dm755 target/release/uad %{buildroot}%{_bindir}/uad
install -Dm755 target/release/uad-ng %{buildroot}%{_bindir}/uad-ng
install -Dm644 resources/assets/logo-dark.png %{buildroot}%{_datadir}/pixmaps/uad-ng.png
install -Dm644 %{SOURCE2} %{buildroot}%{_datadir}/applications/uad-ng.desktop

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/uad-ng.desktop
%{buildroot}%{_bindir}/uad --version

%files
%license LICENSE
%doc README.md
%{_bindir}/uad
%{_bindir}/uad-ng
%{_datadir}/applications/uad-ng.desktop
%{_datadir}/pixmaps/uad-ng.png

%changelog
* Sun Dec 06 2026 Caio Bruno <cbrunofb@gmail.com> - 1.3.1-1
- Initial package
