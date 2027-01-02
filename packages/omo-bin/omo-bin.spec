# Upstream-published prebuilt binaries (bun-compiled standalone); stripping
# corrupts the embedded app data.
%global debug_package %{nil}
%global __strip /bin/true

ExclusiveArch:  x86_64 aarch64

Name:           omo-bin
Version:        5.1.213
Release:        1%{?dist}
Summary:        AI agent harness with multi-model orchestration and memory
Obsoletes:      omo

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
* Sat Jan 02 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.213-1
- Update to 5.1.213

* Fri Jan 01 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.209-1
- Update to 5.1.209

* Fri Jan 01 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.208-1
- Update to 5.1.208

* Thu Dec 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.207-1
- Update to 5.1.207

* Tue Dec 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.203-1
- Update to 5.1.203

* Mon Dec 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.201-1
- Update to 5.1.201

* Mon Dec 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.200-1
- Update to 5.1.200

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.198-1
- Update to 5.1.198

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.197-1
- Update to 5.1.197

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.196-1
- Update to 5.1.196

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.195-1
- Update to 5.1.195

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.194-1
- Update to 5.1.194

* Wed Dec 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.184-1
- Update to 5.1.184

* Sun Dec 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.164-1
- Update to 5.1.164

* Sat Dec 19 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.160-1
- Update to 5.1.160

* Fri Dec 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.154-1
- Update to 5.1.154

* Fri Dec 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.152-1
- Update to 5.1.152

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.141-1
- Update to 5.1.141

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.139-1
- Update to 5.1.139

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.135-1
- Update to 5.1.135

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.130-1
- Update to 5.1.130

* Tue Dec 15 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.120-1
- Update to 5.1.120

* Mon Dec 14 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.111-1
- Update to 5.1.111

* Sun Dec 13 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.108-1
- Update to 5.1.108

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.107-1
- Update to 5.1.107

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.106-1
- Update to 5.1.106

* Sun Dec 06 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.101-1
- Update to 5.1.101

* Sat Dec 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.99-1
- Update to 5.1.99

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.96-1
- Update to 5.1.96

* Thu Dec 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.92-1
- Update to 5.1.92

* Tue Dec 01 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.90-1
- Update to 5.1.90

* Mon Nov 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 5.1.88-1
- Update to 5.1.88

* Sun Nov 29 2026 Caio Bruno <cbrunofb@gmail.com> - 5.1.86-1
- Renamed from omo (upstream bun-compiled prebuilt binary shipped as-is, -bin policy)
