"""Short-lived Cockpit actions. Only fixed service operations and backup paths."""
from contextlib import closing, ExitStack, suppress
from collections import Counter
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import runpy
import shutil
import signal
import socket
import struct
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parent
DIAG = runpy.run_path(str(HERE / "diagnostics.py"))
BACKUPS = Path("/var/backups/cockpit-jellyfin-db-editor")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}


def export_snapshot(source, state, output):
    """Runs with the Jellyfin service UID. Never accepts a working copy or SQL."""
    lib = runpy.run_path(str(HERE / "library.py"))
    with tempfile.TemporaryDirectory(prefix="jf-export-") as directory:
        target = Path(directory) / "backup.db"
        clean = state() == "inactive" and not any(
            os.path.lexists(str(source) + ext) for ext in ("-wal", "-shm", "-journal"))
        if clean:
            before = lib["stopped_signature"](source, state)
            shutil.copyfile(source, target)
            if before != lib["stopped_signature"](source, state):
                raise RuntimeError("Source changed during backup")
        with closing(sqlite3.connect(target)) as work:
            if not clean:
                lib["snapshot"](source, work)
            work.execute("PRAGMA trusted_schema=OFF")
            work.execute("PRAGMA query_only=OFF")
            if work.execute("PRAGMA journal_mode=DELETE").fetchone()[0] != "delete":
                raise RuntimeError("Cannot finalize backup")
            work.execute("SELECT Id, Type, Name, Path FROM BaseItems LIMIT 0")
            if work.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise RuntimeError("SQLite integrity check failed")
        with target.open("rb") as stream:
            shutil.copyfileobj(stream, output, 1024 * 1024)


def check_space(source, directory, staging=0):
    required = source.stat().st_size
    wal = Path(str(source) + "-wal")
    if wal.exists():
        required += wal.stat().st_size
    scratch = Path(tempfile.gettempdir())
    volumes = {}
    for folder, amount in ((scratch, required), (directory, required), (source.parent, staging)):
        if amount:
            device = folder.stat().st_dev
            volumes[device] = volumes.get(device, 0) + amount
            if shutil.disk_usage(folder).free < volumes[device] + 64 * 1024**2:
                raise OSError("Insufficient free space for backup")


def export_to(out, account):
    subprocess.run(["/usr/bin/python3", "-I", "-B", str(HERE / "admin.py"), "export"],
                   user=account.pw_uid, group=account.pw_gid, extra_groups=[], cwd="/",
                   env=ENV, stdout=out, stdin=subprocess.DEVNULL, check=True, timeout=240)
    os.fsync(out.fileno())
    if os.fstat(out.fileno()).st_size < 512:
        raise RuntimeError("Incomplete database snapshot")


def save_backup(directory, account, actor="", safety=False):
    source, _ = DIAG["database_path"]()
    check_space(source, directory)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    kind = "upload" if safety == "upload" else "safety" if safety else "manual"
    final = directory / f"jellyfin-{stamp}-{kind}.db"
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".partial-") as out:
        export_to(out, account)
        if actor:
            try:
                os.setxattr(out.fileno(), "user.cockpit_account", actor.encode())
            except OSError:
                pass
        os.fsync(out.fileno())
        size = os.fstat(out.fileno()).st_size
        if size < 512:
            raise RuntimeError("Incomplete backup")
        os.link(out.name, final)
    sync_directory(directory)
    return {"path": str(final), "size": size}


NAME = re.compile(r"jellyfin-\d{8}T\d{12}Z(?:-(manual|safety|upload|imported))?\.db")
SUFFIXES = ("-wal", "-shm", "-journal")


def checked_backup(directory, name):
    if not NAME.fullmatch(name):
        raise ValueError("Invalid backup name")
    path = directory / name
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise PermissionError("Unsafe backup file")
    return path


def backup_list(directory):
    rows = []
    for path in sorted(directory.glob("jellyfin-*.db"), reverse=True):
        try:
            info = checked_backup(directory, path.name).stat()
            actor = None
            try:
                actor = os.getxattr(path, "user.cockpit_account").decode()
            except (OSError, UnicodeError):
                pass
            kind = NAME.fullmatch(path.name).group(1) or "legacy"
            rows.append(dict(name=path.name, time=info.st_mtime, size=info.st_size, actor=actor, kind=kind,
                             stamp=f"{info.st_ino}:{info.st_ctime_ns}"))
        except (ValueError, OSError):
            continue
    return rows


PORTABLE = runpy.run_path(str(HERE / "jf_backup.py"))
TRANSFER_BLOCK = PORTABLE["BLOCK"]


def interrupted_transfer(signum, frame):
    raise InterruptedError("Backup transfer interrupted or timed out")


def validate_import(path):
    # Pass a read-only fd, never grant access to the private backup directory.
    options = {}
    if os.geteuid() == 0:
        account = pwd.getpwnam("nobody")
        if account.pw_uid == 0:
            raise PermissionError("Missing validation account")
        options = dict(user=account.pw_uid, group=account.pw_gid, extra_groups=[])
    with path.open("rb") as source:
        result = subprocess.run([sys.executable, "-I", "-B", str(HERE / "jf_backup.py"), "--validate-stdin"],
                                env=ENV, cwd="/", stdin=source, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=300, **options)
    if result.returncode == 2:
        raise ValueError("Insufficient free space for validation")
    if result.returncode:
        raise ValueError("Invalid SQLite backup")


