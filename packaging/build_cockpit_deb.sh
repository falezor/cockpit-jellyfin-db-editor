#!/usr/bin/env bash
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m "${1:-"$root/dist"}")
cd "$root/cockpit"
version=$(python3 -c 'import json; print(json.load(open("manifest.json"))["version"])')
[[ $version =~ ^[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}(\.[0-9]{1,6}|-rc[0-9]+)?$ ]] || {
    echo 'Invalid Cockpit version' >&2
    exit 1
}
deb_version=${version/-rc/~rc}
name=cockpit-jellyfin-db-editor
mkdir -p "$out"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
chmod 755 "$stage"
ui="$stage/usr/share/cockpit/jellyfin-db-editor"
install -d "$stage/DEBIAN" "$ui" "$stage/usr/lib/$name" "$stage/usr/share/doc/$name"
install -m 644 manifest.json index.html index.js repair.js style.css "$ui/"
sed -i "s|<small id=\"version\"></small>|<small id=\"version\">$version</small>|" "$ui/index.html"
install -m 644 diagnostics.py library.py admin.py jf_backup.py jf_repair.py updates.py "$stage/usr/lib/$name/"
install -m 644 "$root/LICENSE" "$stage/usr/share/doc/$name/copyright"
install -m 644 README.md "$stage/usr/share/doc/$name/README.md"
install -m 644 README.en.md "$stage/usr/share/doc/$name/README.en.md"
cat <<EOF | gzip -9n > "$stage/usr/share/doc/$name/changelog.gz"
$name ($deb_version) unstable; urgency=medium

  * Check stable releases daily and verify updates before installation.
  * Require administrative access and lock out concurrent server operations.

 -- falezor <falezor@users.noreply.github.com>  $(LC_ALL=C date -R)

$name (1.0.0) unstable; urgency=medium

  * First stable release for local Jellyfin servers managed by systemd.
  * Ship separate GUI AppImage and CLI installers with the same packages.
  * Keep diagnostic and verification results open across checks.
  * Document backup exchange, permissions and recovery in English and Polish.

 -- falezor <falezor@users.noreply.github.com>  $(LC_ALL=C date -R)

$name (0.9.9~rc3) unstable; urgency=medium

  * Ship one bundled installer with desktop and terminal menus.

 -- falezor <falezor@users.noreply.github.com>  Wed, 23 Dec 2026 10:42:00 +0100

$name (0.9.9~rc2) unstable; urgency=medium

  * Add universal online and bundled installers for DEB, RPM and Arch.
  * Detect native RPM and Arch Jellyfin package versions.

 -- falezor <falezor@users.noreply.github.com>  Wed, 23 Dec 2026 10:25:05 +0100

$name (0.9.9~rc1) unstable; urgency=medium

  * Recheck database identity after stopping Jellyfin and before replacement.
  * Clarify restore errors and adapt controls to narrow screens.

 -- falezor <falezor@users.noreply.github.com>  Wed, 23 Dec 2026 09:16:19 +0100

$name (0.9.5) unstable; urgency=medium

  * Recheck server and backup identity across concurrent Cockpit sessions.
  * Cache the most recent library filter and up to 80 thumbnails per copy.
  * Exchange .jfbackup files with the desktop editor and verify SHA-256.
  * Import and download standalone Jellyfin database backups.
  * Manage server-wide retention of automatic safety backups.
  * Recheck storage and dependent records before deleting and uploading.
  * Preview, undo and upload cleanup of orphan references outside UserData.
  * Keep the library sidebar below the toolbar and fit it to the viewport.
  * Add per-account preferences, session countdown and sidebar controls.
  * Load indexed history on demand and cap its database at 100 MiB.
  * Remove the SQL button from the working copy toolbar.
  * Add operation history, database comparison and read-only SQL queries.
  * Keep upload backups optional and skip permanent pre-restore backups.
  * Check for concurrent writes before restoring a database.
  * Apply reviewed edits with conflict checks, a safety backup and rollback.
  * Label new backups, toggle the list and confirm backup deletion.
  * Restore verified backups and roll back failed replacements.
  * Use Cockpit administrative access for service control and manual backups.
  * Edit, compare, delete and undo records in temporary working copies.
  * Support cleanly stopped WAL databases in read-only directories.
  * Group media by library and series, display artwork and detect issues.
  * Browse media in private, temporary SQLite snapshots.
  * Keep server diagnostics in a separate dialog.

 -- falezor <falezor@users.noreply.github.com>  Tue, 22 Dec 2026 16:55:13 +0100
EOF
cat > "$stage/DEBIAN/control" <<EOF
Package: $name
Version: $deb_version
Architecture: all
Section: admin
Priority: optional
Maintainer: falezor <falezor@users.noreply.github.com>
Depends: cockpit-bridge, cockpit-system, python3 (>= 3.10), python3-pil, python3-cryptography, systemd
Description: Jellyfin working copy editor and diagnostics for Cockpit
 Browse private temporary snapshots and inspect systemd state, database
 permissions and mount points for the current Cockpit account.
EOF
dpkg-deb --root-owner-group --build "$stage" "$out/${name}_${deb_version}_all.deb"
