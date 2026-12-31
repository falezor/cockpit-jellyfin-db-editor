"""One-shot diagnostics and private preferences for the current Cockpit account."""
import json
import os
from pathlib import Path
import pwd
import re
import shlex
import stat
import subprocess
import sys
import tempfile


OPTIONS = {
    "language": ("auto", "pl", "en"), "theme": ("auto", "dark", "light"),
    "limit": (50, 25, 100, 200), "minutes": (30, 10, 15, 60, 120),
    "warn": (5, 1, 2, 0), "refresh": (5, 10, 15, 30, 60, 0),
    "thumbnails": (True, False), "backup": (True, False), "collapsed": (False, True),
}


def diagnostic(exc):
    """Keep details in the local journal, never send a traceback to a browser."""
    import syslog
    import traceback
    try:
        # Stack locations only; do not capture request bodies or local values.
        frames = traceback.extract_tb(exc.__traceback__)[-5:]
        context = " > ".join(f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in frames)
        syslog.openlog("cockpit-jellyfin-db-editor", syslog.LOG_PID, syslog.LOG_AUTHPRIV)
        syslog.syslog(syslog.LOG_ERR, f"{type(exc).__name__} errno={getattr(exc, 'errno', None)} "
                      f"sqlite={getattr(exc, 'sqlite_errorname', None)} {context}")
    except Exception:
        pass
    text = str(exc)
    for prefix in ("Recovery incomplete", "Incompatible database schema", "Database changed ",
                   "Database replaced", "Storage changed", "Storage unavailable",
                   "Repair preview changed", "Cleanup no longer matches", "Backup list changed",
                   "Another operation is running", "Invalid SQLite", "Invalid .jfbackup",
                   "Invalid database path", "Cannot read database file"):
        if text.startswith(prefix):
            return prefix
    if (isinstance(exc, OSError) and exc.errno == 28) or 'free space' in text.lower():
        return "Insufficient free space"
    if text.startswith(("Record changed:", "Dependent record changed:")):
        return "Record changed: conflict"
    return "Operation failed"


def settings_path():
    return Path(pwd.getpwuid(os.geteuid()).pw_dir) / ".config/cockpit-jellyfin-db-editor/settings.json"


def preferences(values=None):
    saving = values is not None
    path = settings_path()
    if not saving:
        try:
            values = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            values = {}
    if not isinstance(values, dict):
        if saving:
            raise ValueError("Invalid preferences")
        values = {}
    result = {}
    for key, allowed in OPTIONS.items():
        value = values.get(key, allowed[0])
        result[key] = value if type(value) is type(allowed[0]) and value in allowed else allowed[0]
    width = values.get("width", 280)
    result["width"] = max(200, min(520, width)) if type(width) is int else 280
    custom = values.get("custom", "")
    if custom and (not isinstance(custom, str) or not custom.startswith("/") or "\0" in custom
                   or len(custom) > 2048 or not custom.lower().endswith((".db", ".sqlite", ".sqlite3"))):
        if saving:
            raise ValueError("Invalid database path")
        custom = ""
    result["custom"] = custom or ""
    if saving:
        if custom and (not Path(custom).is_file() or not os.access(custom, os.R_OK)):
            raise ValueError("Cannot read database file")
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
            json.dump(result, out)
        try:
            os.replace(out.name, path)
        finally:
            Path(out.name).unlink(missing_ok=True)
    return result


def query(*args):
    try:
        return subprocess.check_output(
            args, text=True, timeout=4, stderr=subprocess.DEVNULL,
            env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
        ).strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ""


def service_status():
    output = query("/usr/bin/systemctl", "show", "jellyfin.service",
                   "--property=LoadState,ActiveState,SubState,User", "--no-pager")
    values = dict(line.split("=", 1) for line in output.splitlines() if "=" in line)
    state = values.get("ActiveState", "unknown")
    if values.get("LoadState") in ("not-found", "masked", "error"):
        state = values["LoadState"]
    return {"state": state, "detail": values.get("SubState"), "user": values.get("User")}


def database_path(defaults=None):
    # Read a literal path only. Never source shell fragments from the configuration.
    fallback = Path("/var/lib/jellyfin/data/jellyfin.db")
    if defaults is None:
        defaults = Path("/etc/default/jellyfin")
        if not defaults.is_file():
            defaults = Path("/etc/sysconfig/jellyfin")
    try:
        lines = defaults.read_text().splitlines()
    except (OSError, UnicodeError):
        return fallback, "default"
    for line in reversed(lines):
        match = re.match(r"^\s*(?:export\s+)?JELLYFIN_DATA_DIR\s*=(.*)$", line)
        if match:
            try:
                parts = shlex.split(match[1], comments=True)
            except ValueError:
                break
            if len(parts) == 1 and parts[0].startswith("/") and not re.search(r"[$`\x00]", parts[0]):
                return Path(parts[0]) / "data/jellyfin.db", str(defaults)
            break
    return fallback, "default"


def database_info(path, source):
    result = {"path": str(path), "source": source}
    try:
        info = path.stat()
    except PermissionError:
        return dict(result, state="denied")
    except FileNotFoundError:
        return dict(result, state="missing")
    except OSError:
        return dict(result, state="unknown")
    if not stat.S_ISREG(info.st_mode):
        return dict(result, state="invalid")
    return dict(result, state="found", size=info.st_size,
                read=os.access(path, os.R_OK), write=os.access(path, os.W_OK),
                directory=os.access(path.parent, os.W_OK | os.X_OK))


def mounts():
    # Only list mount points and filesystem types. Avoid probing sleeping/network disks.
    raw = query("/usr/bin/findmnt", "--json", "--list", "--output", "TARGET,FSTYPE")
    try:
        rows = json.loads(raw)["filesystems"]
    except (ValueError, KeyError, TypeError):
        return None
    virtual = {"proc", "sysfs", "tmpfs", "devtmpfs", "devpts", "cgroup", "cgroup2",
               "squashfs", "autofs", "debugfs", "tracefs", "securityfs", "fusectl",
               "bpf", "pstore", "configfs", "hugetlbfs", "mqueue", "binfmt_misc",
               "nsfs", "efivarfs", "ramfs", "rpc_pipefs"}
    return [row for row in rows if row["target"] == "/" or row["fstype"] not in virtual]


def server_version():
    package = query("/usr/bin/dpkg-query", "-W", "-f=${db:Status-Status} ${Version}", "jellyfin-server")
    if package.startswith("installed "):
        return package.split(" ", 1)[1]
    package = query("/usr/bin/rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}", "jellyfin-server")
    if package:
        return package
    package = query("/usr/bin/pacman", "-Q", "jellyfin-server")
    return package.split(" ", 1)[1] if package.startswith("jellyfin-server ") else None


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--settings":
        try:
            values = json.loads(sys.argv[2])
            if not isinstance(values, dict):
                raise ValueError("Invalid preferences")
            print(json.dumps(preferences(values)))
        except (ValueError, OSError) as exc:
            sys.exit(diagnostic(exc))
        return
    uid = os.geteuid()
    try:
        account = pwd.getpwuid(uid).pw_name
    except KeyError:
        account = str(uid)
    print(json.dumps({
        "account": account, "uid": uid, "settings": preferences(),
        "version": server_version(),
        "service": service_status(),
        "database": database_info(*database_path()),
        "mounts": mounts(),
    }))


if __name__ == "__main__":
    main()
