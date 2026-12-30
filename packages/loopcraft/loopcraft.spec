# Upstream has no stable tags/releases yet (nightly prereleases only): pinned
# commit snapshot, bump manually. Once a stable release exists, add
# packages/loopcraft/upstream (storytold/loopcraft) and track releases.
%global commit c18f997803778656418abff2c1646969107b638f

Name:           loopcraft
Version:        0.1.1
Release:        1%{?dist}
Summary:        Pattern-based music workstation with step sequencer and mixer

License:        MIT OR Apache-2.0
URL:            https://github.com/storytold/loopcraft
Source0:        %{url}/archive/%{commit}/%{name}-%{commit}.tar.gz
Source1:        vendor.tar.zst

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc
BuildRequires:  gcc-c++
# cpal -> alsa-sys resolves libasound via pkg-config
BuildRequires:  pkgconfig(alsa)
BuildRequires:  desktop-file-utils

# Bin-only crate: do not install sources into the cargo registry
%global cargo_install_lib false

# craft trees (wgpu/egui closure) can outgrow COPR's 5 h timeout on
# slow workers at single-unit codegen with full debug info: parallelize
# codegen and skip DWARF (no debug package is shipped anyway)
%global rustflags_codegen_units 16
%global rustflags_debuginfo 0

# Release profile strips the binary and vendor sources trip the shebang BRP
%global debug_package %{nil}

# winit/wgpu dlopen these at runtime; Rust binaries declare no auto-deps
Requires:       libX11%{?_isa}
Requires:       libX11-xcb%{?_isa}
Requires:       libXcursor%{?_isa}
Requires:       libXi%{?_isa}
Requires:       libxkbcommon%{?_isa}
Requires:       libxkbcommon-x11%{?_isa}
Requires:       libxcb%{?_isa}
Requires:       libwayland-client%{?_isa}
Requires:       vulkan-loader%{?_isa}

%description
LoopCraft is an open-source pattern-based music workstation built in pure
Rust. It combines a step sequencer and piano roll, an arrangement playlist
and a mixer with built-in synthesisers and effects, MIDI import and export
and WAV, FLAC, MP3 and OGG export. It ships loopcraft-cli for headless
rendering, conversion and scripting.

%prep
%autosetup -n %{name}-%{commit} -p1 -a 1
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
%{__cargo} build %{?_smp_mflags} -Z avoid-dev-deps --profile rpm -p %{name} -p %{name}-cli
# build the CLI docs example separately so its dev-dependencies are not
# unified into the shipped binaries
%{__cargo} build %{?_smp_mflags} --profile rpm -p %{name}-cli --example man-and-completions

%install
install -Dm755 target/release/%{name} %{buildroot}%{_bindir}/%{name}
install -Dm755 target/release/%{name}-cli %{buildroot}%{_bindir}/%{name}-cli

target/release/examples/man-and-completions cli-docs
install -Dm644 -t %{buildroot}%{_mandir}/man1 cli-docs/*.1
install -Dm644 cli-docs/%{name}-cli.bash \
    %{buildroot}%{_datadir}/bash-completion/completions/%{name}-cli
install -Dm644 cli-docs/_%{name}-cli \
    %{buildroot}%{_datadir}/zsh/site-functions/_%{name}-cli
install -Dm644 cli-docs/%{name}-cli.fish \
    %{buildroot}%{_datadir}/fish/vendor_completions.d/%{name}-cli.fish

# upstream churns its app id between releases (ai.storyteller.* renames):
# derive it from the desktop file and carry the same one to the other metadata
app_id=$(basename packaging/linux/*.desktop .desktop)
install -Dm644 "packaging/linux/$app_id.desktop" \
    "%{buildroot}%{_datadir}/applications/$app_id.desktop"

# the metainfo carries @VERSION@/@DATE@ placeholders (honour reproducible
# builds when SOURCE_DATE_EPOCH is set)
metainfo=packaging/linux/$app_id.metainfo.xml.in
metainfo_date="$(date -u -d "@${SOURCE_DATE_EPOCH:-$(date +%%s)}" +%%F)"
grep -q '@VERSION@' "$metainfo" && grep -q '@DATE@' "$metainfo" \
    || { echo "error: metainfo placeholders changed in $metainfo" >&2; exit 1; }
install -d %{buildroot}%{_metainfodir}
sed -e "s/@VERSION@/%{version}/g" -e "s/@DATE@/$metainfo_date/g" "$metainfo" \
    > "%{buildroot}%{_metainfodir}/$app_id.metainfo.xml"

install -Dm644 "packaging/linux/$app_id.mime.xml" \
    "%{buildroot}%{_datadir}/mime/packages/$app_id.xml"

# ship whatever sizes upstream provides (they change between releases)
for icon in assets/app-icon/hicolor/*/apps/*.png assets/app-icon/hicolor/*/apps/*.svg; do
    [ -e "$icon" ] || continue
    install -Dm644 "$icon" "%{buildroot}%{_datadir}/icons/hicolor/${icon#assets/app-icon/hicolor/}"
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop
HOME=%{_builddir} %{buildroot}%{_bindir}/%{name}-cli --version >/dev/null

%files
%license LICENSE-APACHE LICENSE-MIT NOTICE assets/fonts/OFL-RobotoCondensed.txt
%doc README.md ATTRIBUTION.md
%{_bindir}/%{name}
%{_bindir}/%{name}-cli
%{_mandir}/man1/%{name}-cli*.1*
%{_datadir}/bash-completion/completions/%{name}-cli
%{_datadir}/zsh/site-functions/_%{name}-cli
%{_datadir}/fish/vendor_completions.d/%{name}-cli.fish
%{_datadir}/applications/*.desktop
%{_metainfodir}/*.metainfo.xml
%{_datadir}/mime/packages/*.xml
%{_datadir}/icons/hicolor/*/apps/*

%changelog
* Wed Dec 30 2026 Caio Bruno <cbrunofb@gmail.com> - 0.1.1-1
- Initial package
