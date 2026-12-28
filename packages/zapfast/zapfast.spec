Name:           zapfast
Version:        0.23.0
Release:        1%{?dist}
Summary:        Fast, native WhatsApp client

License:        MIT
URL:            https://github.com/crmne/zapfast
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst

BuildRequires:  cargo-rpm-macros
BuildRequires:  clang-devel
BuildRequires:  cmake
BuildRequires:  desktop-file-utils
BuildRequires:  gcc-c++
BuildRequires:  perl
BuildRequires:  pkgconfig(alsa)
BuildRequires:  pkgconfig(libpipewire-0.3)

# Bin-only crate: do not install sources into the cargo registry
%global cargo_install_lib false

# COPR kills builds at 5 h and worker speed varies: parallel codegen and
# no DWARF (no debug package is shipped anyway) keep this egui/wgpu tree
# inside the cap on slow workers (docs/packaging/rust.md)
%global rustflags_codegen_units 16
%global rustflags_debuginfo 0

# Release profile strips the binary and vendored crate attrs trip the
# brp-mangle-shebangs debugsource pass
%global debug_package %{nil}

# winit/wgpu dlopen these at runtime; Rust binaries declare no auto-deps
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
Requires:       vulkan-loader%{?_isa}
Recommends:     xdg-desktop-portal

%description
ZapFast is a lightweight, native WhatsApp client for Linux, macOS, and
Windows, written in Rust with egui and fastframe. It links to your phone as a
companion device through whatsapp-rust and has no browser engine.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
# git-sourced crates and [patch.crates-io] git replacements need the source
# replacements cargo vendor printed; the prep macro only rewrites crates-io
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
%cargo_build

%install
%cargo_install
install -Dpm644 packaging/applications/zapfast.desktop \
    %{buildroot}%{_datadir}/applications/zapfast.desktop
install -Dpm644 packaging/icons/zapfast.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/zapfast.svg
install -Dpm644 contrib/omarchy/zapfast.json.tpl \
    %{buildroot}%{_datadir}/zapfast/omarchy/zapfast.json.tpl
install -Dpm755 contrib/omarchy/zapfast-theme \
    %{buildroot}%{_datadir}/zapfast/omarchy/zapfast-theme

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/zapfast.desktop
%{buildroot}%{_bindir}/zapfast --help >/dev/null

%files
%license LICENSE THIRD-PARTY-NOTICES.md
%doc README.md
%{_bindir}/zapfast
%{_datadir}/applications/zapfast.desktop
%{_datadir}/icons/hicolor/scalable/apps/zapfast.svg
%dir %{_datadir}/zapfast
%dir %{_datadir}/zapfast/omarchy
%{_datadir}/zapfast/omarchy/zapfast.json.tpl
%{_datadir}/zapfast/omarchy/zapfast-theme

%changelog
* Mon Dec 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.23.0-1
- Update to 0.23.0

* Wed Dec 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.22.2-1
- Update to 0.22.2

* Mon Dec 14 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.22.1-1
- Update to 0.22.1

* Wed Dec 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.22.0-1
- Update to 0.22.0

* Thu Dec 03 2026 Caio Bruno <cbrunofb@gmail.com> - 0.21.3-1
- Initial package
