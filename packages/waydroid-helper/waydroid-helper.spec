Name:           waydroid-helper
Version:        0.3.6
Release:        1%{?dist}
Summary:        A GUI application for Waydroid configuration and extension installation

License:        GPL-3.0-or-later
URL:            https://github.com/waydroid-helper/waydroid-helper
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz

BuildArch:      noarch

BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  gcc
BuildRequires:  python3-devel
BuildRequires:  cairo-devel
BuildRequires:  gtk4-devel
BuildRequires:  libadwaita-devel
BuildRequires:  gobject-introspection-devel
BuildRequires:  dbus-devel
BuildRequires:  gettext
BuildRequires:  systemd
BuildRequires:  desktop-file-utils

Requires:       python3
Requires:       gtk4
Requires:       libadwaita
Requires:       vte291-gtk4
Requires:       waydroid
Requires:       fakeroot
Requires:       python3-aiofiles
Requires:       python3-httpx
Requires:       python3-cairo
Requires:       python3-gobject >= 3.50
Requires:       python3-pywayland
Requires:       python3-yaml
Requires:       python3-dbus
Requires:       android-tools

Recommends:     bindfs
Recommends:     hicolor-icon-theme

%description
Waydroid Helper is a graphical user interface application that provides
a user-friendly way to configure Waydroid and install extensions,
including Magisk, ARM translation, and various Google services alternatives.

%prep
%autosetup -p1

%build
# embedded_window pulls the casilda subproject + wlroots-0.20; disable it
# since waydroid-helper is a noarch GTK/Python app with no embedded editor.
# gamepad hard-requires embedded_window upstream (meson .require()), and
# the Fedora meson macro passes --auto-features=enabled, which forces the
# auto feature on and dies in setup (v0.3.2) — disable it explicitly too.
%meson -Dembedded_window=disabled -Dgamepad=disabled
%meson_build

%install
%meson_install

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/com.jaoushingan.WaydroidHelper.desktop

%files
%license COPYING
%doc README.md
%{_bindir}/waydroid-helper
%{_bindir}/waydroid-cli
%{_datadir}/waydroid-helper/
%{_datadir}/applications/com.jaoushingan.WaydroidHelper.desktop
%{_datadir}/icons/hicolor/scalable/apps/com.jaoushingan.WaydroidHelper.svg
%{_datadir}/icons/hicolor/symbolic/apps/com.jaoushingan.WaydroidHelper-symbolic.svg
%{_metainfodir}/com.jaoushingan.WaydroidHelper.metainfo.xml
%{_datadir}/glib-2.0/schemas/com.jaoushingan.WaydroidHelper.gschema.xml
%{_datadir}/polkit-1/actions/com.jaoushingan.WaydroidHelper.policy
%{_datadir}/locale/*/LC_MESSAGES/*.mo
%{_datadir}/dbus-1/system.d/id.waydro.Mount.conf
%{_datadir}/dbus-1/system-services/id.waydro.Mount.service
%{_unitdir}/waydroid-mount.service
%{_userunitdir}/waydroid-monitor.service

%changelog
* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.3.6-1
- Update to 0.3.6

* Sun Dec 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.3.5-1
- Update to 0.3.5

* Sun Dec 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.3.4-1
- Update to 0.3.4

* Sun Dec 13 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.3.3-1
- Update to 0.3.3

* Mon Dec 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.3.2-1
- Update to 0.3.2

* Sat Dec 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.3.1-1
- Update to 0.3.1
- Disable embedded_window (casilda/wlroots-0.20): noarch GTK/Python builds
  ship no embedded editor

* Fri Oct 16 2026 Caio Bruno <cbrunofb@gmail.com> - 0.2.9-1
- Initial package
