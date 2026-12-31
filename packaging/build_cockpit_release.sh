#!/usr/bin/env bash
# Build as an unprivileged user with dpkg-deb, rpmbuild and makepkg.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "${1:-$here/../dist/cockpit}")
name=cockpit-jellyfin-db-editor
version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$here/../cockpit/manifest.json")
[[ $version =~ ^[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}(\.[0-9]{1,6}|-rc[0-9]+)?$ ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
bash "$here/build_cockpit_deb.sh" "$work"
deb=$(basename ./*.deb)
dpkg-deb -x "$deb" payload
# Use one payload so that every manager installs exactly the same files.
tar --sort=name --owner=0 --group=0 -C payload -czf "$name-$version.tar.gz" usr
rpmver=${version/-rc/~rc}
cat >plugin.spec <<EOF
Name: $name
Version: $rpmver
Release: 1
Summary: Jellyfin database editor for Cockpit
License: MIT
BuildArch: noarch
Requires: cockpit-bridge, cockpit-system, systemd, python3 >= 3.10, python3-cryptography
Recommends: python3-pillow
AutoReqProv: no
%description
Edit Jellyfin working copies and manage local server backups in Cockpit.
%install
mkdir -p "%{buildroot}"
cp -a "$work/payload/usr" "%{buildroot}/"
%files
/usr/lib/$name
/usr/share/cockpit/jellyfin-db-editor
/usr/share/doc/$name
EOF
rpmbuild -bb --quiet --define "_topdir $work" --define "__os_install_post %{nil}" plugin.spec
rpmfile=$(basename RPMS/noarch/*.rpm)
cp "RPMS/noarch/$rpmfile" .
archver=${version/-rc/rc}
cat >PKGBUILD <<EOF
pkgname=$name
pkgver=$archver
pkgrel=1
pkgdesc='Jellyfin database editor for Cockpit'
arch=('any')
license=('MIT')
depends=('cockpit' 'systemd' 'python>=3.10' 'python-pillow' 'python-cryptography')
source=('$name-$version.tar.gz')
sha256sums=('$(sha256sum "$name-$version.tar.gz" | cut -d' ' -f1)')
package() {
    cp -a "\$srcdir/usr" "\$pkgdir/"
    install -Dm644 "\$srcdir/usr/share/doc/\$pkgname/copyright" "\$pkgdir/usr/share/licenses/\$pkgname/LICENSE"
}
EOF
PKGEXT=.pkg.tar.zst makepkg --nodeps --noconfirm
arch=$(basename ./*.pkg.tar.zst)
python3 - "$here/install.sh.in" "$version" "$deb" "$rpmfile" "$arch" <<'PY'
import base64, hashlib, sys
from pathlib import Path
template, version, *files = sys.argv[1:]
script = Path(template).read_text().replace('@VERSION@', version)
embedded = []
for family, file in zip(('deb', 'rpm', 'arch'), files):
    data = Path(file).read_bytes()
    script = script.replace('@'+family+'@', file).replace('@'+family+'Hash@', hashlib.sha256(data).hexdigest())
    embedded.append("    "+family+") printf '%s' '"+base64.b64encode(data).decode()+"' ;;")
path = Path(f'Cockpit-Jellyfin-CLI-Installer-{version}.sh')
path.write_text(script.replace('# @PAYLOAD@', '\n'.join(embedded)))
path.chmod(0o755)
PY
cli="Cockpit-Jellyfin-CLI-Installer-$version.sh"
bash "$here/build_cockpit_appimage.sh" "$cli" "$work"
files=("$deb" "$rpmfile" "$arch" "$name-$version.tar.gz" PKGBUILD "$cli" "Cockpit-Jellyfin-GUI-Installer-$version-x86_64.AppImage")
sha256sum "${files[@]}" >SHA256SUMS
mkdir -p "$out"
cp "${files[@]}" SHA256SUMS "$out/"
wc -c "${files[@]}"
