# Upstream ships only an Electron bundle (zip/AppImage) for Linux: the
# bundled runtime IS the product (-bin policy). The zip has no desktop entry
# or icon, so this spec provides both.
#
# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/logseq/.*$
%global __requires_exclude_from ^%{_libdir}/logseq/.*$

ExclusiveArch:  x86_64 aarch64

Name:           logseq-bin
Version:        2.0.4
Release:        1%{?dist}
Summary:        Privacy-first outliner and note-taking app (Electron)

License:        AGPL-3.0-only
URL:            https://github.com/logseq/logseq
Source0:        %{url}/releases/download/%{version}/Logseq-linux-x86_64-%{version}.zip
Source1:        %{url}/releases/download/%{version}/Logseq-linux-arm64-%{version}.zip
Source2:        %{url}/raw/refs/tags/%{version}/LICENSE.md
Source3:        %{url}/raw/refs/tags/%{version}/resources/icons/logseq.png

BuildRequires:  desktop-file-utils
BuildRequires:  unzip
BuildRequires:  patchelf

# Electron shared libraries (the bundle carries its own runtime, so its
# NEEDED entries are excluded and must be declared here)
Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver
Requires:       libXtst
Requires:       libnotify
Requires:       at-spi2-core
Requires:       libuuid
Requires:       libstdc++
Requires:       mesa-libgbm
Requires:       systemd-libs
Requires:       xdg-utils
Recommends:     libappindicator-gtk3

%description
Logseq is a privacy-first outliner for notes, tasks and knowledge bases.
Notes are stored as plain Markdown and Org files in a local graph, so they
stay portable and easy to version. Bundles its own Electron runtime.

%prep
%setup -T -q -c
%ifarch x86_64
unzip -q %{SOURCE0}
%else
unzip -q %{SOURCE1}
%endif

%build

%install
appdir=%{buildroot}%{_libdir}/logseq
install -d "$appdir"
cp -a . "$appdir"/
rm -f "$appdir"/resources/app-update.yml
# canonical notices at the buildroot root; the payload copies are unreferenced
mv "$appdir"/LICENSE.electron.txt "$appdir"/LICENSES.chromium.html .

[ -x "$appdir"/logseq ] || { echo "upstream bundle lacks logseq (renamed?)" >&2; exit 1; }

# The bundled zvec native binding carries a CI-only RUNPATH
# (/__w/zvec-node/...): brp rejects invalid runpaths and every NEEDED
# library resolves from the system, so drop it instead of shipping it
found=0
for binding in "$appdir"/resources/app.asar.unpacked/node_modules/@zvec/bindings-linux-*/*.node; do
  [ -f "$binding" ] || continue
  patchelf --remove-rpath "$binding"
  found=1
done
[ "$found" = 1 ] || { echo "zvec native binding not found (layout changed?)" >&2; exit 1; }

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/logseq <<EOF
#!/bin/sh
exec %{_libdir}/logseq/logseq "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/logseq

# Upstream ships no desktop entry: provide one for the wrapper
install -d %{buildroot}%{_datadir}/applications
cat > %{buildroot}%{_datadir}/applications/logseq.desktop <<EOF
[Desktop Entry]
Name=Logseq
Comment=Privacy-first outliner for notes and knowledge bases
Exec=logseq %U
Icon=logseq
Terminal=false
Type=Application
Categories=Office;TextEditor;
StartupWMClass=logseq
MimeType=x-scheme-handler/logseq;
EOF
chmod 644 %{buildroot}%{_datadir}/applications/logseq.desktop

install -Dpm644 %{SOURCE3} %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/logseq.png

install -pm644 %{SOURCE2} LICENSE.md

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE.md LICENSE.electron.txt LICENSES.chromium.html
%{_bindir}/logseq
%{_libdir}/logseq/
%{_datadir}/applications/logseq.desktop
%{_datadir}/icons/hicolor/*/apps/logseq.png

%changelog
* Fri Dec 11 2026 Caio Bruno <cbrunofb@gmail.com> - 2.0.4-1
- Initial package (upstream Electron bundle, -bin policy)
