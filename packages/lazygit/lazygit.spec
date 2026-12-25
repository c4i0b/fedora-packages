%global goipath         github.com/jesseduffield/lazygit
Version:        0.69.0

%gometa -L -f

# the build-time downloaded Go toolchain is not annobin-instrumented: an empty
# debugsource list aborts the build
%global debug_package %{nil}

%bcond_with check

Name:           lazygit
Release:        1%{?dist}
Summary:        Simple terminal UI for git commands

License:        MIT
URL:            https://github.com/jesseduffield/lazygit
# refs/tags disambiguates: upstream keeps a release BRANCH alongside each
# tag, and plain archive/v<ver>.tar.gz 300s with an error page
Source0:        https://github.com/jesseduffield/lazygit/archive/refs/tags/v%{version}/%{archivename}.tar.gz
Source1:        %{archivename}-vendor.tar.bz2

Recommends:     bash-completion
Recommends:     git

BuildRequires:  go-vendor-tools

%generate_buildrequires
%go_vendor_license_buildrequires

%description
A simple terminal UI for git commands, written in Go with the gocui library.
It offers a keyboard-driven interface for staging, committing, branching,
rebasing and interacting with the reflog, stash and worktrees.

%prep
%goprep -p1
tar -xf %{S:1}

%build
%global gomodulesmode GO111MODULE=on
# f43/f44 ship go 1.26 while go.mod requires 1.27; fetch the toolchain at build time (network is on)
export GOTOOLCHAIN=auto
%gobuild -o %{gobuilddir}/bin/lazygit -ldflags "-X main.version=%{version}" %{goipath}

%install
%go_vendor_license_install
install -m 0755 -vd                     %{buildroot}%{_bindir}
install -m 0755 -vp %{gobuilddir}/bin/* %{buildroot}%{_bindir}/

%{gobuilddir}/bin/lazygit completion bash > lazygit.bash
%{gobuilddir}/bin/lazygit completion zsh  > _lazygit
%{gobuilddir}/bin/lazygit completion fish > lazygit.fish
install -Dpm644 lazygit.bash %{buildroot}%{bash_completions_dir}/lazygit
install -Dpm644 _lazygit     %{buildroot}%{zsh_completions_dir}/_lazygit
install -Dpm644 lazygit.fish %{buildroot}%{fish_completions_dir}/lazygit.fish

%if %{with check}
%check
%gocheck2
%endif

%files -f %{go_vendor_license_filelist}
%doc README.md
%{_bindir}/lazygit
%{bash_completions_dir}/lazygit
%dir %{_datadir}/zsh
%dir %{_datadir}/zsh/site-functions
%{zsh_completions_dir}/_lazygit
%dir %{_datadir}/fish
%dir %{_datadir}/fish/vendor_completions.d
%{fish_completions_dir}/lazygit.fish

%changelog
* Fri Dec 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.69.0-1
- Update to 0.69.0

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.68.0-1
- Update to 0.68.0

* Thu Dec 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.67.0-1
- Update to 0.67.0

* Sun Nov 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.66.3-1
- Update to 0.66.3

* Fri Oct 16 2026 Caio Bruno <cbrunofb@gmail.com> - 0.66.2-1
- Initial package
