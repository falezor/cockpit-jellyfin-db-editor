#!/usr/bin/env bash
# Package the existing universal release installer without rebuilding its packages.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
installer=$(realpath "${1:?Pass the bundled CLI installer}")
out=$(realpath -m "${2:-$(dirname "$installer")}")
version=$(sed -n "s/^version='\\([0-9a-z.-]*\\)'$/\\1/p" "$installer")
[[ -n $version ]] && bash -n "$installer" || exit 1
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
app="$stage/AppDir"
mkdir -p "$app" "$out"
if [[ -f ${APPIMAGE_CACHE:-$stage}/runtime ]]; then
    cp "$APPIMAGE_CACHE/runtime" "$stage/runtime"
else
    curl -fsSL --retry 2 https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 -o "$stage/runtime"
fi
echo "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46  $stage/runtime" | sha256sum -c -
install -m 755 "$installer" "$app/install-bundled.sh"
install -m 644 "$here/cockpit-jf.png" "$app/cockpit-jf.png"
ln -s cockpit-jf.png "$app/.DirIcon"
cat > "$app/cockpit-jf.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Jellyfin DB Editor for Cockpit GUI Installer
Name[pl]=Instalator GUI Jellyfin DB Editor dla Cockpita
Exec=AppRun
Icon=cockpit-jf
Terminal=false
Categories=System;Settings;
X-AppImage-Version=$version
EOF
cat > "$app/AppRun" <<'EOF'
#!/bin/bash
set -eu
# Root cannot necessarily read a FUSE mount created by another account.
dir=$(mktemp -d /tmp/cockpit-jf-run.XXXXXXXX)
trap 'rm -rf -- "$dir"' EXIT
install -m 600 "$APPDIR/install-bundled.sh" "$APPDIR/cockpit-jf.png" "$dir/"
# Only the graphical entry point should probe GTK before the terminal menu.
if (( $# == 0 )); then set -- --auto; fi
/bin/bash "$dir/install-bundled.sh" "$@"
EOF
chmod 755 "$app/AppRun"
mksquashfs "$app" "$stage/app.squashfs" -comp zstd -noappend -all-root -no-progress -quiet
file="$out/Cockpit-Jellyfin-GUI-Installer-$version-x86_64.AppImage"
cat "$stage/runtime" "$stage/app.squashfs" > "$file"
chmod 755 "$file"
sha256sum "$file"
