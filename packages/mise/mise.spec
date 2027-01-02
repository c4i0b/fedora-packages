Name:           mise
Version:        2027.1.0
Release:        1%{?dist}
Summary:        Polyglot runtime and tool version manager (modern asdf)

License:        MIT
URL:            https://github.com/jdx/mise
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz
Source1:        vendor.tar.zst

BuildRequires:  cargo-rpm-macros
BuildRequires:  gcc-c++
BuildRequires:  cmake
BuildRequires:  openssl-devel

# Bin-only crate: do not install sources into the cargo registry
%global cargo_install_lib false
# debugsource trips brp-mangle-shebangs on vendored crate inner attrs
%global debug_package %{nil}

# nil debug_package + huge workspace: the rpm profile's debuginfo and single
# codegen unit blow past the COPR timeout on 2-vCPU builders; the cargo_prep
# macro bakes both into the [profile.rpm] config it writes
%global rustflags_debuginfo 0
%global rustflags_codegen_units 16

%description
Mise manages runtime and tool versions per project, directory or globally:
node, python, go, terraform and hundreds of other tools, plus environment
variables and tasks. A fast single-binary replacement for asdf, nvm, pyenv
and friends.

%prep
%autosetup -n %{name}-%{version} -p1 -a 1
%cargo_prep -v vendor-deps
cat vendor-deps/git-sources.conf >> .cargo/config.toml

%build
%cargo_build

%install
%cargo_install

%{buildroot}%{_bindir}/mise completion bash > mise.bash
%{buildroot}%{_bindir}/mise completion zsh  > _mise
%{buildroot}%{_bindir}/mise completion fish > mise.fish
install -Dpm644 mise.bash %{buildroot}%{bash_completions_dir}/mise
install -Dpm644 _mise     %{buildroot}%{zsh_completions_dir}/_mise
install -Dpm644 mise.fish %{buildroot}%{fish_completions_dir}/mise.fish

%check
%{buildroot}%{_bindir}/mise --version

%files
%license LICENSE
%doc README.md
%{_bindir}/mise
%{bash_completions_dir}/mise
%dir %{_datadir}/zsh
%dir %{_datadir}/zsh/site-functions
%{zsh_completions_dir}/_mise
%dir %{_datadir}/fish
%dir %{_datadir}/fish/vendor_completions.d
%{fish_completions_dir}/mise.fish

%changelog
* Sat Jan 02 2027 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2027.1.0-1
- Update to 2027.1.0

* Thu Dec 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.23-1
- Update to 2026.12.23

* Wed Dec 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.22-1
- Update to 2026.12.22

* Mon Dec 28 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.21-1
- Update to 2026.12.21

* Sun Dec 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.20-1
- Update to 2026.12.20

* Sat Dec 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.19-1
- Update to 2026.12.19

* Wed Dec 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.16-1
- Update to 2026.12.16

* Tue Dec 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.15-1
- Update to 2026.12.15

* Sun Dec 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.14-1
- Update to 2026.12.14

* Sat Dec 19 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.13-1
- Update to 2026.12.13

* Fri Dec 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.12-1
- Update to 2026.12.12

* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.11-1
- Update to 2026.12.11

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.10-1
- Update to 2026.12.10

* Wed Dec 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.9-1
- Update to 2026.12.9

* Tue Dec 15 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.8-1
- Update to 2026.12.8

* Sat Dec 12 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.7-1
- Update to 2026.12.7

* Wed Dec 09 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.6-1
- Update to 2026.12.6

* Tue Dec 08 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.5-1
- Update to 2026.12.5

* Sun Dec 06 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.4-1
- Update to 2026.12.4

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.3-1
- Update to 2026.12.3

* Thu Dec 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.2-1
- Update to 2026.12.2

* Tue Dec 01 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.12.0-1
- Update to 2026.12.0

* Sun Nov 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.15-1
- Update to 2026.11.15

* Wed Nov 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.14-1
- Update to 2026.11.14

* Sat Nov 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.12-1
- Update to 2026.11.12

* Fri Nov 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.11-1
- Update to 2026.11.11

* Wed Nov 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.10-1
- Update to 2026.11.10

* Wed Nov 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2026.11.9-1
- Update to 2026.11.9

* Thu Oct 29 2026 Caio Bruno <cbrunofb@gmail.com> - 2026.10.23-1
- Initial package
