Name:           solidcraft
Version:        0.80.0
Release:        1%{?dist}
Summary:        Parametric 3D CAD application with sketches, features and assemblies

License:        MIT OR Apache-2.0
URL:            https://github.com/tangency-labs/solidcraft
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  desktop-file-utils

# Bin-only crate: do not install sources into the cargo registry
%global cargo_install_lib false

# truck (the geometry kernel) makes the workspace outgrow COPR's 5 h build
# timeout at single-unit codegen with full debug info: parallelize codegen
# and skip DWARF (no debug package is shipped anyway)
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
SolidCraft is an open-source parametric 3D CAD application built in pure
Rust. Sketch on a plane, constrain and dimension the sketch, turn profiles
into solids on an editable feature timeline, and change a parameter to watch
the model rebuild. It reads and writes STEP, IGES, 3MF, STL, OBJ and glTF,
and ships a headless CLI with an MCP server for AI agents.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
# git-sourced crates need the source replacements cargo vendor printed;
# the prep macro only rewrites crates-io (empty when all deps are crates.io)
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
# cargo install from a workspace member dir demands a local lock file
# offline; the binaries are already built by the build section
install -Dm755 target/release/%{name} %{buildroot}%{_bindir}/%{name}
install -Dm755 target/release/%{name}-cli %{buildroot}%{_bindir}/%{name}-cli

# upstream renames its app id between releases (ai.storyteller.* →
# io.tangencylabs.*): ship whatever desktop file linux/platforms carries
desktop_file=$(basename assets/platforms/linux/*.desktop)
install -Dm644 "assets/platforms/linux/$desktop_file" \
    %{buildroot}%{_datadir}/applications/$desktop_file

# ship whatever sizes upstream provides (they change between releases)
for icon in assets/icons/app/linux/exports/hicolor/*/apps/*; do
    install -Dm644 "$icon" "%{buildroot}%{_datadir}/icons/hicolor/${icon#assets/icons/app/linux/exports/hicolor/}"
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop
# headless CLI smoke test (usage text exits 0)
target/release/%{name}-cli --help >/dev/null

%files
%license LICENSE-APACHE LICENSE-MIT NOTICE
%doc README.md
%{_bindir}/solidcraft
%{_bindir}/solidcraft-cli
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*

%changelog
* Sat Jan 02 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.80.0-1
- Update to 0.80.0

* Thu Dec 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.79.0-1
- Update to 0.79.0

* Wed Dec 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.78.0-1
- Update to 0.78.0

* Tue Dec 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.77.0-1
- Update to 0.77.0

* Mon Dec 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.76.0-1
- Update to 0.76.0

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.75.0-1
- Update to 0.75.0

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.74.0-1
- Update to 0.74.0

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.73.0-1
- Update to 0.73.0

* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.71.0-1
- Update to 0.71.0

* Wed Dec 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.70.0-1
- Update to 0.70.0

* Tue Dec 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.69.1-1
- Update to 0.69.1

* Sat Dec 19 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.68.0-1
- Update to 0.68.0

* Fri Dec 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.67.1-1
- Update to 0.67.1

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.67.0-1
- Update to 0.67.0

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.66.0-1
- Update to 0.66.0

* Tue Dec 15 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.65.0-1
- Update to 0.65.0

* Mon Dec 14 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.64.0-1
- Update to 0.64.0

* Sun Dec 13 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.63.0-1
- Update to 0.63.0

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.62.0-1
- Update to 0.62.0

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.61.0-1
- Update to 0.61.0

* Fri Dec 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.60.2-1
- Update to 0.60.2

* Thu Dec 10 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.60.0-1
- Update to 0.60.0

* Wed Dec 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.59.0-1
- Update to 0.59.0

* Tue Dec 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.58.0-1
- Update to 0.58.0

* Sun Dec 06 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.57.0-1
- Update to 0.57.0

* Sun Dec 06 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.56.0-1
- Update to 0.56.0

* Sat Dec 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.55.0-1
- Update to 0.55.0

* Thu Dec 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.54.1-1
- Update to 0.54.1

* Tue Dec 01 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.53.0-1
- Update to 0.53.0

* Sun Nov 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.52.0-1
- Update to 0.52.0

* Sat Nov 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.51.2-1
- Update to 0.51.2

* Sat Nov 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.51.1-1
- Update to 0.51.1

* Fri Nov 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.50.0-1
- Update to 0.50.0

* Wed Nov 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.49.1-1
- Update to 0.49.1

* Wed Nov 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.48.1-1
- Update to 0.48.1

* Sun Nov 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.46.2-1
- Update to 0.46.2

* Fri Nov 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.45.0-1
- Update to 0.45.0

* Tue Nov 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.44.1-1
- Update to 0.44.1

* Mon Nov 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.43.0-1
- Update to 0.43.0

* Sun Nov 15 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.42.0-1
- Update to 0.42.0

* Fri Nov 13 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.41.0-1
- Update to 0.41.0

* Thu Nov 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.40.1-1
- Update to 0.40.1

* Mon Nov 02 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.30.1-1
- Update to 0.30.1

* Mon Nov 02 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.30.0-1
- Update to 0.30.0

* Sun Nov 01 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.29.0-1
- Update to 0.29.0

* Sat Oct 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.28.0-1
- Update to 0.28.0

* Fri Oct 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.27.1-1
- Update to 0.27.1

* Thu Oct 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.26.1-1
- Update to 0.26.1

* Thu Oct 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.26.0-1
- Update to 0.26.0

* Wed Oct 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.25.1-1
- Update to 0.25.1

* Tue Oct 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.24.1-1
- Update to 0.24.1

* Tue Oct 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.24.0-1
- Update to 0.24.0

* Mon Oct 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.23.1-1
- Update to 0.23.1

* Sun Oct 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.23.0-1
- Update to 0.23.0

* Sun Oct 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.22.1-1
- Update to 0.22.1

* Sat Oct 24 2026 Caio Bruno <cbrunofb@gmail.com> - 0.22.0-1
- Initial package
