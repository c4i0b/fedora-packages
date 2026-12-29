# Bun-compiled standalone binary; stripping corrupts its embedded app data.
%global debug_package %{nil}
%global __strip /bin/true

%ifarch x86_64
%global a x64
%global buna x64
%elifarch aarch64
%global a arm64
%global buna aarch64
%endif

ExclusiveArch:  x86_64 aarch64

Name:           opencode
Version:        2.7.0
Release:        1%{?dist}
Summary:        Open source AI coding agent for the terminal, IDE, and desktop

License:        MIT
URL:            https://opencode.ai
Source0:        https://github.com/anomalyco/opencode/archive/refs/tags/v%{version}.tar.gz
# Bun builds the standalone binary; pinned so the same spec revision always
# builds identically — refresh alongside version bumps (floating "latest" made
# the SRPM non-reproducible)
%global bun_version 1.4.4
Source1:        https://github.com/oven-sh/bun/releases/download/bun-v%{bun_version}/bun-linux-x64.zip
Source2:        https://github.com/oven-sh/bun/releases/download/bun-v%{bun_version}/bun-linux-aarch64.zip

BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  python3
BuildRequires:  nodejs-npm
BuildRequires:  unzip

%description
opencode is an open source AI coding agent that helps you write code in your
terminal, IDE, or desktop. It supports 75+ LLM providers (including local
models), LSP integration, multi-session workflows, GitHub Copilot and ChatGPT
login, and the Model Context Protocol (MCP).

%prep
%autosetup -n opencode-%{version} -p1
%ifarch x86_64
unzip -q %{SOURCE1}
%else
unzip -q %{SOURCE2}
%endif
chmod +x bun-linux-%{buna}/bun

%build
BUN=%{_builddir}/opencode-%{version}/bun-linux-%{buna}/bun
# Writable npm prefix (npm -g hits EACCES in /usr) + toolchain in PATH for
# postinstall scripts calling bare names
export npm_config_prefix=%{_builddir}/.npm-global
export PATH=$(dirname "$BUN"):%{_builddir}/.npm-global/bin:$PATH
npm install -g node-gyp

"$BUN" install
cd packages/cli
# 2.6.1 moved the embedded web UI from a Vite app to a wasm32 Rust build
# driven by pwsh + wasm-bindgen-cli; upstream's --skip-web-ui is the supported
# headless path (the desktop app ships its own UI in opencode-desktop-bin)
OPENCODE_VERSION=%{version} OPENCODE_CHANNEL=latest \
  "$BUN" run script/build.ts --single --skip-install --skip-web-ui

%install
export HOME=%{_builddir}/oc-home
mkdir -p "$HOME"

BIN=packages/cli/dist/cli-linux-%{a}/bin/opencode
install -Dpm755 "$BIN" %{buildroot}%{_bindir}/opencode

"$BIN" --completions bash > opencode.bash
"$BIN" --completions zsh  > _opencode
"$BIN" --completions fish > opencode.fish
install -Dpm644 opencode.bash %{buildroot}%{bash_completions_dir}/opencode
install -Dpm644 _opencode     %{buildroot}%{zsh_completions_dir}/_opencode
install -Dpm644 opencode.fish %{buildroot}%{fish_completions_dir}/opencode.fish

%check
%{buildroot}%{_bindir}/opencode --version

%files
%license LICENSE
%{_bindir}/opencode
%{bash_completions_dir}/opencode
%dir %{_datadir}/zsh
%dir %{_datadir}/zsh/site-functions
%{zsh_completions_dir}/_opencode
%dir %{_datadir}/fish
%dir %{_datadir}/fish/vendor_completions.d
%{fish_completions_dir}/opencode.fish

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

* Thu Dec 03 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.4-1
- Update to 2.4.4

* Mon Nov 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.3-1
- Update to 2.4.3

* Thu Nov 26 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.2-1
- Update to 2.4.2

* Wed Nov 25 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.4.1-1
- Update to 2.4.1

* Wed Nov 18 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.3.2-1
- Update to 2.3.2

* Tue Nov 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.3.1-1
- Update to 2.3.1

* Fri Nov 13 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.3.0-1
- Update to 2.3.0

* Tue Nov 10 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.2.7-1
- Update to 2.2.7

* Sat Nov 07 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.2.6-1
- Update to 2.2.6

* Sat Oct 31 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.2.5-1
- Update to 2.2.5

* Fri Oct 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.2.4-1
- Update to 2.2.4

* Fri Oct 30 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.2.3-1
- Update to 2.2.3

* Thu Oct 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.2.2-1
- Update to 2.2.2

* Thu Oct 29 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.2.1-1
- Update to 2.2.1

* Tue Oct 27 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.2.0-1
- Update to 2.2.0

* Fri Oct 23 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.1.4-1
- Update to 2.1.4

* Thu Oct 22 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.1.3-1
- Update to 2.1.3

* Wed Oct 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.1.2-1
- Update to 2.1.2

* Tue Oct 20 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.1.1-1
- Update to 2.1.1

* Fri Oct 16 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 2.0.32-1
- Update to 2.0.32

* Fri Oct 16 2026 Caio Bruno <cbrunofb@gmail.com> - 2.0.31-1
- Initial package