def import_backup(directory, actor, size, source, output, portable=False):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    final = directory / f"jellyfin-{stamp}-imported.db"
    class Reader:
        def read(self, length):
            output.write(b">")
            output.flush()
            return read_transfer(source, length)

    with tempfile.NamedTemporaryFile(dir=directory, prefix=".partial-") as out:
        origin = PORTABLE["receive"](Reader(), size, out, directory, portable=portable)
        if read_transfer(source, 1):
            raise ValueError("Unexpected trailing data")
        path = Path(out.name)
        validate_import(path)
        if actor:
            try:
                os.setxattr(out.fileno(), "user.cockpit_account", actor.encode())
            except OSError:
                pass
        os.link(path, final)
    sync_directory(directory)
    return {"path": str(final), "size": size, "origin": origin}


def read_transfer(source, size):
    if source is not sys.stdin.buffer:
        return source.read(size)
    signal.alarm(90)
    try:
        return source.read(size)
    finally:
        signal.alarm(0)


def download_backup(directory, name, output, portable=False):
    path = checked_backup(directory, name)
    if portable:
        size = PORTABLE["export_file"](path, output, 2)
        output.flush()
        return {"path": str(path), "size": size, "portable": True}
    validate(path)
    with path.open("rb") as stream:
        shutil.copyfileobj(stream, output, TRANSFER_BLOCK)
        output.flush()
    return {"path": str(path), "size": path.stat().st_size}


def retention_limit(directory):
    try:
        keep = json.loads((directory / ".retention.json").read_text())
    except FileNotFoundError:
        return 10
    except (OSError, ValueError):
        return 0
    return keep if type(keep) is int and 0 <= keep <= 10 else 0


def archive_view(directory):
    rows = backup_list(directory)
    keep = retention_limit(directory)
    revision = hashlib.sha256(repr((keep, rows)).encode()).hexdigest()
    return dict(backups=rows, keep=keep, revision=revision)


def current_source():
    try:
        return LIB["identity"](DIAG["database_path"]()[0])
    except OSError:
        return None


def confirm_archive(directory, revision, source=None):
    if not revision or revision != archive_view(directory)["revision"]:
        raise ValueError("Backup list changed. Reopen backups and confirm again.")
    if source is not None and (not source or source != current_source()):
        raise ValueError("Database replaced. Reopen backups and confirm again.")


def prune_backups(directory, keep, current=None):
    # Never infer the type of legacy, manual or imported files.
    removed = failed = 0
    if keep:
        automatic = [r["name"] for r in backup_list(directory) if r["kind"] in ("upload", "safety")]
        if current in automatic:
            automatic.remove(current)
            automatic.insert(0, current)
        for name in automatic[keep:]:
            try:
                unlink_backup(directory, name)
                removed += 1
            except (OSError, ValueError):
                failed += 1
    return dict(removed=removed, failed=failed, keep=keep)


def save_retention(directory, keep, revision):
    if type(keep) is not int or not 0 <= keep <= 10:
        raise ValueError("Invalid retention limit")
    confirm_archive(directory, revision)
    with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as out:
        json.dump(keep, out)
        out.flush()
        os.fsync(out.fileno())
    try:
        os.replace(out.name, directory / ".retention.json")
        sync_directory(directory)
    finally:
        Path(out.name).unlink(missing_ok=True)
    return prune_backups(directory, keep)


