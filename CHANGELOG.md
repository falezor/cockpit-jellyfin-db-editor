# Changelog

## 1.0.3 · 2026-12-31

- Cockpit administrators can create a private working copy from the active Jellyfin WAL database when normal read access is insufficient. Editing still runs under the login account.
- Plugin updates verify the CLI installer's Ed25519 signature and SHA-256. Four-part local builds accept newer three-part stable releases.
- Imported backups are validated without root privileges. Leave space for an extra copy plus 64 MiB.
- The installer shares a lock with administrative operations. Use `--force` to reinstall the same version.

## 1.0.2 · 2026-12-28

- **Database Repair** checks foreign keys, restores the missing Jellyfin placeholder and previews orphaned viewing history on a private copy. Review or undo the repair before upload. Deleting orphaned history requires a backup.
- Experimental episode history recovery skips ambiguous matches and existing user history.
- Upload and restore use private staging on the database filesystem, including separate mounts.
- To reinstall the same version, use `--force` in the CLI or choose **Reinstall the same version** in the GUI. Version and checksum checks remain enabled.

## 1.0.1 · 2026-12-23

- Check public stable releases daily per Cockpit account, with manual checks and an opt-out.
- Review release notes and confirm installation with Cockpit administrative access.
- Verify the release and embedded native package before updating under the server operation lock. Reload the plugin when ready.

## 1.0.0 · 2026-12-23

First stable release of Jellyfin DB Editor for Cockpit.

- Browse private SQLite working copies, edit records and review or undo changes.
- Detect missing media, unavailable mounts, duplicate entries and orphan references.
- Use Cockpit administrative access for service control, uploads and restores.
- Recheck the database and storage before replacement. Reject stale uploads
  and outdated backup confirmations across administrator sessions.
- Manage server backups, automatic retention and portable `.jfbackup` exchange.
- Load operation history on demand in pages. The history database is capped at 100 MiB.
- Install with one bundled CLI script or the x86-64 GUI AppImage.
  Both include DEB, RPM and Arch packages. Check results stay on screen.
- Provide English and Polish controls and documentation.

### Upgrade notes

Finish edits and wait for server operations before updating. Use the new
installer's Update action and reload Cockpit. Check the detected database
path and mounts before making changes. Download a manual backup first.

### Known limitations

Jellyfin must run locally under systemd. The RPM is unsigned.
Installation was tested on Debian 13, Fedora 44, openSUSE Tumbleweed and
Arch Linux using containers with simulated Jellyfin service status during RC3.
The full server workflow was tested on Ubuntu. ARM hardware remains unverified.

## Pre-release milestones

- 0.9.9 RC1–RC3 introduced final conflict checks, universal packaging and GUI and terminal menus.
- 0.9.x added backup management, portable exchange and multi-session checks.
- 0.6–0.8 added history, storage checks and optional upload backups.
- 0.1–0.5 introduced diagnostics, working copies, edits, service control, backup, restore and upload.
