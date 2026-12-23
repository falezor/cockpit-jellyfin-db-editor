#!/usr/bin/env bash
# Test generated release files without root, a network connection or a live server.
set -euo pipefail
helper=$(realpath "$(dirname "$0")/../cockpit/updates.py")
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
