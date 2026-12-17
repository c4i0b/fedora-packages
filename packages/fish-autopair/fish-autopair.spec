Name:           fish-autopair
Version:        2.1.0
Release:        1%{?dist}
Summary:        Automatic insertion of matching brackets and quotes for the fish shell
BuildArch:      noarch

License:        MIT
URL:            https://github.com/jorgebucaran/autopair.fish
Source0:        https://github.com/jorgebucaran/autopair.fish/archive/refs/tags/%{version}.tar.gz

BuildRequires:  fish
Requires:       fish

%description
Automatic insertion of matching brackets and quotes for the fish shell

%prep
%autosetup -n autopair.fish-%{version}

%build

%install
# upstream drops vendor dirs between releases (2.1.0 has only conf.d): ship
# whatever it actually installs instead of a file-glob that matches nothing
filelist=%{_builddir}/%{name}-files.txt
: > "$filelist"
install_vendor() {
  # $2: vendor subdir; conf.d already ends in .d, the others do not
  [ -d "$1" ] || return 0
  for f in "$1"/*.fish; do
    install -Dpm644 "$f" "%{buildroot}%{_datadir}/fish/vendor_$2/$(basename "$f")"
    echo "%{_datadir}/fish/vendor_$2/$(basename "$f")" >> "$filelist"
  done
}
install_vendor conf.d conf.d
install_vendor functions functions.d
install_vendor completions completions.d

%check
for f in conf.d/*.fish functions/*.fish completions/*.fish; do
  if [ -f "$f" ]; then
    fish -n "$f"
  fi
done

%files -f %{_builddir}/%{name}-files.txt
%license LICENSE.md

%changelog
* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.1.0-1
- Update to 2.1.0

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.0.0-1
- Update to 2.0.0

* Sat Oct 17 2026 Caio Bruno <cbrunofb@gmail.com> - 1.0.4-1
- Initial package