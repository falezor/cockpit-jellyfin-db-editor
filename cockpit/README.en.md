# Jellyfin DB Editor for Cockpit 1.0.3

[Polska instrukcja](README.md)

Version 1.0.3 targets a local Jellyfin server managed by
`jellyfin.service`. Containerized and remote Jellyfin instances are outside
the scope of this release. Install Cockpit and Python 3.10 or later on a systemd host.
Pillow provides thumbnails. The RPM and Arch packages are experimental.

## Database Repair

Scan a working copy, restore the Jellyfin placeholder and review orphaned viewing history. Deleting history forces a backup on upload. Use **Undo** to discard a pending repair.

## Plugin updates

Local builds append a revision, for example `1.0.2.23`. Install them manually.
Reinstalling with `--force` requires all four numbers to match. The updater
skips `1.0.2` and accepts `1.0.3`. Only three-part stable releases from the
public repository are eligible for automatic updates.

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

## Install or upgrade

Finish any pending work before updating. Reloading the page discards
unsent edits. Wait for any server operation to finish. Download the bundled
installer from the [official release](https://github.com/falezor/cockpit-jellyfin-db-editor/releases/tag/v1.0.3) and run

```sh
bash Cockpit-Jellyfin-CLI-Installer-1.0.3.sh
```

This installer selects APT, DNF, Zypper or Pacman on recognized hosts.
All packages are embedded and checked against a SHA-256 hash in the script.
Package dependencies may require network access. On x86-64 Linux, mark
`Cockpit-Jellyfin-GUI-Installer-1.0.3-x86_64.AppImage` executable
and double-click it as a regular user.
Use `--appimage-extract-and-run` if FUSE is unavailable. The AppImage wraps
the same bundled installer. The CLI script defaults to the terminal even on
desktops and WSLg. The AppImage tries GTK 3 with Python GObject first and
falls back to the terminal menu (whiptail or a numbered list) when unavailable.
Force a mode with `--gui` or `--menu`.
Check results stay in the window. Press Enter to return from a terminal check.
Confirm sudo and package manager prompts in the terminal.
Use the script for the target version. Direct actions include `--check` for
host checks and `--verify` for package verification. Use sudo for direct
`--install`, `--update` and `--uninstall`. Update requires an existing installation.

To replace a build with the same version, choose **Reinstall the same version**
in the GUI or terminal menu, or run `sudo bash ./Cockpit-Jellyfin-CLI-Installer-1.0.3.sh --force`
using your installer filename. The CLI also accepts `--update --force`. Reinstallation
requires an exact version match and keeps SHA-256 and downgrade checks enabled.

The CLI and GUI installers contain the same DEB, RPM and Arch packages.
Before installing, download `SHA256SUMS` to the same directory and run
`sha256sum --check --ignore-missing SHA256SUMS`. Confirm that your chosen
installer is listed as OK. The RPM is unsigned and openSUSE may prompt for
confirmation. Check the source of the installer before proceeding.

The RC3 installation, upgrade and removal tests used real package managers
and Cockpit Bridge on Debian 13, Fedora 44, openSUSE Tumbleweed and Arch Linux
in containers with a simulated Jellyfin service. The full editor was tested
on an Ubuntu server. Other distributions and ARM hardware need validation.

For manual installation on Debian or Ubuntu from a local build, run

```sh
sudo apt install ./cockpit-jellyfin-db-editor_1.0.3_all.deb
```

Reload Cockpit, open Jellyfin DB Editor and check Server diagnostics.
Verify the service account, database path, read permissions and mounts.
The plugin reads the data directory from `/etc/default/jellyfin` when
available. Access to the database and its SQLite sidecars may be required.

## Work on a private copy

1. Enable Cockpit administrative access to create a manual server backup.
   Download a copy to a separate device before testing changes.
2. Create a working copy as an account with read access. Browse, edit,
   compare or undo changes. The default idle timeout is 30 minutes.
   A custom database path disables upload.
3. Check library folders and mounts before selecting problems. A missing
   file and an unavailable drive are different conditions. Review duplicates
   manually. Deleting a series can include its seasons and episodes.
   Media files remain on disk. A previously unseen, disconnected drive
   outside fstab may be missed if its mount directory contains other files.
   Reopen the working copy after remounting.
4. Start orphan cleanup on a clean copy. Review affected tables and counts.
   The scan skips UserData and BaseItems. Compare or undo before uploading.
5. Upload requires administrative access and checks for conflicts. The
   backup checkbox is enabled by default. If another session replaces the
   database, review local changes before closing the stale copy.

### Database Repair

Open a working copy and select **Database Repair**. The **?** button explains the tool.
The scan reports foreign key violations, the system `PLACEHOLDER` and orphaned `UserData` rows.
Restoring a missing placeholder and deleting orphaned history are selected by default when available.
**Deletion clears playback progress and watched status for those rows.** Upload requires a backup for deletion.

Alternatively, experimental recovery links unambiguous episode histories using IMDb, TVDB, season and episode.
It skips duplicates and conflicts. Neither action recreates media items. Review the counts and confirm on the working copy.
Send the repair separately via **Upload**. Investigate remaining violations separately.

## Backups and recovery

Only import trusted standalone SQLite backups or desktop editor
`.jfbackup` exports. Portable backups include accounts and watch history.
They are unencrypted. SHA-256 detects damage but cannot identify the sender.
Import preserves media paths. Compare before restoring. Restore requires a
matching database schema and replaces the entire database without creating
a permanent pre-restore backup.

The default retention limit is ten automatic backups. Zero keeps all.
Manual, imported and legacy copies are exempt. Backup deletion is permanent.
Another administrator changing the list can invalidate a pending confirmation.

Upload and restore interrupt active streams. The plugin attempts to restore
the previous service state and roll back failed replacements even with the
upload backup disabled. After a disconnect, check status and operation history
before retrying. The systemd job can continue after the browser disconnects.
If recovery fails, suspend further writes, preserve the reported
`.jf-restore-*` directory and database files, check `systemctl status jellyfin`
and `journalctl -u jellyfin`, and recover from a verified backup.
Automatic rollback cannot guarantee recovery after power loss.

The plugin creates a private staging directory on the database mount.
If only service-owned directories are available, it creates a root-only
directory beside the database and prepares a temporary SQLite copy in the
protected backup directory. Both locations then need free space, even with
the upload backup disabled. Jellyfin's directory permissions stay unchanged.

## Storage and removal

Server backups and the 100 MiB history database reside under
`/var/backups/cockpit-jellyfin-db-editor/`. History loads on demand in
pages of 50 and evicts old entries in batches. The displayed account name
is reported by the client. Each account stores settings and remembered mounts
under `~/.config/cockpit-jellyfin-db-editor/`.

Select Uninstall in either installer or use
`sudo bash Cockpit-Jellyfin-CLI-Installer-1.0.3.sh --uninstall`.
Jellyfin data, backups, history and per-account settings remain on disk.

## Update verification

In-panel updates require python3-cryptography, an Ed25519 signature for the CLI
installer (`.sh.sig`) and a matching SHA-256 digest. Without a pinned public key
installation is blocked. Manually running the script does not check its own
signature. Backup imports are capped at 32 GiB.

### Security in 1.0.3

Installation shares a lock with administrative operations from the first install.
SQLite validation of imported backups runs without root privileges. Allow space
for another copy in `/var/tmp` plus 64 MiB and a five-minute validation timeout.
Administrators can use `sudo journalctl -t cockpit-jellyfin-db-editor` or the local authpriv log.

If SQLite needs WAL access, enable Administrative access and retry. The service account creates the snapshot without stopping Jellyfin. Editing stays under your login account. Custom paths never use this helper.
