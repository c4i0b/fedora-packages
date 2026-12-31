# Bundled jpackage JVM/Compose-Skiko payload IS the product (-bin policy):
# upstream ships the Linux bundle as-is; building from source would need the
# full Kotlin/Gradle/Compose toolchain and Android-shared sources. Stripping
# corrupts the embedded runtime; rpm 6 fails on empty debugsource.
# See docs/packaging/general.md
%global debug_package %{nil}
%global __strip /bin/true

# Bundled runtime must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/levyra/.*$
%global __requires_exclude_from ^%{_libdir}/levyra/.*$

Name:           levyra-bin
Version:        3.3.0
Release:        1%{?dist}
Summary:        Music player with YouTube Music streaming and synced lyrics
Obsoletes:      levyra < %{version}-%{release}
Provides:       levyra = %{version}-%{release}
License:        GPL-3.0-only
URL:            https://github.com/LUC4N3X/Levyra-deepsound
Source0:        %{url}/releases/download/v%{version}/LEVYRA-Linux-%{version}-x64.rpm
Source1:        %{url}/raw/refs/tags/v%{version}/LICENSE

BuildRequires:  desktop-file-utils

# Upstream publishes Linux binaries for x86_64 only
ExclusiveArch:  x86_64

# libawt_xawt/libjsound and libskiko-linux-x64.so are bundled, so their
# NEEDED libraries must be declared here (bundle requires are excluded)
Requires:       alsa-lib
Requires:       fontconfig
Requires:       freetype
Requires:       harfbuzz
Requires:       libX11
Requires:       libXext
Requires:       libXi
Requires:       libXrender
Requires:       libXtst
Requires:       mesa-libGL
Requires:       vlc-libs
# vlcj (decode + audio) uses only the native codec and ALSA output plugins
Requires:       vlc-plugins-base
Requires:       vlc-plugin-pulseaudio
# ffmpeg decode is only a fallback for exotic formats
Recommends:     vlc-plugin-ffmpeg

%description
Levyra is a music player built with Kotlin and Compose Multiplatform. It
streams from YouTube Music and plays local files through the system VLC
libraries, with synced lyrics, offline downloads, playlists and radio.

This package ships the upstream Linux bundle, including its own JVM and
Skiko runtime; it is available for x86_64 only.

%prep
%setup -T -q -c
# libarchive/bsdtar cannot parse RPMv4 payloads and old (EL10) cpio
# misreads payload sizes; rpm2archive streams a tar on every rpm version
rpm2archive %{SOURCE0} > payload.tgz
tar -xzf payload.tgz

%build

%install
appdir=%{buildroot}%{_libdir}/levyra
install -d "$appdir"
cp -a opt/levyra/. "$appdir"/

# javac-only symbol data; no app jar or launcher references it
rm -f "$appdir/lib/runtime/lib/ct.sym"

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/levyra <<EOF
#!/bin/sh
exec %{_libdir}/levyra/bin/Levyra "\$@"
EOF
chmod 755 %{buildroot}%{_bindir}/levyra

# Upstream desktop Exec/Icon point into /opt; rewrite to our wrapper and
# install under the package name (upstream app id is levyra-Levyra)
desktop=$(find opt/levyra/lib -maxdepth 1 -name '*.desktop' -print -quit)
[ -n "$desktop" ] || exit 1
sed -i -e 's|^Exec=.*|Exec=levyra %U|' \
       -e 's|^Icon=.*|Icon=levyra|' \
       -e 's|^Comment=.*|Comment=Music player with YouTube Music streaming and synced lyrics|' \
       -e 's|^Categories=.*|Categories=Audio;AudioVideo;Music;|' \
       -e 's|^MimeType=.*|MimeType=|' "$desktop"
grep -q '^Exec=levyra' "$desktop" || exit 1
install -Dpm644 "$desktop" %{buildroot}%{_datadir}/applications/levyra.desktop

icon=$(find opt/levyra/lib -maxdepth 1 -name '*.png' -print -quit)
[ -n "$icon" ] || exit 1
install -Dpm644 "$icon" %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/levyra.png

install -pm644 %{SOURCE1} LICENSE

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files
%license LICENSE
%{_bindir}/levyra
%{_libdir}/levyra/
%{_datadir}/applications/*.desktop
%{_datadir}/icons/hicolor/*/apps/*.png

%changelog
* Thu Dec 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 3.3.0-1
- Update to 3.3.0

* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 3.2.13-1
- Update to 3.2.13

* Sun Dec 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 3.2.12-1
- Update to 3.2.12

* Mon Dec 14 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 3.2.11-1
- Update to 3.2.11

* Sun Dec 06 2026 Caio Bruno <cbrunofb@gmail.com> - 3.2.9-1
- Initial package