def validate(path):
    if any(os.path.lexists(str(path) + s) for s in SUFFIXES):
        raise ValueError("Backup is not a standalone database")
    with closing(sqlite3.connect(path.as_uri() + "?immutable=1&mode=ro", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.execute("SELECT Id, Type, Name, Path FROM BaseItems LIMIT 0")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Invalid backup integrity")
        return db.execute("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' "
                          "ORDER BY type,name").fetchall()


def sync_directory(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def state():
    return DIAG["service_status"]()["state"]


def control(action):
    subprocess.run(["/usr/bin/systemctl", "--no-ask-password", action, "jellyfin.service"],
                   env=ENV, stdout=subprocess.DEVNULL, check=True, timeout=120)
    current = state()
    if current != ("active" if action == "start" else "inactive"):
        raise RuntimeError("Unexpected service state: " + current)
    return current


def stable_start():
    control("start")
    for _ in range(10):
        time.sleep(1)
        if state() != "active":
            raise RuntimeError("Jellyfin failed during startup")


def ensure_stopped():
    if state() != "inactive":
        raise RuntimeError("Jellyfin is not stopped")


LIB = runpy.run_path(str(HERE / "library.py"))
MAX_PLAN = 16 * 1024 * 1024


class Conflict(Exception):
    pass


def parse_plan(raw):
    if not raw or len(raw) > MAX_PLAN:
        raise ValueError("Invalid upload size")
    try:
        plan = json.loads(raw)
    except RecursionError:
        raise ValueError("Invalid upload structure") from None
    if not isinstance(plan, dict) or not isinstance(plan.get("source"), str) or not re.fullmatch(r"\d+:\d+", plan.get("source", "")):
        raise ValueError("Invalid source")
    if not isinstance(plan.get("keepBackup", True), bool):
        raise ValueError("Invalid backup preference")
    changes = plan.get("changes")
    if "repair" in plan:
        if changes != [] or set(plan) - {"source", "changes", "repair", "keepBackup"}:
            raise ValueError("Invalid repair upload")
        LIB["REPAIR"]["validate_plan"](plan["repair"])
        if plan["repair"]["mode"] == "purge":
            plan["keepBackup"] = True
        return plan
    if "cleanup" in plan:
        report = plan["cleanup"]
        if (changes != [] or not isinstance(report, dict) or type(report.get("total")) is not int
                or report["total"] <= 0 or not isinstance(report.get("tables"), dict)
                or not isinstance(report.get("digest"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", report.get("digest", ""))):
            raise ValueError("Invalid cleanup")
        return plan
    if not isinstance(changes, list) or not 1 <= len(changes) <= 50000:
        raise ValueError("Invalid change count")
    ids = set()
    for change in changes:
        if not isinstance(change, dict) or not isinstance(change.get("before"), str) or "remove" not in change:
            raise ValueError("Invalid change")
        uid = change.get("id")
        fields = change.get("fields")
        if (not isinstance(uid, str) or not uid or uid in ids or not isinstance(fields, dict)
                or not isinstance(change["remove"], bool) or bool(fields) == change["remove"]
                or not re.fullmatch(r"[a-f0-9]{64}", change["before"])
                or not set(fields).issubset(LIB["EDITABLE"])):
            raise ValueError("Invalid change")
        for key, value in fields.items():
            LIB["clean_field"](key, value)
        ids.add(uid)
    if any(c["remove"] for c in changes) and (not isinstance(plan.get("storage"), str) or
            not re.fullmatch(r"[a-f0-9]{64}", plan["storage"])):
        raise ValueError("Missing storage check")
    return plan


def check_storage(catalog, removed, expected):
    try:
        storage = catalog.guard(removed)
    except ValueError as exc:
        raise Conflict("Storage unavailable: " + str(exc)) from exc
    if storage != expected:
        raise Conflict("Storage changed")


def apply_plan(path, plan):
    # Only update the private replacement, never the source or the safety backup.
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        columns = {r[1] for r in db.execute("PRAGMA table_info(BaseItems)")}
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='trigger'").fetchone():
            raise ValueError("Unsupported database triggers")
        if "repair" in plan:
            try:
                LIB["REPAIR"]["apply_repair"](db, plan["repair"])
            except ValueError as exc:
                raise Conflict("Repair preview changed") from exc
            return None
        removed = set()
        changes = plan["changes"]
        for change in changes:
            uid = change["id"]
            if LIB["fingerprint"](db, uid) != change["before"]:
                raise Conflict("Record changed: " + uid)
            kind, location = db.execute("SELECT Type,Path FROM BaseItems WHERE Id=?", (uid,)).fetchone()
            if (kind or "").split(".")[-1] not in LIB["TYPES"] or LIB["protected"](uid, location):
                raise ValueError("Protected record")
            if change["remove"]:
                removed.add(uid)
        if removed:
            db.create_function("kind", 1, lambda t: (t or "").rsplit(".", 1)[-1], deterministic=True)
            catalog = LIB["Catalog"](db, path.parent)
            check_storage(catalog, removed, plan.get("storage"))
            parent = "ParentId" if "ParentId" in columns else "NULL"
            series = "SeriesId" if "SeriesId" in columns else "NULL"
            season = "SeasonId" if "SeasonId" in columns else "NULL"
            for uid, pid, sid, season_id in db.execute(f"SELECT Id,{parent},{series},{season} FROM BaseItems"):
                if uid not in removed and (pid in removed or sid in removed or season_id in removed):
                    raise Conflict("Dependent record changed: " + uid)
        existing_violations = Counter(db.execute("PRAGMA foreign_key_check"))
        if plan.get("cleanup"):
            try:
                LIB["clean_orphans"](db, plan["cleanup"])
            except ValueError as exc:
                raise Conflict("Cleanup no longer matches the preview") from exc
        before = db.execute("SELECT count(*) FROM BaseItems").fetchone()[0]
        for change in changes:
            if change["remove"]:
                continue
            fields = change["fields"]
            if not set(fields) <= columns.intersection(LIB["EDITABLE"]):
                raise ValueError("Unsupported field")
            values = [LIB["clean_field"](key, value) for key, value in fields.items()]
            sql = "UPDATE BaseItems SET " + ",".join(key + "=?" for key in fields) + " WHERE Id=?"
            if db.execute(sql, (*values, change["id"])).rowcount != 1:
                raise Conflict("Record unavailable")
        db.executemany("DELETE FROM BaseItems WHERE Id=?", ((uid,) for uid in removed))
        if before - db.execute("SELECT count(*) FROM BaseItems").fetchone()[0] != len(removed):
            raise Conflict("Unexpected cascade")
        if Counter(db.execute("PRAGMA foreign_key_check")) - existing_violations:
            raise ValueError("New foreign key violation")
        # Recheck the same paths after validation, just before replacing the database.
        if removed:
            return lambda: check_storage(catalog, removed, plan.get("storage"))


def source_version(source):
    signatures = []
    for suffix in ("", "-wal", "-journal"):
        try:
            info = Path(str(source) + suffix).lstat()
            signatures.append((info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns))
        except FileNotFoundError:
            signatures.append(None)
    return signatures


def record_status(directory, data, filename=".operation.json"):
    # Reporting errors must never interrupt a rollback.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as out:
            tmp = Path(out.name)
            json.dump(data, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, directory / filename)
        sync_directory(directory)
    except OSError:
        if tmp:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass


HISTORY_BYTES = 100 * 1024 * 1024
HISTORY_PAGE = 50


def open_history(directory):
    db = sqlite3.connect(directory / ".history.sqlite3", timeout=2)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        page = db.execute("PRAGMA page_size").fetchone()[0]
        db.execute(f"PRAGMA max_page_count={HISTORY_BYTES // page}")
        if not db.execute("PRAGMA user_version").fetchone()[0]:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if not db.execute("PRAGMA user_version").fetchone()[0]:
                    db.execute("CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL)")
                    legacy = directory / ".history.json"
                    if legacy.is_file():
                        old = json.loads(legacy.read_text())
                        db.executemany("INSERT INTO events(payload) VALUES (?)",
                                       ((json.dumps(item),) for item in reversed(old) if isinstance(item, dict)))
                    db.execute("PRAGMA user_version=1")
        return db
    except Exception:
        db.close()
        raise


def history_page(directory, before=0):
    with closing(open_history(directory)) as db:
        # Seek by primary key, so new operations do not shift subsequent pages.
        upper = before or 2**63 - 1
        rows = db.execute("SELECT id,payload FROM events WHERE id < ? ORDER BY id DESC LIMIT ?",
                          (upper, HISTORY_PAGE + 1)).fetchall()
        return dict(history=[json.loads(row[1]) for row in rows[:HISTORY_PAGE]],
                    cursor=rows[HISTORY_PAGE - 1][0] if len(rows) > HISTORY_PAGE else None)


def append_history(db, entry):
    payload = json.dumps(entry, ensure_ascii=False, separators=(",", ":"))
    if len(payload.encode()) > 32768:
        payload = json.dumps({k: str(v)[:512] if isinstance(v, str) else v for k, v in entry.items()})
    page_size = db.execute("PRAGMA page_size").fetchone()[0]
    pages = db.execute("PRAGMA page_count").fetchone()[0]
    available = db.execute("PRAGMA freelist_count").fetchone()[0]
    reserve = 6 + len(payload.encode()) // page_size
    # Reuse freed pages rather than vacuuming or rewriting the log.
    while pages - available + reserve >= HISTORY_BYTES // page_size:
        if not db.execute("DELETE FROM events WHERE id IN (SELECT id FROM events ORDER BY id LIMIT 256)").rowcount:
            break
        available = db.execute("PRAGMA freelist_count").fetchone()[0]
    db.execute("INSERT INTO events(payload) VALUES (?)", (payload,))


def remember(directory, entry):
    try:
        with closing(open_history(directory)) as db, db:
            append_history(db, entry)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        # Logging failure must not turn a successful upload into a failed one.
        try:
            print(f"History unavailable: {exc}", file=sys.stderr)
        except OSError:
            pass


def read_status(directory, lock):
    try:
        data = json.loads((directory / ".operation.json").read_text())
        if not isinstance(data, dict) or type(data.get("running")) is not bool:
            raise ValueError("Invalid status")
    except FileNotFoundError:
        data = {}
    except (ValueError, OSError):
        data = dict(phase="unconfirmed", running=False)
    try:
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        return data if data.get("running") else dict(running=True,phase="locked")
    fcntl.flock(lock, fcntl.LOCK_UN)
    if data.get("running"):
        data.update(running=False, phase="unconfirmed")
    return data


def tracked_restore(directory, name, account, running, actor, plan=None, expected_source=None):
    result = dict(action="upload" if plan else "restore", actor=actor, started=time.time())
    if plan and plan.get("cleanup"):
        result["cleanup"] = True
    if plan and plan.get("repair"):
        result["repair"] = plan["repair"]["mode"]

    def report(phase, active=True, **details):
        result.update(phase=phase, running=active, updated=time.time(), **details)
        record_status(directory, result)
        if not active:
            remember(directory, result)

    report("preflight")
    try:
        outcome = restore(directory, name, account, running, actor, plan, report, expected_source)
    except Exception as exc:
        report("recoveryFailed" if result["phase"] == "recovering" else "operationError",
               False, reason=DIAG["diagnostic"](exc))
        raise
    phase = ("conflict" if outcome.get("conflict") else "rollbackDone" if outcome.get("rolledBack")
             else "aborted" if outcome.get("aborted") else "completed")
    if outcome.get("uploaded") and outcome.get("safety"):
        # A failed cleanup must never cause a rollback of a successful upload.
        try:
            outcome["retention"] = prune_backups(directory, retention_limit(directory),
                                                 Path(outcome["safety"]).name)
        except OSError:
            outcome["retention"] = {"failed": 1, "removed": 0}
    report(phase, False, **outcome)
    return outcome


def trusted_stage_parent(path):
    # SQLite reopens files by name. Protect the entire path, not just the
    # leaf directory. A sticky directory protects a child owned by our UID.
    uid = os.geteuid()
    for folder in (path, *path.parents):
        info = folder.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid not in (0, uid):
            return False
        if info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX:
            return False
    return True


def mount_id(folder):
    fd = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        with open(f"/proc/self/fdinfo/{fd}", encoding="ascii") as details:
            for line in details:
                if line.startswith("mnt_id:"):
                    return int(line.split()[1])
        raise OSError("Cannot identify database mount")
    finally:
        os.close(fd)


def restore_stage(source, directory):
    # Keep hard links, rename and rollback on the database mount, including
    # bind mounts. Prefer a path safe for SQLite to reopen directly.
    mount = mount_id(source.parent)
    for parent in dict.fromkeys((directory, *source.parents)):
        if not trusted_stage_parent(parent) or mount_id(parent) != mount:
            continue
        try:
            return Path(tempfile.mkdtemp(prefix=".jf-restore-", dir=parent))
        except PermissionError:
            continue
    return None


class PrivateStage:
    """Keep the replacement and rollback files on a service-owned mount.

    The service can rename an entry in its own directory, even one owned
    by root. Pin both directories and never reopen the stage by that name.
    SQLite resolves procfs paths, so its scratch files stay in trusted storage.
    """

    def __init__(self, source, directory, required):
        if not trusted_stage_parent(directory):
            raise PermissionError("No protected staging directory for SQLite")
        if shutil.disk_usage(directory).free < required + 64 * 1024**2:
            raise OSError("Insufficient free space for temporary SQLite files")
        flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
        self.source = source
        self.preserve = False
        with ExitStack() as stack:
            self.parent = os.open(source.parent, flags)
            stack.callback(os.close, self.parent)
            if not os.path.samestat(os.fstat(self.parent), source.parent.lstat()):
                raise Conflict("Database directory changed")
            anchor = Path(f"/proc/self/fd/{self.parent}")
            self.live = anchor / source.name
            self.name = Path(tempfile.mkdtemp(prefix=".jf-restore-", dir=anchor)).name
            self.fd = os.open(self.name, flags, dir_fd=self.parent)
            stack.callback(os.close, self.fd)
            info = os.fstat(self.fd)
            # A setgid data directory can also pass its setgid bit to children.
            if info.st_uid != os.geteuid() or info.st_mode & 0o777 != 0o700 or os.listdir(self.fd):
                raise PermissionError("Unsafe private staging directory")
            self.path = Path(f"/proc/self/fd/{self.fd}")
            stack.callback(self.cleanup)
            self.verify()
            self.work = Path(stack.enter_context(tempfile.TemporaryDirectory(
                prefix=".jf-sqlite-", dir=directory)))
            self.stack = stack.pop_all()

    def verify(self):
        if (not os.path.samestat(os.fstat(self.parent), self.source.parent.lstat())
                or not os.path.samestat(os.fstat(self.fd), os.stat(
                    self.name, dir_fd=self.parent, follow_symlinks=False))):
            raise Conflict("Private staging directory changed")

    def publish_copy(self, prepared):
        self.verify()
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        with os.fdopen(os.open("replacement.db", flags, 0o600, dir_fd=self.fd), "wb") as out:
            with prepared.open("rb") as inp:
                shutil.copyfileobj(inp, out, 1024 * 1024)
            out.flush()
            os.fsync(out.fileno())
        return self.path / "replacement.db"

    def cleanup(self):
        if self.preserve:
            return
        # Never recursively delete a path controlled by the service.
        names = ["replacement.db", "original.db"]
        names.extend(prefix + ext for prefix in ("failed", self.source.name) for ext in SUFFIXES)
        for name in names:
            with suppress(FileNotFoundError):
                os.unlink(name, dir_fd=self.fd)
        with suppress(OSError, Conflict):
            self.verify()
            os.rmdir(self.name, dir_fd=self.parent)


def restore(directory, name, account, running, actor, plan=None, report=lambda *args, **kw: None,
            expected_source=None):
    chosen = checked_backup(directory, name) if plan is None else None
    schema = validate(chosen) if chosen else None
    source = DIAG["database_path"]()[0]
    initial = LIB["identity"](source)
    expected_source = plan["source"] if plan else expected_source or initial
    if initial != expected_source:
        return dict(aborted=True, conflict=True, reason="Database replaced", state=state())
    info = source.lstat()
    if source.resolve() != source or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Expected a regular local Jellyfin database")
    keep = bool(plan and plan.get("keepBackup", True))
    required = chosen.stat().st_size if chosen else info.st_size * 2
    if keep:
        check_space(source, directory, info.st_size * 2)
    else:
        if shutil.disk_usage(source.parent).free < required + 64 * 1024**2:
            raise OSError("Insufficient free space for replacement")
    # Keep the original inode and sidecars until the restored service is stable.
    stage = restore_stage(source, directory)
    private = None
    if stage is None:
        scratch_size = required + (info.st_size if keep or chosen else 0)
        private = PrivateStage(source, directory, scratch_size)
        stage = private.path
    work = private.work if private else stage
    live = private.live if private else source
    old = stage / "original.db"
    new = work / "replacement.db"
    switched = False
    saved = []
    safe = None
    preserve = False
    stop_requested = False
    try:
        if chosen:
            shutil.copyfile(chosen, new)
            if validate(new) != schema:
                raise ValueError("Backup changed")
        if running:
            report("stoppingService")
            stop_requested = True
            control("stop")
        ensure_stopped()
        version = source_version(source)
        if LIB["identity"](source) != expected_source:
            raise Conflict("Database replaced")
        if keep:
            report("savingBackup")
            safe = save_backup(directory, account, actor, "upload")
        report("checkingCopy", safety=safe["path"] if safe else None)
        if plan:
            if safe:
                shutil.copyfile(safe["path"], new)
            else:
                with new.open("xb") as out:
                    export_to(out, account)
            if LIB["identity"](source) != plan["source"] or source_version(source) != version:
                raise Conflict("Database changed during snapshot")
            schema = validate(new)
            verify_storage = apply_plan(new, plan)
            if validate(new) != schema:
                raise ValueError("Schema changed")
        else:
            # A stopped database with outstanding WAL pages needs a consistent
            # view for schema validation. Never publish that view as a backup.
            current = source
            if any(os.path.lexists(str(source) + ext) for ext in SUFFIXES):
                current = work / "schema.db"
                with current.open("xb") as out:
                    export_to(out, account)
            if validate(current) != schema:
                raise ValueError("Incompatible database schema")
        ensure_stopped()
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or source.resolve() != source:
            raise ValueError("Database path changed")
        with source.open("rb") as f:
            wal = f.read(20)[18:20] == b"\x02\x02"
        if wal:
            with closing(sqlite3.connect(new)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                if db.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
                    raise RuntimeError("Cannot preserve WAL mode")
        if private:
            new = private.publish_copy(new)
        with os.fdopen(os.open(new, os.O_RDONLY | os.O_NOFOLLOW), "rb") as f:
            staged = os.fstat(f.fileno())
            if (not stat.S_ISREG(staged.st_mode) or staged.st_nlink != 1
                    or staged.st_uid != os.geteuid()):
                raise ValueError("Invalid replacement database")
            os.fchown(f.fileno(), info.st_uid, info.st_gid)
            os.fchmod(f.fileno(), stat.S_IMODE(info.st_mode))
            if "system.posix_acl_access" in os.listxattr(source):
                os.setxattr(f.fileno(), "system.posix_acl_access", os.getxattr(source, "system.posix_acl_access"))
            os.fsync(f.fileno())
        ensure_stopped()
        if source_version(source) != version:
            raise Conflict("Database changed before replacement")
        report("replacing")
        ensure_stopped()
        if plan and verify_storage:
            verify_storage()
            ensure_stopped()
        # Reporting progress and checking the service can both take time.
        if current_source() != expected_source or source_version(source) != version:
            raise Conflict("Database changed before replacement")
        if private:
            private.verify()
        os.link(live, old, follow_symlinks=False)
        for suffix in SUFFIXES:
            side = Path(str(live) + suffix)
            if os.path.lexists(side):
                if not stat.S_ISREG(side.lstat().st_mode):
                    raise ValueError("Unexpected database sidecar")
                os.replace(side, stage / side.name)
                saved.append(side)
        sync_directory(stage)
        os.replace(new, live)
        switched = True
        sync_directory(live.parent)
        if private:
            private.verify()
        if validate(source) != schema:
            raise RuntimeError("Installed database verification failed")
        if running:
            report("checkingStartup")
            stable_start()
        else:
            ensure_stopped()
        return dict(restored=name, uploaded=(plan.get("repair", {}).get("total") or
                    plan.get("cleanup", {}).get("total") or len(plan["changes"])) if plan else 0,
                    safety=safe["path"] if safe else None, state="active" if running else "inactive")
    except Exception as failure:
        if not (stop_requested or switched or saved) and running:
            raise
        try:
            report("recovering")
            if switched or saved:
                if state() != "inactive":
                    control("stop")
                ensure_stopped()
                if switched:
                    for suffix in SUFFIXES:
                        side = Path(str(live) + suffix)
                        if os.path.lexists(side):
                            os.replace(side, stage / ("failed" + suffix))
                    os.replace(old, live)
                for side in saved:
                    os.replace(stage / side.name, side)
                sync_directory(live.parent)
            if stop_requested and state() != "active":
                stable_start()
        except Exception as recovery:
            preserve = True
            location = os.readlink(stage) if private else stage
            raise RuntimeError(f"Recovery incomplete: {recovery}. Check {location} and {safe}") from failure
        return dict(rolledBack=switched, aborted=True, conflict=isinstance(failure, Conflict), reason=DIAG["diagnostic"](failure),
                    safety=safe["path"] if safe else None, state=state())
    finally:
        if private:
            private.preserve = preserve
            private.stack.close()
        elif not preserve:
            shutil.rmtree(stage, ignore_errors=True)


def unlink_backup(directory, name):
    path = checked_backup(directory, name)
    if path.lstat().st_nlink != 1 or any(os.path.lexists(str(path) + s) for s in SUFFIXES):
        raise ValueError("Expected a standalone backup file")
    path.unlink()
    sync_directory(directory)


def delete_backup(directory, name):
    unlink_backup(directory, name)
    return {"deleted": name, **archive_view(directory)}


def media_index(path):
    validate(path)
    with closing(sqlite3.connect(path.as_uri() + "?immutable=1&mode=ro", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        columns = {r[1] for r in db.execute("PRAGMA table_info(BaseItems)")}
        fields = ["Type", "Path", *LIB["EDITABLE"]]
        sql = "SELECT Id," + ",".join(key if key in columns else "NULL" for key in fields) + " FROM BaseItems"
        result = {}
        for uid, *values in db.execute(sql):
            kind = (values[0] or "").split(".")[-1]
            if kind not in LIB["TYPES"] or LIB["protected"](uid, values[1]):
                continue
            result[uid] = dict(zip(fields, values))
        return result


def compare_databases(directory, left, right, account):
    if left == right:
        raise ValueError("Select different sources")
    first = media_index(checked_backup(directory, left))
    if right == "current":
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            path = Path(tmp) / "current.db"
            with path.open("xb") as out:
                export_to(out, account)
            second = media_index(path)
    else:
        second = media_index(checked_backup(directory, right))
    counts = dict(added=0, removed=0, modified=0)
    rows = []
    for uid in sorted(first.keys() | second.keys()):
        a, b = first.get(uid), second.get(uid)
        if a == b:
            continue
        change = "added" if a is None else "removed" if b is None else "modified"
        counts[change] += 1
        if len(rows) < 500:
            keys = [k for k in a if a[k] != b[k]] if a and b else ["Path"]
            values = {k: [str((r or {}).get(k) or "")[:300] if (r or {}).get(k) != 0 else "0"
                          for r in (a, b)] for k in keys}
            rows.append(dict(id=uid, change=change, name=(b or a)["Name"], fields=values))
    return dict(counts=counts, rows=rows)


def send_session_copy(actor, token, expected, account):
    if not re.fullmatch("[0-9a-f]{64}", token) or not actor:
        raise ValueError("Invalid snapshot request")
    source, _ = DIAG["database_path"]()
    def check_source():
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or expected != f"{info.st_dev}:{info.st_ino}":
            raise RuntimeError("Database changed")
    check_source()
    with socket.socket(socket.AF_UNIX) as conn:
        conn.settimeout(60)
        conn.connect("\0jf-copy-" + token)
        peer = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
        if peer != pwd.getpwnam(actor).pw_uid:
            raise PermissionError("Wrong session owner")
        check_space(source, Path(tempfile.gettempdir()))
        with tempfile.TemporaryFile() as out:
            export_to(out, account)
            check_source()
            size = os.fstat(out.fileno()).st_size
            conn.sendall(size.to_bytes(8, "big"))
            conn.sendfile(out, count=size)
    return {"ok": True}


def perform(action, name="", actor="", plan=None):
    if os.geteuid() != 0 or action not in ("start", "stop", "backup", "list", "restore", "deleteBackup",
                                          "upload", "status", "history", "compare", "importBackup",
                                          "downloadBackup", "retention", "pluginUpdate", "sessionCopy"):
        raise PermissionError("Cockpit administrative access required")
    BACKUPS.mkdir(mode=0o700, exist_ok=True)
    info = BACKUPS.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o077:
        raise PermissionError("Unsafe backup directory")
    fd = os.open(BACKUPS / ".lock", os.O_CREAT | os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(fd, "a") as lock:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise PermissionError("Unsafe lock file")
        if action == "status":
            job = read_status(BACKUPS, lock)
            job.update(state=state(), source=current_source())
            if name == "archives" and not job.get("running"):
                job["revision"] = archive_view(BACKUPS)["revision"]
            return job
        if action == "history":
            return history_page(BACKUPS, int(name or 0))
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if action in ("importBackup", "downloadBackup"):
                raise RuntimeError("Another operation is running")
            return {"busy": True}
        if action == "pluginUpdate":
            updates = runpy.run_path(str(HERE / "updates.py"))
            return updates["install"](name, plan)
        if action in ("start", "stop", "backup", "deleteBackup", "importBackup", "downloadBackup", "retention"):
            record = dict(action=action, actor=actor, started=time.time())
            try:
                result = locked_action(action, name, actor, plan)
            except Exception as exc:
                remember(BACKUPS, dict(record, updated=time.time(), phase="operationError", reason=DIAG["diagnostic"](exc)))
                raise
            details = {k:v for k,v in result.items() if k not in ("backups","revision")}
            remember(BACKUPS, dict(record, updated=time.time(), phase="completed", **details))
            if action in ("importBackup", "retention"):
                result.update(archive_view(BACKUPS))
            if "backups" in result:
                result["source"] = current_source()
            return result
        return locked_action(action, name, actor, plan)


def locked_action(action, name, actor, plan):
    if action == "list":
        return dict(archive_view(BACKUPS), source=current_source())
    if action == "importBackup":
        return import_backup(BACKUPS, actor, int(name), sys.stdin.buffer, sys.stdout.buffer, portable=plan == "jfbackup")
    if action == "downloadBackup":
        return download_backup(BACKUPS, name, sys.stdout.buffer, portable=plan == "jfbackup")
    if action == "retention":
        return save_retention(BACKUPS, int(name), plan)
    if action == "deleteBackup":
        confirm_archive(BACKUPS, plan)
        return delete_backup(BACKUPS, name)
    if action == "restore":
        revision, source = plan or ("", "")
        confirm_archive(BACKUPS, revision, source or "")
    status = DIAG["service_status"]()
    if action == "compare" and plan != "current":
        return compare_databases(BACKUPS, name, plan, None)
    if action in ("backup", "restore", "upload", "compare", "sessionCopy"):
        if status["state"] not in ("active", "inactive") or not status["user"]:
            raise RuntimeError("Check Jellyfin service status and service user")
        account = pwd.getpwnam(status["user"])
        if account.pw_uid == 0:
            raise PermissionError("Expected unprivileged Jellyfin account")
        if action == "sessionCopy":
            if status["state"] != "active":
                raise RuntimeError("Service state changed")
            return send_session_copy(actor, name, plan, account)
        if action == "compare":
            return compare_databases(BACKUPS, name, plan, account)
        if action == "upload":
            if not plan:
                raise ValueError("Missing changes")
            return tracked_restore(BACKUPS, "", account, status["state"] == "active", actor, plan)
        if action == "restore":
            return tracked_restore(BACKUPS, name, account, status["state"] == "active", actor,
                                   expected_source=source)
        return save_backup(BACKUPS, account, actor)
    if status["state"] not in (("inactive", "failed") if action == "start" else ("active",)):
        raise RuntimeError("Service state changed")
    return {"state": control(action)}


def main():
    os.umask(0o077)
    action, *args = sys.argv[1:]
    actor = args[0] if args and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.@-]{0,127}", args[0]) else ""
    if action == "export" and os.geteuid() != 0:
        source, _ = DIAG["database_path"]()
        export_snapshot(source, lambda: DIAG["service_status"]()["state"], sys.stdout.buffer)
    elif action == "sessionCopy":
        print(json.dumps(perform(action, args[1], actor, args[2])))
    elif action in ("importBackup", "downloadBackup", "retention"):
        if action == "importBackup":
            for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGALRM):
                signal.signal(sig, interrupted_transfer)
        result = perform(action, args[1], actor, args[2] if len(args) > 2 else None)
        if action != "downloadBackup":
            print(json.dumps(result), flush=True)
    elif action in ("history", "status"):
        print(json.dumps(perform(action, args[0] if args else "")))
    elif action == "deleteBackup":
        name = args[0]
        print(json.dumps(perform(action, name, args[1][:128], args[2])))
    elif action == "compare":
        left, right = args
        print(json.dumps(perform(action, left, plan=right)))
    elif action in ("upload", "upload-job"):
        if os.geteuid() != 0:
            raise PermissionError("Cockpit administrative access required")
        raw = sys.stdin.buffer.read(MAX_PLAN + 1)
        plan = parse_plan(raw)
        if action == "upload-job":
            print(json.dumps(perform("upload", actor=actor, plan=plan)))
        else:
            subprocess.run(["/usr/bin/systemd-run", "--quiet", "--collect", "--wait", "--pipe",
                            "/usr/bin/python3", "-I", "-B", str(HERE / "admin.py"),
                            "upload-job", actor], input=raw, env=ENV, check=True)
    elif action == "restore":
        if (os.geteuid() != 0 or len(args) != 4 or not NAME.fullmatch(args[1])
                or not re.fullmatch(r"[a-f0-9]{64}", args[2]) or not re.fullmatch(r"\d+:\d+", args[3])):
            raise PermissionError("Invalid restore request")
        # A Cockpit disconnect must not kill the restore between stop and start.
        subprocess.run(["/usr/bin/systemd-run", "--quiet", "--collect", "--wait", "--pipe",
                        "/usr/bin/python3", "-I", "-B", str(HERE / "admin.py"),
                        "restore-job", actor, *args[1:]], stdin=subprocess.DEVNULL, env=ENV, check=True)
    elif action == "restore-job":
        print(json.dumps(perform("restore", args[1], actor, args[2:])))
    else:
        print(json.dumps(perform(action, actor=actor)))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(DIAG["diagnostic"](exc))
