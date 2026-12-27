Name:           tracedraw
Version:        0.64.1
Release:        1%{?dist}
Summary:        Vector illustration, page layout and print editor

License:        MIT OR Apache-2.0
URL:            https://github.com/tracedraw/tracedraw
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  desktop-file-utils

# Bin-only crate: do not install sources into the cargo registry
%global cargo_install_lib false

# craft trees (wgpu/egui closure) can outgrow COPR's 5 h timeout on slow
# workers at single-unit codegen with full debug info: parallelize codegen
# and skip DWARF (no debug package is shipped anyway)
%global rustflags_codegen_units 16
%global rustflags_debuginfo 0

# Release profile strips the binary and vendor sources trip the shebang BRP
%global debug_package %{nil}

# glow (OpenGL) and winit dlopen these at runtime; Rust binaries declare
# no auto-deps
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
TraceDraw is an open-source vector illustration, page layout and print
editor written from scratch in pure Rust. Pages and layers, curves and
nodes, artistic and paragraph text, fills and outlines, live effects,
symbols, PDF/X export and a .cdr reader, in one native program. It also
ships a command-line tool for inspecting, converting and thumbnailing
drawings.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
# git-sourced crates and [patch.crates-io] replacements need the source
# replacements cargo vendor printed; the prep macro only rewrites crates-io
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
# %%cargo_build cannot select a workspace member: its -n flag is
# --no-default-features and parametric macros reject other option letters
# zbus-lockstep's validate macro looks for ../xml relative to the crate
# being compiled: in a vendored tree that resolves to the vendored "xml"
# crate (whose extensionless LICENSE panics the macro) instead of
# atspi-common's D-Bus XML dir
[ -d vendor-deps/atspi-common/xml ] && export LOCKSTEP_XML_PATH="$(pwd)/vendor-deps/atspi-common/xml"
%{__cargo} build %{?_smp_mflags} -Z avoid-dev-deps --profile rpm -p %{name} -p %{name}-cli

%install
install -Dm755 target/release/%{name} %{buildroot}%{_bindir}/%{name}
install -Dm755 target/release/%{name}-cli %{buildroot}%{_bindir}/%{name}-cli

install -Dm644 packaging/linux/tracedraw.desktop \
    %{buildroot}%{_datadir}/applications/tracedraw.desktop
install -Dm644 packaging/linux/tracedraw-mime.xml \
    %{buildroot}%{_datadir}/mime/packages/tracedraw.xml
install -Dm644 packaging/linux/tracedraw.thumbnailer \
    %{buildroot}%{_datadir}/thumbnailers/tracedraw.thumbnailer

# ship whatever sizes upstream provides (they change between releases)
for icon in assets/icon/tracedraw-*.png; do
    size=${icon##*-}
    size=${size%.png}
    install -Dm644 "$icon" \
        "%{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps/tracedraw.png"
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/tracedraw.desktop
# the CLI has no --version flag: no arguments prints usage and exits 2
%{buildroot}%{_bindir}/tracedraw-cli >/dev/null 2>&1 || test $? -eq 2

%files
%license LICENSE-APACHE LICENSE-MIT
%doc README.md ATTRIBUTION.md
%{_bindir}/tracedraw
%{_bindir}/tracedraw-cli
%{_datadir}/applications/tracedraw.desktop
%{_datadir}/mime/packages/tracedraw.xml
%{_datadir}/thumbnailers/tracedraw.thumbnailer
%{_datadir}/icons/hicolor/*/apps/tracedraw.png

%changelog
* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.64.1-1
- Update to 0.64.1

* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.64.0-1
- Update to 0.64.0

* Mon Dec 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.63.0-1
- Update to 0.63.0

* Fri Dec 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.62.0-1
- Update to 0.62.0

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.61.1-1
- Update to 0.61.1

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.61.0-1
- Update to 0.61.0

* Sun Dec 13 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.60.2-1
- Update to 0.60.2

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.60.1-1
- Update to 0.60.1

* Fri Dec 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.60.0-1
- Update to 0.60.0

* Mon Dec 07 2026 Caio Bruno <cbrunofb@gmail.com> - 0.59.0-1
- Initial package
