Name:           wordcraft
Version:        0.22.0
Release:        1%{?dist}
Summary:        Word processor with docx support, track changes and mail merge

License:        MIT OR Apache-2.0
URL:            https://github.com/storytold/wordcraft
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst
# harfbuzz-subset-sys compiles the subsetter from ../../src of its repo
# checkout (the crate lives in rust/), which a flattened vendor tree lacks;
# keep the pinned harfbuzz tree as a second source (see the prep step,
# and bump the rev when Cargo.lock moves it — the guard fails loud)
%global harfbuzz_rev f32ed1e548eaa8852bff47e49a90629a013a2faa
Source2:        https://github.com/storytold/harfbuzz/archive/%{harfbuzz_rev}.tar.gz

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc
# harfbuzz-subset-sys builds a C++ subsetter; mock ships gcc but not g++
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
WordCraft is an open-source, pure-Rust word processor with a familiar
workflow: the ribbon, styles, tables, track changes, references and mail
merge. It reads and writes .docx documents and runs natively on Linux.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
# autosetup honors only the last -a, so Source2 is unpacked by hand
tar -xf %{SOURCE2}
%cargo_prep -v vendor-deps
# git-sourced crates (craft-libs) need the source replacements cargo vendor
# printed; the prep macro only rewrites crates-io
cat vendor-deps/git-sources.conf >> .cargo/config.toml
# cargo vendor flattens a git subdirectory package, so harfbuzz-subset-sys's
# ../../src (the harfbuzz repo root, two levels above rust/) resolves to the
# workspace root instead of the checkout. Make that path point at Source2;
# rewriting the vendored build.rs would break cargo's checksum instead.
grep -qF "harfbuzz.git?rev=%{harfbuzz_rev}" Cargo.lock \
    || { echo "error: Cargo.lock no longer pins harfbuzz %{harfbuzz_rev}; update harfbuzz_rev" >&2
         exit 1; }
test ! -e src
ln -s harfbuzz-%{harfbuzz_rev}/src src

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
%{_bindir}/wordcraft
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*

%changelog
* Wed Dec 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.22.0-1
- Update to 0.22.0

* Wed Dec 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.21.0-1
- Update to 0.21.0

* Mon Dec 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.20.2-1
- Update to 0.20.2

* Sat Dec 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.20.1-1
- Update to 0.20.1

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.20.0-1
- Update to 0.20.0

* Thu Nov 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.19.1-1
- Update to 0.19.1

* Thu Nov 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.18.1-1
- Update to 0.18.1

* Wed Nov 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.18.0-1
- Update to 0.18.0

* Mon Nov 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.17.0-1
- Update to 0.17.0

* Sat Nov 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.16.0-1
- Update to 0.16.0

* Thu Nov 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.15.2-1
- Update to 0.15.2

* Wed Nov 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.15.1-1
- Update to 0.15.1

* Tue Nov 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.15.0-1
- Update to 0.15.0

* Sun Nov 01 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.14.0-1
- Update to 0.14.0

* Sat Oct 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.13.2-1
- Update to 0.13.2

* Wed Oct 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.12.0-1
- Update to 0.12.0

* Sun Oct 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.11.0-1
- Update to 0.11.0

* Fri Oct 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.10.0-1
- Update to 0.10.0

* Wed Oct 21 2026 Caio Bruno <cbrunofb@gmail.com> - 0.9.0-1
- Initial package
