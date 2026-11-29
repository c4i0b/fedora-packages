# Upstream-published prebuilt binaries (bun-compiled standalone); stripping
# corrupts the embedded app data.
%global debug_package %{nil}
%global __strip /bin/true

ExclusiveArch:  x86_64 aarch64

Name:           omo
Version:        5.1.86
Release:        1%{?dist}
Summary:        AI agent harness with multi-model orchestration and memory

License:        SUL-1.0
URL:            https://github.com/code-yeongyu/oh-my-openagent
Source0:        %{url}/raw/refs/tags/v%{version}/LICENSE.md
Source1:        %{url}/releases/download/v%{version}/omo-linux-x64
Source2:        %{url}/releases/download/v%{version}/omo-linux-arm64

%description
OmO turns prompts into finished work: one "omo" command with multi-model
orchestration, parallel agents, persistent memory and a large skill library.
Standalone binary embedding the Bun runtime and the senpi engine.

%prep
%setup -T -q -c

%build

%install
%ifarch x86_64
install -Dpm755 %{SOURCE1} %{buildroot}%{_bindir}/omo
%else
install -Dpm755 %{SOURCE2} %{buildroot}%{_bindir}/omo
%endif
install -Dpm644 %{SOURCE0} LICENSE

%check
# First run writes ~/.omo; keep it off the buildroot filesystem
HOME=%{_builddir}/omo-home %{buildroot}%{_bindir}/omo --version

%files
%license LICENSE
%{_bindir}/omo

%changelog
* Sun Nov 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.86-1
- Update to 5.1.86

* Fri Nov 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.84-1
- Update to 5.1.84

* Wed Nov 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.83-1
- Update to 5.1.83

* Sat Nov 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.81-1
- Update to 5.1.81

* Thu Nov 19 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.79-1
- Update to 5.1.79

* Wed Nov 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.77-1
- Update to 5.1.77

* Mon Nov 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.75-1
- Update to 5.1.75

* Sun Nov 15 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.72-1
- Update to 5.1.72

* Sun Nov 15 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.71-1
- Update to 5.1.71

* Sat Nov 14 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.70-1
- Update to 5.1.70

* Wed Nov 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.69-1
- Update to 5.1.69

* Tue Nov 10 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.68-1
- Update to 5.1.68

* Tue Nov 10 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.66-1
- Update to 5.1.66

* Mon Nov 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.65-1
- Update to 5.1.65

* Sat Nov 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.64-1
- Update to 5.1.64

* Sat Nov 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.63-1
- Update to 5.1.63

* Fri Nov 06 2026 Caio Bruno <cbrunofb@gmail.com> - 5.1.62-1
- Initial package
