# Official npm bundle, same packaging as openclaw: upstream publishes a fully
# bundled esbuild dist (the npm package.json ships with dependencies emptied),
# so the payload is plain JavaScript with no native addons and no build-time
# npm install — noarch.
Name:           devcontainers-cli
Version:        0.93.0
Release:        1%{?dist}
Summary:        Reference CLI for building and running Development Containers

License:        MIT
URL:            https://github.com/devcontainers/cli
Source0:        https://registry.npmjs.org/@devcontainers/cli/-/cli-%{version}.tgz

BuildArch:      noarch

# Single source for the wrapped Node major; the nodejsXX package names and
# the versioned /usr/bin/node-XX interpreter both derive from it
%global node_major 24
%global node_pkg nodejs%{node_major}

BuildRequires:  %{node_pkg}
# Fedora/CentOS nodejs is small-icu: the string-width copy inlined in the
# bundle keeps an Intl.Segmenter and segment() derefs a null BreakIterator
# without the full-i18n data, killing the process (SIGSEGV, nodejs/node#51752).
# `--help` lays its output out through string-width, so ICU data is required
# at build time (the check probes it) and at runtime
BuildRequires:  %{node_pkg}-full-i18n
Requires:       %{node_pkg}
Requires:       %{node_pkg}-full-i18n
# OCI backend used by the up/build/exec commands (docker works too)
Recommends:     podman

# env-node shebang inside the payload tree; the /usr/bin wrapper is the entrypoint
%global __brp_mangle_shebangs %{nil}

%description
The Dev Container CLI takes a devcontainer.json and creates and configures a
dev container from it (build, up, exec, features and templates commands),
talking to a local Docker or Podman backend. This package ships the official
npm bundle of @devcontainers/cli.

%prep
%autosetup -n package

%build
# dist/spec-node/devContainersSpecCLI.js is upstream's production bundle:
# every dependency is inlined and only Node builtins are require()d

%install
install -d -m755 %{buildroot}%{_prefix}/lib/node_modules/%{name}
cp -a . %{buildroot}%{_prefix}/lib/node_modules/%{name}/

install -Dpm755 /dev/null %{buildroot}%{_bindir}/devcontainer
cat > %{buildroot}%{_bindir}/devcontainer <<'EOF'
#!/bin/sh
exec /usr/bin/node-%{node_major} %{_prefix}/lib/node_modules/devcontainers-cli/devcontainer.js "$@"
EOF

# Yargs has completion() enabled but no `completion` command (no script to
# print); ship the canonical yargs boilerplate — candidates are generated
# dynamically by the binary via --get-yargs-completions, nothing hand-written
install -Dpm644 /dev/null %{buildroot}%{_datadir}/bash-completion/completions/devcontainer
cat > %{buildroot}%{_datadir}/bash-completion/completions/devcontainer <<'EOF'
# canonical yargs completion shim
_devcontainer_completion() {
  local cur_word
  cur_word="${COMP_WORDS[COMP_CWORD]}"
  COMPREPLY=( $(COMP_CWORD=$((COMP_CWORD+1)) devcontainer --get-yargs-completions "${COMP_WORDS[@]:1}" "${cur_word}") )
}
complete -F _devcontainer_completion devcontainer
EOF

%check
# probe the small-icu Segmenter crash (see the full-i18n Requires above) so
# a future nodejs change re-breaks this build instead of the user's --help
HOME=%{_builddir} %{_bindir}/node-%{node_major} -e \
    'new Intl.Segmenter("en", {granularity: "grapheme"}).segment("hello world")'
# Scratch HOME per repo convention; call the interpreter directly since the
# wrapper hardcodes installed paths
HOME=%{_builddir} %{_bindir}/node-%{node_major} devcontainer.js --version
HOME=%{_builddir} %{_bindir}/node-%{node_major} devcontainer.js --help >/dev/null
# completion engine must answer both subcommands and per-command flags
# (tr: $(...) keeps the newlines, the comparison is space-separated)
test "$(HOME=%{_builddir} %{_bindir}/node-%{node_major} devcontainer.js --get-yargs-completions devcontainer '' | tr '\n' ' ')" = "up set-up build run-user-commands read-configuration outdated upgrade features templates exec "
HOME=%{_builddir} %{_bindir}/node-%{node_major} devcontainer.js --get-yargs-completions devcontainer up -- | grep -q -- --workspace-folder

%files
%license LICENSE.txt ThirdPartyNotices.txt
%doc README.md CHANGELOG.md
%{_bindir}/devcontainer
%{_datadir}/bash-completion/completions/devcontainer
%{_prefix}/lib/node_modules/%{name}/

%changelog
* Thu Dec 17 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.93.0-1
- Update to 0.93.0

* Fri Dec 04 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.92.0-1
- Update to 0.92.0

* Sat Nov 21 2026 github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> - 0.91.0-1
- Update to 0.91.0

* Wed Oct 28 2026 Caio Bruno <cbrunofb@gmail.com> - 0.90.0-1
- Initial package
