# Electron payload: stripping corrupts the embedded snapshot; rpm 6 also
# fails on the empty debugsource list — see docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/opencode-desktop/.*$
%global __requires_exclude_from ^%{_libdir}/opencode-desktop/.*$

ExclusiveArch:  x86_64 aarch64

Name:           opencode-desktop-bin
Version:        2.7.0
Release:        1%{?dist}
Summary:        Desktop app for OpenCode, the open source AI coding agent (Electron)
Obsoletes:      opencode-desktop

License:        MIT
URL:            https://opencode.ai
Source0:        https://github.com/anomalyco/opencode/releases/download/v%{version}/opencode-desktop-linux-x86_64.rpm
Source1:        https://github.com/anomalyco/opencode/releases/download/v%{version}/opencode-desktop-linux-aarch64.rpm
Source2:        https://raw.githubusercontent.com/anomalyco/opencode/v%{version}/LICENSE

BuildRequires:  desktop-file-utils

Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver
# 2.6.1's bundled launcher is a symlink into the CLI package
Requires:       opencode

%description
Official desktop application (beta) for OpenCode, the open source AI coding
agent. Bundles its own Electron runtime.

%prep
%setup -T -q -c
# libarchive/bsdtar cannot parse RPMv4 payloads and old (EL10) cpio
# misreads payload sizes; rpm2archive streams a tar on every rpm version
%ifarch x86_64
rpm2archive %{SOURCE0} > payload.tgz
%else
rpm2archive %{SOURCE1} > payload.tgz
%endif
tar -xzf payload.tgz

%build

%install
appdir=%{buildroot}%{_libdir}/opencode-desktop
install -d "$appdir"
cp -a opt/OpenCode/. "$appdir"/
rm -f "$appdir"/resources/app-update.yml
# duplicate license notices: the canonical copies are shipped alongside the
# wrapper below when upstream provides them
rm -f "$appdir"/LICENSE.electron.txt "$appdir"/LICENSES.chromium.html

# Upstream's desktop Exec points at the CLI since 2.6.1, so derive the
# launcher from the bundle itself: one top-level executable, whatever its
# name (a regular file or a symlink into the CLI). Fail loud if that changes.
appbins="$(find opt/OpenCode -maxdepth 1 -mindepth 1 \( -type f -o -type l \) -perm /111 -printf '%f\n')"
if [ "$(printf '%s\n' "$appbins" | sed '/^$/d' | wc -l)" -ne 1 ]; then
  echo "cannot resolve the bundled executable (found: ${appbins:-none})" >&2
  exit 1
fi
appbin="$appbins"

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/opencode-desktop <<EOF
#!/bin/sh
exec %{_libdir}/opencode-desktop/$appbin "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/opencode-desktop

# rpm rejects an empty -f list, and 2.6.x ships neither metainfo nor the
# extra license notices; seed it with the wrapper we always install
filelist=%{_builddir}/%{name}-files.txt
: > "$filelist"
echo "%{_bindir}/opencode-desktop" >> "$filelist"

# Point upstream's desktop entries at our wrapper; keep their file names
# (they follow the app id and changed in the past)
for desktop in usr/share/applications/*.desktop; do
  sed -i 's|^Exec=.*|Exec=opencode-desktop %U|' "$desktop"
  install -Dpm644 "$desktop" "%{buildroot}%{_datadir}/applications/${desktop##*/}"
done

for png in usr/share/icons/hicolor/*/apps/*.png; do
  install -Dpm644 "$png" "%{buildroot}%{_datadir}/icons/hicolor/${png#*hicolor/}"
done

# Upstream churns optional payload metadata: ship what is present so a
# rename/removal/reintroduction needs no spec change
for meta in usr/share/metainfo/*.metainfo.xml; do
  [ -f "$meta" ] || continue
  install -Dpm644 "$meta" "%{buildroot}%{_datadir}/metainfo/${meta##*/}"
  echo "%{_datadir}/metainfo/${meta##*/}" >> "$filelist"
done
for lic in LICENSE.electron.txt LICENSES.chromium.html; do
  [ -f "opt/OpenCode/$lic" ] || continue
  install -Dpm644 "opt/OpenCode/$lic" "%{buildroot}%{_datadir}/licenses/%{name}/$lic"
  echo "%{_datadir}/licenses/%{name}/$lic" >> "$filelist"
done

install -pm644 %{SOURCE2} LICENSE

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files -f %{_builddir}/%{name}-files.txt
%license LICENSE
%{_libdir}/opencode-desktop/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png


%changelog
* Tue Dec 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.7.0-1
- Update to 2.7.0

* Tue Dec 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.6.7-1
- Update to 2.6.7

* Sun Dec 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.6.6-1
- Update to 2.6.6

* Sun Dec 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.6.5-1
- Update to 2.6.5

* Fri Dec 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.6.4-1
- Update to 2.6.4

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.6.3-1
- Update to 2.6.3

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.6.1-1
- Update to 2.6.1

* Thu Dec 10 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.5.1-1
- Update to 2.5.1

* Wed Dec 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.5.0-1
- Update to 2.5.0

* Tue Dec 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.6-1
- Update to 2.4.6

* Sat Dec 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.5-1
- Update to 2.4.5

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.4-1
- Update to 2.4.4

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 1.19.6-1
- Renamed from opencode-desktop (upstream binary bundle as-is; bundled runtime is the product, -bin policy)
