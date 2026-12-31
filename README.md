# Jellyfin DB Editor for Cockpit

Manage a local Jellyfin library from Cockpit. Edit a private working copy,
review changes and apply them with Cockpit administrative access.

[Download 1.0.3](https://github.com/falezor/cockpit-jellyfin-db-editor/releases/tag/v1.0.3) · [English guide](cockpit/README.en.md) · [Polska instrukcja](cockpit/README.md) · [Changelog](CHANGELOG.md)

## Changes in 1.0.3

- Cockpit administrators can create a private working copy from the active Jellyfin WAL database when normal read access is insufficient. Editing still runs under the login account.
- Plugin updates verify the CLI installer's Ed25519 signature and SHA-256. Four-part local builds accept newer three-part stable releases.
- Imported backups are validated without root privileges. Leave space for an extra copy plus 64 MiB.
- The installer shares a lock with administrative operations. Use `--force` to reinstall the same version.

## Database Repair

Scan a working copy, restore the Jellyfin placeholder and review orphaned viewing history. Deleting history forces a backup on upload. Use **Undo** to discard a pending repair.

## Plugin updates

To reinstall the same version, use the CLI flag `--force` or select **Reinstall the same version** in the installer.

Upgrade from 1.0.0 using either installer once. From 1.0.1, **Updates** checks
public stable releases on GitHub every 24 hours while the page is open or
when you return. Each server account can opt out or check manually.
Only the server contacts GitHub. No database or library data is sent.

Close your working copy and enable Cockpit administrative access to install.
Confirm the version and wait for **Reload plugin**. The server verifies the
release SHA-256 and the embedded DEB, RPM or Arch package, then uses the
native package manager under the same lock as backup and restore. Jellyfin
keeps running. Other admins should finish their work before reloading.
If dependencies are missing, use the normal installer and check its output.

## Choose one installer

| Environment | File |
| --- | --- |
| Linux desktop, x86-64 | `Cockpit-Jellyfin-GUI-Installer-1.0.3-x86_64.AppImage` |
| Server, SSH or terminal | `Cockpit-Jellyfin-CLI-Installer-1.0.3.sh` |

Both installers include DEB, RPM and Arch packages. Download the file and
`SHA256SUMS` from the same release. Verify that your installer is listed as OK.

```sh
sha256sum --check --ignore-missing SHA256SUMS
```

For SSH, start the interactive menu as a regular user.

```sh
bash Cockpit-Jellyfin-CLI-Installer-1.0.3.sh
```

The CLI always starts in a terminal by default, including on WSLg.
For the desktop, mark the AppImage executable and launch it. It opens a
GTK 3 window with PyGObject or falls back to the terminal. Keep a terminal available for
installer confirmations. Reload Cockpit after finishing any pending edits.

## What you can do

- Search by title or path, inspect media and check library mounts.
- Edit, delete, undo and compare changes before upload.
- Check orphan references, review the affected tables and clean up a copy.
- Manage backups, restore a compatible database and exchange `.jfbackup`
  files with compatible builds of [Jellyfin DB Editor](https://github.com/falezor/Jellyfin-Database-editor).
- Inspect service status and operation history. Each account has its own settings.

## Screenshots

<img width="1865" height="727" alt="image" src="https://github.com/user-attachments/assets/5be3636f-b1d7-4134-a685-5e88d54bd3b6" />


<img width="1032" height="841" alt="image" src="https://github.com/user-attachments/assets/1a1e392d-bb01-474c-9568-59ff7d18e563" />

<img width="747" height="786" alt="image" src="https://github.com/user-attachments/assets/4d238f10-fa2c-4e64-a8ed-60c1639e3a2a" />

<img width="490" height="224" alt="image" src="https://github.com/user-attachments/assets/203c2a6c-be8f-4bf7-9d06-94f50996f281" />

<img width="686" height="211" alt="image" src="https://github.com/user-attachments/assets/478e9f51-d098-48be-8cf8-673e4cbeaf71" />

<img width="1030" height="622" alt="image" src="https://github.com/user-attachments/assets/943e87f3-50ad-4777-8272-acbabdb6d4f0" />

<img width="677" height="491" alt="image" src="https://github.com/user-attachments/assets/e7074e6c-f3fd-4758-92c1-d09f4478b333" />

<img width="679" height="781" alt="image" src="https://github.com/user-attachments/assets/24cf24c3-a889-45cc-ab29-12c385cedf29" />

<img width="429" height="497" alt="image" src="https://github.com/user-attachments/assets/f6066928-0d47-4360-855c-82e7dada9958" />

<img width="1118" height="629" alt="image" src="https://github.com/user-attachments/assets/f60df466-29b9-4f9f-a42a-aca2b65fb3d8" />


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
