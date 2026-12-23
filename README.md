# Jellyfin DB Editor for Cockpit

Manage a local Jellyfin library from Cockpit. Edit a private working copy,
review changes and apply them with Cockpit administrative access.

[Download 1.0.0](https://github.com/falezor/cockpit-jellyfin-db-editor/releases/tag/v1.0.0) · [English guide](cockpit/README.en.md) · [Polska instrukcja](cockpit/README.md) · [Changelog](CHANGELOG.md)

## Choose one installer

| Environment | File |
| --- | --- |
| Linux desktop, x86-64 | `Cockpit-Jellyfin-GUI-Installer-1.0.0-x86_64.AppImage` |
| Server, SSH or terminal | `Cockpit-Jellyfin-CLI-Installer-1.0.0.sh` |

Both installers include DEB, RPM and Arch packages. Download the file and
`SHA256SUMS` from the same release. Verify that your installer is listed as OK.

```sh
sha256sum --check --ignore-missing SHA256SUMS
```

For SSH, start the interactive menu as a regular user.

```sh
bash Cockpit-Jellyfin-CLI-Installer-1.0.0.sh --menu
```

For the desktop, mark the AppImage executable and launch it. GTK 3 and
PyGObject provide the graphical chooser. Keep a terminal available for
installer confirmations. Reload Cockpit after finishing any pending edits.

## What you can do

- Search by title or path, inspect media and check library mounts.
- Edit, delete, undo and compare changes before upload.
- Check orphan references, review the affected tables and clean up a copy.
- Manage backups, restore a compatible database and exchange `.jfbackup`
  files with compatible builds of [Jellyfin DB Editor](https://github.com/falezor/Jellyfin-Database-editor).
- Inspect service status and operation history. Each account has its own settings.

## Screenshots

Screenshots coming soon.

<!-- Remove the line above when adding the first screenshot.
     Paste each image below its matching comment in GitHub's README editor.
     Hide account names, server addresses and private paths before uploading. -->

<!-- 01 · Media library and sidebar -->

<!-- 02 · Metadata editor -->

<!-- 03 · Library scan and missing media -->

<!-- 04 · Compare changes before upload -->

<!-- 05 · Backups and .jfbackup exchange -->

<!-- 06 · Operation history -->

<!-- 07 · Server diagnostics -->

<!-- 08 · GUI and terminal installers -->

## Before changing a server

This independent plugin targets a local `jellyfin.service` managed by systemd.
Use Cockpit, Python 3.10+ and an account with database read access.
The full workflow has been tested on Ubuntu. RPM and Arch support is
experimental. The RPM is unsigned. Containerized Jellyfin is outside the
scope of this release.

**Create and download a manual backup before making changes.** Upload and
restore can interrupt streams. Restore replaces the entire database and
does not create a permanent pre-restore backup. Exported backups contain
private, unencrypted account and viewing data. Only import trusted backups.

## Build and test

Run on Linux as an unprivileged user. Building requires Bash, Python 3,
dpkg-deb, rpmbuild, makepkg, fakeroot, bsdtar, zstd, tar, gzip, curl,
coreutils and squashfs-tools. The AppImage builder checks the runtime
against a pinned SHA-256 digest. For offline builds, place the matching
x86-64 runtime in `$APPIMAGE_CACHE/runtime`.

```sh
python3 -B -m unittest discover -s tests -p 'test_cockpit_*.py'
bash packaging/build_cockpit_release.sh dist/cockpit
bash tests/test_cockpit_installer.sh dist/cockpit
```

Release builds include two installers and their checksums. The plugin
follows the desktop editor's release cycle and keeps its own version numbers.

[MIT license](LICENSE)
