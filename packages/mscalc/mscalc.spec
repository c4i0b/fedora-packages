Name:           mscalc
Version:        0.1.0
Release:        1%{?dist}
Summary:        Windows Calculator-inspired desktop calculator in Rust

License:        MIT AND OFL-1.1
URL:            https://github.com/c4i0b/mscalc
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst

BuildRequires:  cargo-rpm-macros
BuildRequires:  desktop-file-utils

# Bin-only crate: do not install sources into the cargo registry
%global cargo_install_lib false
# release profile strips the binary and vendor sources trip the shebang BRP
%global debug_package %{nil}

%global rustflags_codegen_units 16
%global rustflags_debuginfo 0

# eframe/glow/winit dlopen these at runtime; Rust binaries declare no auto-deps
Requires:       libX11%{?_isa}
Requires:       libXcursor%{?_isa}
Requires:       libXi%{?_isa}
Requires:       libXrandr%{?_isa}
Requires:       libxkbcommon%{?_isa}
Requires:       libxkbcommon-x11%{?_isa}
Requires:       libwayland-client%{?_isa}
Requires:       libwayland-cursor%{?_isa}
Requires:       libwayland-egl%{?_isa}
Requires:       libEGL%{?_isa}
Requires:       libGL%{?_isa}

%description
mscalc is an independent desktop calculator that recreates the Windows
Calculator experience on Linux with a native Rust and egui interface:
Standard, Scientific, Programmer, Date Calculation, Unit Converter and
Graphing modes, system-aware light/dark themes and accent colors, and
localization in 12 languages.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
# zbus-lockstep's validate macro looks for ../xml relative to the crate
# being compiled: in a vendored tree that resolves to the vendored "xml"
# crate instead of atspi-common's D-Bus XML dir
[ -d vendor-deps/atspi-common/xml ] && export LOCKSTEP_XML_PATH="$(pwd)/vendor-deps/atspi-common/xml"
%cargo_build

%install
%cargo_install
desktop_file=$(basename packaging/*.desktop)
install -Dm644 "packaging/$desktop_file" \
    "%{buildroot}%{_datadir}/applications/$desktop_file"
install -Dm644 assets/mscalc.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/mscalc.svg

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop
# --version exits before opening a window
%{buildroot}%{_bindir}/mscalc --version

%files
%license LICENSE assets/fonts/OFL-Inter.txt assets/fonts/OFL-NotoSansCJK.txt
%doc README.md CHANGELOG.md
%{_bindir}/mscalc
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/scalable/apps/*.svg

%changelog
* Thu Dec 31 2026 Caio Bruno <cbrunofb@gmail.com> - 0.1.0-1
- Initial package
