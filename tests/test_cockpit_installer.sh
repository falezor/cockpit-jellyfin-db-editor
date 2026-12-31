#!/usr/bin/env bash
# Test generated release files without root, a network connection or a live server.
set -euo pipefail
helper=$(realpath "$(dirname "$0")/../cockpit/updates.py")
(
    # Test the shared CLI / GUI template without building or installing packages.
    source <(sed '$d' "$(dirname "$0")/../packaging/install.sh.in")
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    version=1.0.2
    run_action() { echo "selected $action"; }
    for args in "--force" "--update --force" "--force --install"; do
        read -ra flags <<< "$args"
        [[ $(main "${flags[@]}") == *"selected --force" ]]
    done
    if (main --uninstall --force) >/dev/null 2>&1; then exit 1; fi
    export DISPLAY=:12345
    desktop_menu() { echo 6; }
    open_terminal() { echo "selected $1"; }
    [[ $(main --gui </dev/null) == *"selected --force" ]]
    manifest=$tmp/manifest.json
    if (check_version "$manifest" "$version" --force) 2>/dev/null; then exit 1; fi
    echo '{"version":"1.0.2"}' > "$manifest"
    check_version "$manifest" "$version" --force
    if check_version "$manifest" "$version" --update 2>/dev/null; then exit 1; fi
    check_version "$manifest" 1.0.3 --update
    for target in 1.0.1 1.0.3; do
        if check_version "$manifest" "$target" --force 2>/dev/null; then exit 1; fi
    done
    check_version "$manifest" 1.0.2.1 --update
    echo '{"version":"1.0.2.23"}' > "$manifest"
    check_version "$manifest" 1.0.2.23 --force
    check_version "$manifest" 1.0.2.24 --update
    check_version "$manifest" 1.0.3 --update
    for target in 1.0.2 1.0.2.9 1.0.2.23.1 1.0.2.23-rc1; do
        if check_version "$manifest" "$target" --update 2>/dev/null; then exit 1; fi
    done
    if check_version "$manifest" 1.0.2.24 --force 2>/dev/null; then exit 1; fi
    package=/tmp/mock-package
    apt-get() { echo "apt-get $*"; }
    dnf() { echo "dnf $*"; }
    zypper() { echo "zypper $*"; }
    pacman() { echo "pacman $*"; }
    [[ $(manager=apt-get change_package reinstall) == "apt-get install --reinstall $package" ]]
    [[ $(manager=dnf change_package reinstall) == "dnf reinstall $package" ]]
    [[ $(manager=zypper change_package reinstall) == "zypper install --force $package" ]]
    [[ $(manager=pacman change_package reinstall) == "pacman -U $package" ]]
    # Exercise the actual DEB guard only, without invoking the package builder.
    guard=$(sed -n '/^\[\[ \$version =~/,/^}/p' "$(dirname "$0")/../packaging/build_cockpit_deb.sh")
    [[ -n $guard ]]
    for candidate in 1.0.2 1.0.2.3 1.0.2-rc1; do
        version=$candidate bash -c "$guard"
    done
    for candidate in 1.0.2.3.4 1/0/2 1.0.2b ''; do
        if version=$candidate bash -c "$guard" 2>/dev/null; then exit 1; fi
    done
    echo 'Reinstall and version guard tests passed.'
)
if [[ ${1:-} == --template-only ]]; then exit 0; fi
cd "$(realpath "$1")"
sha256sum --check SHA256SUMS
for script in Cockpit-Jellyfin-CLI-Installer-*.sh; do
    python3 -I -B - "$helper" "$script" <<'PY'
import runpy, sys
from pathlib import Path
unpack = runpy.run_path(sys.argv[1])["unpack"]
for family, pattern in (("deb","*.deb"),("rpm","*.rpm"),("arch","*.pkg.tar.zst")):
    native, = Path.cwd().glob(pattern)
    assert unpack(Path(sys.argv[2]).read_bytes(), family) == native.read_bytes()
PY
    bash -n "$script"
    bash "$script" --help
    # A display must not change the default CLI action. No real GUI is needed.
    (
        source <(sed '$d' "$script")
        export DISPLAY=:12345
        desktop_menu() { return 0; }
        [[ $(printf '\n' | main) == *"1) "* ]]
        [[ $(printf '\n' | main --auto) != *"1) "* ]]
        desktop_menu() { return 1; }
        open_terminal() { echo "fallback $1"; }
        [[ $(main --auto </dev/null) == *"fallback --menu"* ]]
    )
    if bash "$script" --invalid >/dev/null 2>&1; then exit 1; fi
    (
        # Load the generated functions without invoking main.
        source <(sed '$d' "$script")
        tmp=$(mktemp -d)
        trap 'rm -rf -- "$tmp"' EXIT
        for pair in debian:apt-get ubuntu:apt-get raspbian:apt-get fedora:dnf rocky:dnf \
                almalinux:dnf opensuse-leap:zypper opensuse-tumbleweed:zypper arch:pacman manjaro:pacman; do
            select_manager "${pair%:*}"
            [[ $manager == "${pair#*:}" ]]
            package=$tmp/$file
            fetch
            cmp "$file" "$package"
            if (expected=invalid; fetch) >/dev/null 2>&1; then exit 1; fi
            for action in install remove; do
                # Shadow the selected manager with a recorder.
                record() { printf '%s\n' "$*" > "$tmp/call"; }
                apt-get() { record "$@"; }
                dnf() { record "$@"; }
                zypper() { record "$@"; }
                pacman() { record "$@"; }
                change_package "$action"
                if [[ $action == install ]]; then
                    grep -Fq "$package" "$tmp/call"
                else
                    grep -Fq "$name" "$tmp/call"
                fi
            done
        done
        if (select_manager unsupported) >/dev/null 2>&1; then exit 1; fi
    )
done
echo 'Installer selection, package verification and manager dispatch passed.'
