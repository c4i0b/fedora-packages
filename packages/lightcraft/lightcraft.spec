Name:           lightcraft
Version:        0.24.0
Release:        1%{?dist}
Summary:        Non-destructive photo library and raw developer

License:        MIT OR Apache-2.0
URL:            https://github.com/storytold/lightcraft
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst
Source2:        ui-feature.patch
# ui-egui imports craft::automation::ui, but craft's automation-agents
# forwards only "agents" to craft-automation. The workspace
# pin's features never reach the "-p lightcraft" graph, so request "ui" on the
# consumer edge. vendor-sources.py applies this before cargo vendor (a build-
# time edit leaves the feature's closure out of vendor.tar.zst and cargo then
# dies offline on the craft-libs git source); Source0 is repacked with the
# matching lock entry, so the prep section only has to guard the result.
# cargo-patch: ui-feature.patch
# harfbuzz-subset-sys compiles the subsetter from ../../src of its repo
# checkout (the crate lives in rust/), which a flattened vendor tree lacks;
# keep the pinned harfbuzz tree as its own source (see the prep step, and
# bump the rev when Cargo.lock moves it — the guard fails loud)
%global harfbuzz_rev f32ed1e548eaa8852bff47e49a90629a013a2faa
Source3:        https://github.com/storytold/harfbuzz/archive/%{harfbuzz_rev}.tar.gz

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  python3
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
LightCraft is a non-destructive photo library and raw developer. It organises
photos and develops raw files with a GPU pipeline, using XMP-style sidecar
metadata so originals are never modified.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
# autosetup honors only the last -a, so Source3 is unpacked by hand
tar -xf %{SOURCE3}
%cargo_prep -v vendor-deps
# git-sourced crates (craft-libs) need the source replacements cargo vendor
# printed; the prep macro only rewrites crates-io
cat vendor-deps/git-sources.conf >> .cargo/config.toml
# Fail loud instead of compiling without the feature: ui-feature.patch must
# already be baked into Source0 by vendor time (see the cargo-patch comment).
grep -q '^craft-automation = { workspace = true, features = \["ui"\] }$' crates/ui-egui/Cargo.toml \
    || { echo "error: ui-feature.patch missing from Source0; re-run vendoring" >&2
         exit 1; }
# cargo vendor flattens a git subdirectory package, so harfbuzz-subset-sys's
# ../../src (the harfbuzz repo root, two levels above rust/) resolves to the
# workspace root instead of the checkout. Make that path point at Source3;
# rewriting the vendored build.rs would break cargo's checksum instead.
grep -qF "harfbuzz.git?rev=%{harfbuzz_rev}" Cargo.lock \
    || { echo "error: Cargo.lock no longer pins harfbuzz %{harfbuzz_rev}; update harfbuzz_rev" >&2
         exit 1; }
test ! -e src
ln -s harfbuzz-%{harfbuzz_rev}/src src
%if 0%{?fedora} == 43
# F43's rustc pairs a pre-LLVM-19 backend with a newer stdarch: any use of
# the avx512 VNNI dpbusd intrinsics (512- and 256-bit) dies with "intrinsic
# signature mismatch" (toolchain-wide; docs/packaging/rust.md). cfg out
# candle-core's avx512-vnni kernels there and reroute the 256-bit vnni dot
# product to candle's own exact avx2 stand-in (q4k/q6k ranges don't
# saturate); q8_0, which needs true dpbusd, is gated off and falls back to
# candle's generic kernels. Asserts fail loud if candle reshapes the file.
python3 - <<'PYEOF'
import json, hashlib, pathlib
p = pathlib.Path("vendor-deps/candle-core/src/quantized/repack_x86.rs")
s = p.read_text()

attr = '#[target_feature(enable = "avx512f,avx512vnni,avx512bw")]'
assert s.count(attr) == 4, "candle repack_x86: expected 4 vnni kernels"
s = s.replace(attr, "    #[cfg(any())]\n" + attr)

old = """                    if lv == X86Level::Avx512Vnni {
                        matmul_unit_512(packed, lhs_q, kb, nt, m0, mt, dst_ptr, n);
                    } else {
                        matmul_unit_256(
                            packed,
                            lhs_q,
                            kb,
                            nt,
                            m0,
                            mt,
                            dst_ptr,
                            n,
                            lv == X86Level::AvxVnni,
                        );
                    }
"""
new = """                    matmul_unit_256(
                        packed,
                        lhs_q,
                        kb,
                        nt,
                        m0,
                        mt,
                        dst_ptr,
                        n,
                        lv == X86Level::AvxVnni,
                    );
"""
assert s.count(old) == 1, "candle repack_x86: dispatch shape drifted"
s = s.replace(old, new)

