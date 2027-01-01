# Electron bundle shipped as an AppImage: the bundled runtime IS the product
# (-bin policy), extracted and installed as-is. License is PolyForm
# Noncommercial — not OSI, not Fedora-legal; acceptable for this personal
# (noncommercial) COPR only.
%global debug_package %{nil}
%global __strip /bin/true

# Bundled Electron must not leak into rpm provides/requires
%global __provides_exclude_from ^%{_libdir}/openbot/.*$
%global __requires_exclude_from ^%{_libdir}/openbot/.*$

ExclusiveArch:  x86_64 aarch64

Name:           openbot-bin
Version:        0.99.0
Release:        1%{?dist}
Summary:        Local-first desktop workspace for persistent AI teammates (Electron)

License:        PolyForm-Noncommercial-1.0.0
URL:            https://github.com/nightly-labs/openbot
Source0:        https://github.com/nightly-labs/openbot/releases/download/v%{version}/OpenBot-%{version}-x86_64.AppImage
Source1:        https://github.com/nightly-labs/openbot/releases/download/v%{version}/OpenBot-%{version}-arm64.AppImage
Source2:        https://raw.githubusercontent.com/nightly-labs/openbot/v%{version}/LICENSE

BuildRequires:  desktop-file-utils

Requires:       gtk3
Requires:       nss
Requires:       libsecret
Requires:       alsa-lib
Requires:       libXScrnSaver
Requires:       hicolor-icon-theme

%description
OpenBot is a local-first desktop workspace for persistent AI teammates: each
agent gets its own workspace and conversation, backed by local Codex App
Server, Claude Code, Grok, OpenCode, Gemini, Cursor, Cline, Kimi, Devin,
Copilot, Mistral or Hermes sessions, with queues, file transfers, an embedded
browser and agent-to-agent messaging in one desktop app.

This package ships the upstream Electron bundle (AppImage payload) as-is;
agent CLIs are downloaded by the app at first use or installed separately.

%prep
%setup -T -q -c
# the AppImage runtime self-extracts (static-pie, no fuse, headless-safe)
%ifarch x86_64
appimage=%{SOURCE0}
%else
appimage=%{SOURCE1}
%endif
chmod +x "$appimage"
"$appimage" --appimage-extract

%build

%install
appdir=%{buildroot}%{_libdir}/openbot
install -d "$appdir"
cp -a squashfs-root/. "$appdir"/
# electron-updater would try to write into the read-only payload
rm -f "$appdir"/resources/app-update.yml
# Upstream embeds build sources in the runtime payload: incompressible in the
# RPM (~40 MiB of download) and dead weight once installed
rm -rf "$appdir"/resources/remote-desktop-runtime/sources
# The licensed copy is already shipped once; the payload copy under resources/ stays
rm -f "$appdir"/LICENSES.chromium.html

# Desktop Exec points at the AppImage AppRun; rewrite to our wrapper and drop
# AppImage-specific metadata
sed -i -e 's|^Exec=.*|Exec=openbot %U|' -e '/^X-AppImage-Version=/d' \
    squashfs-root/openbot.desktop
install -Dpm644 squashfs-root/openbot.desktop \
    %{buildroot}%{_datadir}/applications/openbot.desktop

install -Dpm644 squashfs-root/usr/share/icons/hicolor/1600x1600/apps/openbot.png \
    %{buildroot}%{_datadir}/icons/hicolor/1600x1600/apps/openbot.png

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/openbot <<'EOF'
#!/bin/sh
# AppRun resolves APPDIR from its own location; preset it, this wrapper is
# not inside the payload
APPDIR=%{_libdir}/openbot exec %{_libdir}/openbot/AppRun "$@"
EOF
chmod 755 %{buildroot}%{_bindir}/openbot

install -pm644 %{SOURCE2} LICENSE
cp -a squashfs-root/LICENSE.electron.txt squashfs-root/LICENSES.chromium.html .

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/openbot.desktop

%files
%license LICENSE LICENSE.electron.txt LICENSES.chromium.html
%{_bindir}/openbot
%{_libdir}/openbot/
%{_datadir}/applications/openbot.desktop
%{_datadir}/icons/hicolor/1600x1600/apps/openbot.png

%changelog
* Fri Jan 01 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.99.0-1
- Update to 0.99.0

* Thu Dec 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.98.1-1
- Update to 0.98.1

* Wed Dec 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.98.0-1
- Update to 0.98.0

* Tue Dec 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.97.0-1
- Update to 0.97.0

* Mon Dec 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.96.9-1
- Update to 0.96.9

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.96.8-1
- Update to 0.96.8

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.96.7-1
- Update to 0.96.7

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.96.6-1
- Update to 0.96.6

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.96.5-1
- Update to 0.96.5

* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.96.2-1
- Update to 0.96.2

* Tue Dec 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.95.0-1
- Update to 0.95.0

* Tue Dec 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.94.0-1
- Update to 0.94.0

* Mon Dec 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.93.0-1
- Update to 0.93.0

* Fri Dec 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.92.0-1
- Update to 0.92.0

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.91.1-1
- Update to 0.91.1

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.90.0-1
- Update to 0.90.0

* Mon Dec 14 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.89.0-1
- Update to 0.89.0

* Fri Dec 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.88.0-1
- Update to 0.88.0

* Tue Dec 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.87.0-1
- Update to 0.87.0

* Tue Dec 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.86.1-1
- Update to 0.86.1

* Sun Dec 06 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.85.0-1
- Update to 0.85.0

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.84.0-1
- Update to 0.84.0

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.83.0-1
- Update to 0.83.0

* Thu Dec 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.82.0-1
- Update to 0.82.0

* Mon Nov 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.81.3-1
- Update to 0.81.3

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 0.81.2-1
- Initial package
