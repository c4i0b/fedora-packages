Name:           figcraft
Version:        0.21.0
Release:        1%{?dist}
Summary:        Interface design and prototyping tool with live collaboration

License:        MIT OR Apache-2.0
URL:            https://github.com/storytold/figcraft
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  desktop-file-utils

# Bin-only crate: do not install sources into the cargo registry
%global cargo_install_lib false

# craft trees (wgpu/egui/rten closure) can outgrow COPR's 5 h timeout on
# slow workers at single-unit codegen with full debug info (pdfcraft build
# 11409393): parallelize codegen and skip DWARF (no debug package is
# shipped anyway)
%global rustflags_codegen_units 16
%global rustflags_debuginfo 0

# Release profile strips the binary and vendor sources trip the shebang BRP
%global debug_package %{nil}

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
FigCraft is an open-source, pure-Rust interface design and prototyping tool.
It edits vector designs on an infinite canvas with components, variables,
auto layout and Smart Animate-style prototyping, opens SVG/PNG/JPG/WebP and
best-effort .fig documents, exports to PNG/JPG/WebP/SVG/PDF, generates code
(CSS, HTML, React, Leptos, SwiftUI, Compose) and shares live editing sessions
over the network. It works fully offline: no account, no telemetry, and no
server contact unless a file is explicitly shared.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
# git-sourced crates (craft-libs) need the source replacements cargo vendor
# printed; the prep macro only rewrites crates-io
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
# %%cargo_build cannot select a workspace member: its -n flag is
# --no-default-features and parametric macros reject other option letters
# zbus-lockstep's validate macro looks for ../xml relative to the crate
# being compiled: in a vendored tree that resolves to the vendored "xml"
# crate (whose extensionless LICENSE panics the macro) instead of
# atspi-common's D-Bus XML dir
[ -d vendor-deps/atspi-common/xml ] && export LOCKSTEP_XML_PATH="$(pwd)/vendor-deps/atspi-common/xml"
%{__cargo} build %{?_smp_mflags} -Z avoid-dev-deps --profile rpm -p %{name}

%install
# cargo install from a workspace member dir demands a local lock file
# offline; the binary is already built by the build section
install -Dm755 target/release/%{name} %{buildroot}%{_bindir}/%{name}

# upstream churns its app id between releases (ai.storyteller.* renames,
# cf. solidcraft): ship whatever desktop file packaging/linux carries
desktop_file=$(basename packaging/linux/*.desktop)
install -Dm644 "packaging/linux/$desktop_file" \
    %{buildroot}%{_datadir}/applications/$desktop_file

# ship whatever sizes upstream provides (they change between releases)
for icon in assets/app-icon/hicolor/*/apps/*; do
    install -Dm644 "$icon" "%{buildroot}%{_datadir}/icons/hicolor/${icon#assets/app-icon/hicolor/}"
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE-APACHE LICENSE-MIT NOTICE
%doc README.md
%{_bindir}/figcraft
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*

%changelog
* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.21.0-1
- Update to 0.21.0

* Sun Dec 06 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.20.0-1
- Update to 0.20.0

* Mon Nov 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.19.0-1
- Update to 0.19.0

* Thu Nov 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.18.1-1
- Update to 0.18.1

* Wed Nov 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.18.0-1
- Update to 0.18.0

* Mon Nov 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.17.0-1
- Update to 0.17.0

* Sat Nov 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.16.0-1
- Update to 0.16.0

* Thu Nov 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.15.1-1
- Update to 0.15.1

* Tue Nov 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.15.0-1
- Update to 0.15.0

* Sun Nov 01 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.14.0-1
- Update to 0.14.0

* Sat Oct 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.13.1-1
- Update to 0.13.1

* Wed Oct 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.12.1-1
- Update to 0.12.1

* Sun Oct 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.11.2-1
- Update to 0.11.2

* Fri Oct 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.10.0-1
- Update to 0.10.0

* Wed Oct 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.9.0-1
- Update to 0.9.0

* Wed Oct 21 2026 Caio Bruno <cbrunofb@gmail.com> - 0.8.0-1
- Initial package
