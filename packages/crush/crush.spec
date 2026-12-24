%global goipath         github.com/charmbracelet/crush
Version:        1.2.1

%gometa -L -f

# the build-time downloaded Go toolchain is not annobin-instrumented: an empty
# debugsource list aborts the build
%global debug_package %{nil}

%bcond_with check

Name:           crush
Release:        1%{?dist}
Summary:        Agentic coding assistant for the terminal

License:        FSL-1.1-MIT
URL:            https://github.com/charmbracelet/crush
Source0:        %{gosource}
Source1:        %{archivename}-vendor.tar.bz2

BuildRequires:  go-vendor-tools

%generate_buildrequires
%go_vendor_license_buildrequires

%description
A powerful terminal-based AI assistant for developers, providing
intelligent coding assistance directly in your terminal. Supports a wide
range of LLM providers, LSP integration for context, MCP servers and
session management.

%prep
%goprep -p1
tar -xf %{S:1}

%build
%global gomodulesmode GO111MODULE=on
# f43/f44 ship go 1.26 while go.mod requires 1.27; fetch the toolchain at build time (network is on)
export GOTOOLCHAIN=auto
%gobuild -o %{gobuilddir}/bin/crush -ldflags "-X github.com/charmbracelet/crush/internal/version.Version=%{version}" %{goipath}

%install
%go_vendor_license_install
install -m 0755 -vd                     %{buildroot}%{_bindir}
install -m 0755 -vp %{gobuilddir}/bin/* %{buildroot}%{_bindir}/

%{gobuilddir}/bin/crush completion bash > crush.bash
%{gobuilddir}/bin/crush completion zsh  > _crush
%{gobuilddir}/bin/crush completion fish > crush.fish
install -Dpm644 crush.bash %{buildroot}%{bash_completions_dir}/crush
install -Dpm644 _crush     %{buildroot}%{zsh_completions_dir}/_crush
install -Dpm644 crush.fish %{buildroot}%{fish_completions_dir}/crush.fish

%{gobuilddir}/bin/crush man > crush.1
install -Dpm644 crush.1 %{buildroot}%{_mandir}/man1/crush.1

%if %{with check}
%check
%gocheck2
%endif

%files -f %{go_vendor_license_filelist}
%doc README.md
%{_bindir}/crush
%{bash_completions_dir}/crush
%dir %{_datadir}/zsh
%dir %{_datadir}/zsh/site-functions
%{zsh_completions_dir}/_crush
%dir %{_datadir}/fish
%dir %{_datadir}/fish/vendor_completions.d
%{fish_completions_dir}/crush.fish
%{_mandir}/man1/crush.1*

%changelog
* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 1.2.1-1
- Update to 1.2.1

* Thu Dec 24 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 1.2.0-1
- Update to 1.2.0

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 1.1.0-1
- Update to 1.1.0

* Fri Dec 11 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 1.0.0-1
- Update to 1.0.0

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.105.0-1
- Update to 0.105.0

* Sat Nov 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.104.0-1
- Update to 0.104.0

* Fri Nov 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.103.0-1
- Update to 0.103.0

* Thu Nov 19 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.102.0-1
- Update to 0.102.0

* Thu Nov 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.101.0-1
- Update to 0.101.0

* Thu Nov 05 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.100.0-1
- Update to 0.100.0

* Thu Oct 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.99.0-1
- Update to 0.99.0

* Fri Oct 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.98.2-1
- Update to 0.98.2

* Tue Oct 20 2026 Caio Bruno <cbrunofb@gmail.com> - 0.98.1-1
- Initial package