# gemv_fused is 512-bit only but gated on level() == Avx512Vnni by its caller;
# redirect its body to the 256-bit tier (math-correct even if ever reached)
old = """                    matmul_unit_512(
                        parts_ref[pi].0,
                        lhs_q,
                        kb,
                        nt,
                        m0,
                        mt,
                        dst_ptr as *mut f32,
                        n,
                    );
"""
new = """                    matmul_unit_256(
                        parts_ref[pi].0,
                        lhs_q,
                        kb,
                        nt,
                        m0,
                        mt,
                        dst_ptr as *mut f32,
                        n,
                        false,
                    );
"""
assert s.count(old) == 1, "candle repack_x86: gemv_fused shape drifted"
s = s.replace(old, new)

# 256-bit tier: reroute the vnni dot product to candle's own exact avx2
# stand-in (dp_avx2: maddubs+madd; q4k/q6k value ranges never saturate)
old = ', dp_vnni, "avx2,avxvnni,fma")'
assert s.count(old) == 2, "candle repack_x86: vnni macro args drifted"
s = s.replace(old, ', dp_avx2, "avx2,avxvnni,fma")')

# dp_vnni and q8_0_tile2_avxvnni still carry the broken intrinsics: cfg them
# out (q8_0 has no exact non-vnni kernel — select() gates the dtype off)
for dead in ('#[target_feature(enable = "avx2,avxvnni")]',
             '#[target_feature(enable = "avx2,avxvnni,fma")]'):
    assert s.count(dead) == 1, "candle repack_x86: vnni helper drifted"
    s = s.replace(dead, "    #[cfg(any())]\n" + dead)

old = """            PackedX86::Q8_0(tiles) => {
                for s in (0..8).step_by(2) {
                    kernels256::q8_0_tile2_avxvnni(
                        &tiles[nt * (kb * 8) + b * 8 + s],
                        &tiles[nt * (kb * 8) + b * 8 + s + 1],
                        &act_refs[..mt],
                        s,
                        &mut acc,
                    );
                }
            }
"""
new = """            // q8_0 has no exact non-vnni 256-bit kernel; select() gates it off
            PackedX86::Q8_0(_) => unreachable!("Q8_0 gated off without VNNI"),
"""
assert s.count(old) == 1, "candle repack_x86: Q8_0 arm drifted"
s = s.replace(old, new)

# never select q8_0 (needs true dpbusd); Avx512Vnni is already unreachable
old = "        D::Q8_0 => lv != X86Level::Avx2,"
assert s.count(old) == 1, "candle repack_x86: select() drifted"
s = s.replace(old, "        D::Q8_0 => lv == X86Level::Avx512Vnni,")

# never detect avx512vnni: level() falls through to AvxVnni/Avx2
det = 'is_x86_feature_detected!("avx512vnni")'
assert s.count(det) == 1, "candle repack_x86: level() drifted"
s = s.replace(det, "false")

p.write_text(s)
cj = pathlib.Path("vendor-deps/candle-core/.cargo-checksum.json")
d = json.loads(cj.read_text())
d["files"]["src/quantized/repack_x86.rs"] = hashlib.sha256(p.read_bytes()).hexdigest()
cj.write_text(json.dumps(d))
PYEOF
%endif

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
%{_bindir}/lightcraft
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*

%changelog
* Sat Dec 26 2026 Caio Bruno <cbrunofb@gmail.com> - 0.24.0-1
- Update to 0.24.0

* Mon Dec 14 2026 Caio Bruno <cbrunofb@gmail.com> - 0.23.0-1
- Update to 0.23.0

* Sun Nov 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.22.0-1
- Update to 0.22.0

* Thu Nov 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.21.1-1
- Update to 0.21.1

* Wed Nov 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.21.0-1
- Update to 0.21.0

* Mon Nov 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.20.0-1
- Update to 0.20.0

* Sat Nov 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.19.0-1
- Update to 0.19.0

* Thu Nov 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.18.1-1
- Update to 0.18.1

* Tue Nov 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.18.0-1
- Update to 0.18.0

* Sun Nov 01 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.17.0-1
- Update to 0.17.0

* Sat Oct 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.16.0-1
- Update to 0.16.0

* Wed Oct 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.15.0-1
- Update to 0.15.0

* Sun Oct 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.14.0-1
- Update to 0.14.0

* Fri Oct 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.13.0-1
- Update to 0.13.0

* Fri Oct 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.12.0-1
- Update to 0.12.0

* Wed Oct 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.11.0-1
- Update to 0.11.0

* Wed Oct 21 2026 Caio Bruno <cbrunofb@gmail.com> - 0.10.0-1
- Initial package
