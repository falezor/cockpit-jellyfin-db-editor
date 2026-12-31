"""One private snapshot per Cockpit channel. JSON lines in both directions."""
import base64
import hashlib
import io
import json
import stat
from collections import Counter, defaultdict
import os
from pathlib import Path
import runpy
import select
import secrets
import socket
import struct
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing, contextmanager

TYPES = ("Movie", "Series", "Season", "Episode", "Video", "MusicVideo",
         "Audio", "MusicAlbum", "AudioBook", "Book", "Photo", "Trailer")
LIMIT = 50
REPAIR = runpy.run_path(str(Path(__file__).with_name("jf_repair.py")))


diagnostic = runpy.run_path(str(Path(__file__).with_name("diagnostics.py")))["diagnostic"]


class SourceChanged(Exception):
    pass


def stopped_signature(path, service_state):
    if service_state() != "inactive":
        raise SourceChanged
    for suffix in ("-wal", "-shm", "-journal"):
        try:
            Path(str(path) + suffix).lstat()
        except FileNotFoundError:
            continue
        raise SourceChanged
    info = path.stat()
    if not stat.S_ISREG(info.st_mode):
        raise SourceChanged
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def configure(work):
    work.execute("PRAGMA trusted_schema=OFF")
    work.execute("PRAGMA query_only=ON")
    work.create_function("kind", 1, lambda t: (t or "").rsplit(".", 1)[-1], deterministic=True)
    work.create_function("fold", 1, lambda s: str(s or "").casefold(), deterministic=True)


def peer_uid(conn):
    return struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]


@contextmanager
def service_copy(path):
    # One Linux abstract socket per channel. No database travels through the browser.
    token = secrets.token_hex(32)
    with tempfile.TemporaryDirectory(prefix="jf-channel-") as directory:
        private = Path(directory) / "snapshot.db"
        with socket.socket(socket.AF_UNIX) as listener:
            listener.bind("\0jf-copy-" + token)
            listener.listen(1)
            listener.settimeout(30)
            send({"snapshot": token, "source": identity(path)})
            conn, _ = listener.accept()
            with conn:
                if peer_uid(conn) != 0:
                    raise PermissionError("Expected administrative helper")
                conn.settimeout(260)
                with conn.makefile("rb") as stream, private.open("xb") as out:
                    header = stream.read(8)
                    if len(header) != 8 or int.from_bytes(header, "big") < 512:
                        raise SourceChanged
                    remaining = int.from_bytes(header, "big")
                    while remaining:
                        chunk = stream.read(min(remaining, 1024 * 1024))
                        if not chunk:
                            raise SourceChanged
                        out.write(chunk)
                        remaining -= len(chunk)
        with closing(sqlite3.connect("")) as work:
            snapshot(private, work)
            private.unlink()
            yield work


@contextmanager
def working_copy(path, service_state, allow_service=False):
    # Keep SQLite's online backup for live databases, including committed WAL pages.
    with closing(sqlite3.connect("")) as work:
        try:
            snapshot(path, work)
        except sqlite3.OperationalError as exc:
            # Python 3.10 does not expose sqlite_errorname.
            code = getattr(exc, "sqlite_errorname", None)
            if not (code or "").startswith("SQLITE_READONLY") and not (
                    code is None and "readonly database" in str(exc)):
                raise
        else:
            yield work
            return

    if allow_service and service_state() == "active":
        with service_copy(path) as work:
            yield work
        return

    # A cleanly stopped WAL database can lack both sidecars. Stage a single
    # private copy and never bypass locking on the original Jellyfin database.
    before = stopped_signature(path, service_state)
    with tempfile.TemporaryDirectory(prefix="cockpit-jellyfin-") as directory:
        private = Path(directory) / "work.db"
        deadline = time.monotonic() + 90
        with path.open("rb") as source, private.open("xb") as target:
            remaining = before[2]
            while remaining:
                if time.monotonic() > deadline:
                    raise TimeoutError
                block = source.read(min(1024 * 1024, remaining))
                if not block:
                    raise SourceChanged
                target.write(block)
                remaining -= len(block)
        if stopped_signature(path, service_state) != before:
            raise SourceChanged
        with closing(sqlite3.connect(private.as_uri() + "?mode=ro&immutable=1", uri=True)) as work:
            # Keep only the open descriptor, even if Cockpit kills the process.
            private.unlink()
            configure(work)
            work.execute("SELECT Id, Type, Name, Path FROM BaseItems LIMIT 0")
            with closing(sqlite3.connect("")) as writable:
                work.backup(writable, pages=256)
                configure(writable)
                yield writable


def snapshot(path, work):
    deadline = time.monotonic() + 90

    def progress(status, remaining, total):
        if time.monotonic() > deadline:
            raise TimeoutError

    # Never use immutable on the live database. Committed changes may be in WAL.
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=3)) as src:
        src.execute("PRAGMA query_only=ON")
        src.execute("PRAGMA trusted_schema=OFF")
        src.execute("SELECT Id, Type, Name, Path FROM BaseItems LIMIT 0")
        src.backup(work, pages=256, progress=progress, sleep=0.1)
    configure(work)


def norm(value):
    return str(value or "").lower().replace("-", "")


def under(path, root):
    return bool(root) and (path == root or path.startswith(root.rstrip("/") + "/"))


UNSAFE = {"rootDown", "emptyRoot", "offline", "detached", "unmounted", "denied", "unknown"}


def remembered_disks(path, active, roots):
    """Keep only media mount points, in the unprivileged account's config."""
    try:
        known = json.loads(path.read_text())
        if not isinstance(known, dict):
            known = {}
    except (OSError, ValueError):
        known = {}
    current = {}
    devices = None
    try:
        raw = subprocess.check_output(
            ["/usr/bin/lsblk", "--json", "--list", "--output", "NAME,UUID,MOUNTPOINTS"],
            timeout=3, stderr=subprocess.DEVNULL, env={"LC_ALL":"C", "PATH":"/usr/bin:/bin"})
        blocks = json.loads(raw)["blockdevices"]
        devices = set()
        for item in blocks:
            device = item.get("uuid") or item["name"]
            devices.add(device)
            for mount in item.get("mountpoints") or []:
                if mount and mount in active:
                    current[mount] = device
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        devices = None
    changed = False
    for root in roots:
        key = mount_key(root, active)
        if not key or key[0] == "/":
            continue
        point = key[0]
        device = current.get(point, known.get(point))
        if point not in known or device != known[point]:
            known[point] = device
            changed = True
    if changed:
        try:
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
                json.dump(known, out)
            try:
                os.replace(out.name, path)
            finally:
                Path(out.name).unlink(missing_ok=True)
        except OSError:
            pass
    return {mp: ("offline" if not isinstance(dev, str) or devices is None
                 else "unmounted" if dev in devices else "detached")
            for mp, dev in known.items() if mp.startswith("/") and mp not in active}


def mounts():
    try:
        active = {}
        for line in Path("/proc/self/mountinfo").read_text().splitlines():
            fields = line.split()
            active[fields[4].replace("\\040", " ")] = (fields[0], fields[2], fields[3])
        config = Path("/etc/fstab")
        lines = config.read_text().splitlines() if config.exists() else []
        configured = {parts[1].replace("\\040", " ") for line in lines
                      if len(parts := line.split("#")[0].split()) >= 3 and parts[1].startswith("/")}
        if "/" in active:
            return active, configured - active.keys()
    except (OSError, UnicodeError, IndexError):
        pass
    return {}, set()


def mount_key(path, active):
    while path.startswith("/"):
        if path in active:
            return path, active[path]
        if path == "/":
            break
        path = path.rsplit("/", 1)[0] or "/"
    return None


def root_state(root):
    try:
        with os.scandir(root) as files:
            return "found" if next(files, None) is not None else "emptyRoot"
    except (FileNotFoundError, NotADirectoryError):
        return "rootDown"
    except PermissionError:
        return "denied"
    except OSError:
        return "unknown"


def check_path(path, root, offline):
    if any(under(root, m) or under(path, m) for m in offline):
        return "offline"
    if not path or not path.startswith("/") or path.startswith("//") or "\0" in path:
        return "virtual"
    try:
        if root and under(path, root):
            try:
                os.stat(root)
            except FileNotFoundError:
                return "rootDown"
        os.stat(path)
        return "found" if os.access(path, os.R_OK) else "denied"
    except PermissionError:
        return "denied"
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "unknown"


def thumbnail(filename, roots, large=False):
    if not filename:
        return None
    try:
        from PIL import Image
        if not isinstance(filename, (str, Path)) or not Path(filename).is_absolute():
            return None
        path = Path(filename).resolve(strict=True)
        if path.suffix.lower() not in (".jpeg", ".jpg", ".png", ".webp"):
            return None
        if not any(path.is_relative_to(root) for root in roots):
            return None
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 16 * 1024**2:
            return None
        size = (360, 540) if large else (68, 96)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as source:
            if not os.path.samestat(info, os.fstat(fd)) or Path(os.readlink(f"/proc/self/fd/{fd}")) != path:
                return None
            raw = source.read(16 * 1024**2 + 1)
        if len(raw) != info.st_size:
            return None
        with Image.open(io.BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as img:
            if max(img.size) > 16384 or img.width * img.height > 24000000:
                return None
            img.draft("RGB", size)
            img.thumbnail(size)
            buf = io.BytesIO()
            clean = img.convert("RGB")
            clean.info.clear()
            clean.save(buf, "JPEG", quality=78)
            return base64.b64encode(buf.getvalue()).decode("ascii")
    except (ImportError, OSError, ValueError, RuntimeError, SyntaxError):
        return None
    except Image.DecompressionBombError:
        return None


def protected(uid, path):
    location = (path or "").lower().replace("\\", "/").rstrip("/")
    return norm(uid) == "0"*31+"1" or under(location, "%metadatapath%/views")


class Catalog:
    def __init__(self, work, data_dir):
        self.work = work
        self.libraries = {}
        self.roots = {}
        self.items = {}
        self.groups = {}
        self.images = {}
        self.states = {}
        self.scanned = False
        self.data_dir = data_dir
        self.image_roots = [(data_dir / "metadata").resolve()]
        columns = {r[1] for r in work.execute("PRAGMA table_info(BaseItems)")}
        by_folder, locations = defaultdict(list), {}
        if "TopParentId" in columns:
            for uid, path in work.execute("SELECT Id,Path FROM BaseItems WHERE Id=TopParentId AND Path IS NOT NULL"):
                if path.startswith("/"):
                    self.roots[norm(uid)] = path.rstrip("/") or "/"
        if "Data" in columns:
            for uid, name, raw in work.execute("SELECT Id,Name,Data FROM BaseItems WHERE kind(Type)='CollectionFolder' ORDER BY Name"):
                self.libraries[uid] = name or uid
                try:
                    data = json.loads(raw or "{}")
                except (TypeError, ValueError):
                    continue
                if not isinstance(data, dict):
                    continue
                folder_ids = data.get("PhysicalFolderIds")
                for folder in folder_ids if isinstance(folder_ids, list) else []:
                    if isinstance(folder, str) and folder and uid not in by_folder[norm(folder)]:
                        by_folder[norm(folder)].append(uid)
                locations_list = data.get("PhysicalLocationsList")
                for path in locations_list if isinstance(locations_list, list) else []:
                    if isinstance(path, str) and path.startswith("/"):
                        locations[path.rstrip("/")] = uid
        folders = sorted(locations, key=len, reverse=True)
        for root in set(self.roots.values()) | set(locations):
            if root.startswith("/") and root != "/":
                try:
                    self.image_roots.append(Path(root).resolve())
                except (OSError, RuntimeError):
                    pass
        extra = ("TopParentId", "SeriesId", "ParentId", "ProductionYear",
                 "ParentIndexNumber", "IndexNumber", "PrimaryVersionId")
        fields = ",".join(k if k in columns else "NULL" for k in extra)
        sql = ("SELECT Id,Name,kind(Type),Path," + fields +
               " FROM BaseItems WHERE kind(Type) IN (" + ",".join("?" for _ in TYPES) + ")")
        keys = defaultdict(list)
        for uid, name, kind, path, top, series, parent, year, season, number, primary in work.execute(sql, TYPES):
            path = path or ""
            if protected(uid, path):
                continue
            root = self.roots.get(norm(top), "")
            libs = by_folder.get(norm(top), [])
            if not libs or not root:
                match = next((p for p in folders if under(path, p)), None)
                if match:
                    root, libs = root or match, libs or [locations[match]]
            if not root and path.startswith(("/mnt/", "/media/")) and path.count("/") >= 3:
                root = "/".join(path.split("/")[:3])
            item = dict(id=uid, name=name or "", kind=kind, path=path, year=year, series=series,
                        parent=parent, season=number if kind == "Season" else season,
                        number=number, root=root, libs=libs, issues=[])
            self.items[uid] = item
            if path:
                keys["dupPath", kind, path].append(item)
            if series and kind == "Episode" and number is not None and not primary:
                keys["dupEpisode", series, season, number].append(item)
            if kind in ("Movie", "Series") and name and not primary:
                for lib in libs:
                    keys["dupTitle", lib, kind, name.casefold(), year].append(item)
        for key, matches in keys.items():
            if len(matches) > 1:
                for row in matches:
                    if key[0] not in row["issues"]:
                        row["issues"].append(key[0])
        for item in self.items.values():
            parent = self.items.get(item["parent"], {})
            series = item["series"] or parent.get("series") or parent.get("id")
            group = series if item["kind"] in ("Episode", "Season") and series in self.items else item["id"]
            item["group"] = group
            self.groups[group] = self.items[group]
        if work.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='BaseItemImageInfos'").fetchone():
            for uid, path in work.execute("SELECT ItemId,Path FROM BaseItemImageInfos WHERE ImageType IN (0,5) ORDER BY ImageType"):
                if uid in self.items and isinstance(path, str) and path:
                    self.images.setdefault(uid, path.replace("%MetadataPath%", str(data_dir / "metadata"))
                                           .replace("%AppDataPath%", str(data_dir)))
        self.remembered = {}
        self.recheck()
        self.initial = self.active

    def recheck(self):
        self.cached_result = None
        self.thumbnails = {}
        self.states.clear()
        self.root_states = {}
        self.active, self.offline = mounts()

    def storage(self, row):
        root, path = row["root"], row["path"]
        if not self.initial or not self.active:
            return "unknown"
        for key in (root, path):
            for point, reason in self.remembered.items():
                if under(key, point):
                    return reason
            if key.startswith("/") and (mount_key(key, self.initial) != mount_key(key, self.active)
                                        or any(under(key, m) for m in self.offline)):
                return "offline"
        if root:
            if root not in self.root_states:
                self.root_states[root] = root_state(root)
            if self.root_states[root] != "found":
                return self.root_states[root]
        return check_path(path, "", set())

    def guard(self, targets, records=None):
        self.recheck()
        digest = hashlib.sha256()
        for uid in sorted(targets):
            row = (self.items if records is None else records).get(uid)
            if not row:
                raise ValueError("protected")
            state = self.status(row)
            if state in UNSAFE:
                raise ValueError("unsafeDisk", state, row["root"] or row["path"])
            digest.update(repr((uid, state, row["root"], mount_key(row["root"], self.active),
                                mount_key(row["path"], self.active))).encode())
        return digest.hexdigest()

    def status(self, row):
        if row["id"] not in self.states:
            self.states[row["id"]] = self.storage(row)
        return self.states[row["id"]]

    def picture(self, uid, large=False):
        row = self.items[uid]
        filename = self.images.get(uid) or self.images.get(row["group"])
        if large or not filename:
            return thumbnail(filename, self.image_roots, large)
        if filename not in self.thumbnails:
            if len(self.thumbnails) >= 80:
                self.thumbnails.pop(next(iter(self.thumbnails)))
            self.thumbnails[filename] = thumbnail(filename, self.image_roots)
        return self.thumbnails[filename]

    def scan(self):
        self.recheck()
        total = len(self.items)
        last = time.monotonic()
        for i, row in enumerate(self.items.values()):
            self.status(row)
            if time.monotonic() - last > .5:
                send(dict(progress=i+1, total=total))
                last = time.monotonic()
        self.scanned = True

    def disks(self):
        self.recheck()
        groups = {}
        for row in self.items.values():
            path = row["root"] or row["path"]
            if not path.startswith("/"):
                continue
            mount = mount_key(path, self.active)
            root = row["root"] or (mount[0] if mount else "/")
            if root not in groups:
                status = self.storage({"root": root, "path": root})
                groups[root] = dict(root=root, mount=mount[0] if mount else "",
                                    state=status, count=0)
            groups[root]["count"] += 1
        return [groups[k] for k in sorted(groups)]

    def filtered(self, req):
        query = str(req.get("query", "")).strip().casefold()[:256]
        lib = req.get("lib", "")
        group = req.get("group", "")
        media = req.get("type", "")
        problems = req.get("problems") and self.scanned
        issue = req.get("issue") if problems else ""
        key = (query, lib, group, media, bool(problems), issue, bool(req.get("whole")))
        if self.cached_result and self.cached_result[0] == key:
            return self.cached_result[1]
        selected = []
        groups = {}
        counts = Counter()
        for row in self.items.values():
            if lib and lib not in row["libs"]:
                continue
            if problems and not row["issues"] and self.status(row) in ("found", "virtual"):
                continue
            if issue and issue not in row["issues"] and self.status(row) != issue:
                continue
            gid = row["group"]
            matches = not query or query in row["name"].casefold() or query in row["path"].casefold()
            if matches or gid == group:
                groups[gid] = self.groups[gid]
            if not matches and not (group == gid and req.get("whole")):
                continue
            if group and gid != group:
                continue
            counts[row["kind"]] += 1
            if not media or row["kind"] == media:
                selected.append(row)
        def order(r):
            return (self.groups[r["group"]]["name"].casefold(), r["group"],
                    -2 if r["id"] == r["group"] else (r["season"] if r["season"] is not None else -1),
                    -1 if r["kind"] == "Season" else (r["number"] or 0), r["name"].casefold(), r["id"])
        selected.sort(key=order)
        side = sorted(groups.values(), key=lambda r: (r["name"].casefold(), r["id"]))
        result = selected, side, counts
        self.cached_result = key, result
        return result

    def page(self, req):
        limit = req.get("limit", LIMIT)
        if type(limit) is not int or limit not in (25, 50, 100, 200):
            limit = LIMIT
        artwork = req.get("thumbnails", True)
        if req.get("detail") in self.items:
            uid = req["detail"]
            columns = {r[1] for r in self.work.execute("PRAGMA table_info(BaseItems)")}
            fields = [k for k in ("Id","Type","Name","OriginalTitle","SortName","SeriesName","ProductionYear","ParentIndexNumber",
                      "IndexNumber","Path","ParentId","SeriesId","DateCreated","DateModified","Overview") if k in columns]
            values = self.work.execute("SELECT "+",".join(fields)+" FROM BaseItems WHERE Id=?", (uid,)).fetchone()
            return dict(detail=dict(zip(fields, values)), poster=self.picture(uid, True) if artwork else None)
        if req.get("scan"):
            self.scan()
        elif req.get("action") == "select":
            self.recheck()
        group = req.get("group", "")
        selected, side, counts = self.filtered(req)
        if req.get("action") == "select":
            selection = []
            skipped = 0
            last = time.monotonic()
            for n, r in enumerate(selected):
                state = self.status(r)
                if state in UNSAFE:
                    skipped += 1
                elif r["issues"] or state == "missing":
                    selection.append(r["id"])
                if time.monotonic() - last > .5:
                    send(dict(progress=n+1, total=len(selected)))
                    last = time.monotonic()
            return dict(selection=selection, skipped=skipped)
        page = max(0, min(int(req.get("page", 0)), (len(selected)-1)//limit))
        rows = [dict(r, state=self.status(r)) for r in selected[page*limit:(page+1)*limit]]
        offset = max(0, min(int(req.get("offset", 0)), max(0,(len(side)-1)//20*20)))
        cards = [dict(id=r["id"], name=r["name"], year=r["year"], kind=r["kind"],
                      image=self.picture(r["id"]) if artwork else None) for r in side[offset:offset+20]]
        return dict(counts=counts, total=len(selected), page=page, limit=limit, rows=rows,
                    libraries=self.libraries, cards=cards, offset=offset, groups=len(side),
                    scanned=self.scanned, groupName=self.groups[group]["name"] if group in self.groups else "")


EDITABLE = ("Name", "OriginalTitle", "SortName", "ProductionYear", "ParentIndexNumber", "IndexNumber", "Overview")


def clean_field(key, value):
    if not isinstance(value, str) or "\0" in value:
        raise ValueError("invalidField")
    value = value.strip()
    if key in ("ProductionYear", "ParentIndexNumber", "IndexNumber"):
        if not value:
            return None
        if not value.isascii() or not value.isdigit() or len(value) > 7 or int(value) > (9999 if key == "ProductionYear" else 1000000):
            raise ValueError("invalidField")
        return int(value)
    if (key == "Name" and not value) or len(value) > (32000 if key == "Overview" else 500):
        raise ValueError("invalidField")
    return value or None


def identity(path):
    info = path.stat()
    return f"{info.st_dev}:{info.st_ino}"


def fingerprint(db, uid):
    row = db.execute("SELECT * FROM BaseItems WHERE Id=?", (uid,)).fetchone()
    return hashlib.sha256(repr(row).encode()).hexdigest() if row else None


@contextmanager
def query_memory(db):
    if hasattr(db, "setlimit"):
        yield
        return
    # Python 3.10 lacks Connection.setlimit. Each channel has a dedicated
    # single-threaded Linux process. Cap its growth for this query only.
    import resource
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    current = int(Path("/proc/self/statm").read_text().split()[0]) * os.sysconf("SC_PAGE_SIZE")
    cap = min(v for v in (current + (96 << 20), soft, hard) if v != resource.RLIM_INFINITY)
    resource.setrlimit(resource.RLIMIT_AS, (cap, hard))
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_AS, (soft, hard))


def query_copy(db, sql):
    try:
        with query_memory(db):
            return bounded_query(db, sql)
    except MemoryError:
        raise ValueError("invalidQuery") from None


def bounded_query(db, sql):
    """Run a bounded read query without exposing write or extension APIs."""
    if not isinstance(sql, str) or not sql.strip() or len(sql) > 16000:
        raise ValueError("invalidQuery")
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_RECURSIVE}
    functions = set("avg count max min sum total group_concat length coalesce ifnull nullif "
                    "lower upper trim ltrim rtrim substr round abs replace instr like glob "
                    "date datetime time strftime typeof kind fold".split())
    def authorize(op, arg, function, database, trigger):
        if op in allowed or (op == sqlite3.SQLITE_FUNCTION and function in functions):
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    deadline = time.monotonic() + 3
    db.execute("PRAGMA query_only=ON")
    db.set_authorizer(authorize)
    db.set_progress_handler(lambda: int(time.monotonic() > deadline), 5000)
    previous = db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2**20) if hasattr(db, "setlimit") else None
    try:
        with closing(db.execute(sql)) as cursor:
            if not cursor.description or len(cursor.description) > 64:
                raise ValueError("invalidQuery")
            rows, budget = [], 256000
            for row in cursor:
                cells = [f"[{len(v)} B]" if isinstance(v, bytes) else str(v)[:1000] if v is not None else "NULL"
                         for v in row]
                budget -= sum(map(len, cells))
                if budget < 0 or len(rows) == 200:
                    return dict(columns=[c[0] for c in cursor.description], rows=rows, limited=True)
                rows.append(cells)
            return dict(columns=[c[0] for c in cursor.description], rows=rows, limited=False)
    finally:
        db.set_authorizer(None)
        db.set_progress_handler(None, 0)
        if previous is not None:
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, previous)


def change_sql(db, changes):
    def quote(value):
        return db.execute("SELECT quote(?)", (value,)).fetchone()[0]
    lines = ["PRAGMA foreign_keys=ON;", "BEGIN IMMEDIATE;"]
    for uid, item in changes.items():
        if item["removed"]:
            statement = "DELETE FROM BaseItems"
        else:
            assignments = [key + "=" + quote(pair[1]) for key, pair in item["fields"].items()]
            statement = "UPDATE BaseItems SET " + ", ".join(assignments)
        lines.append(statement + " WHERE Id=" + quote(uid) + ";")
    return "\n".join([*lines, "COMMIT;"])


def quote_id(name):
    return '"' + name.replace('"', '""') + '"'


def orphan_queries(db):
    # Desktop orphan_targets: only BaseItems references, never UserData.
    tables = sorted(row[1] for row in db.execute("PRAGMA table_list")
                    if row[0] == "main" and row[2] == "table" and not row[1].startswith("sqlite_"))
    for table in tables:
        if table.lower() in ("baseitems", "userdata"):
            continue
        name = quote_id(table)
        info = list(db.execute(f"PRAGMA table_info({name})"))
        refs = {fk[3] for fk in db.execute(f"PRAGMA foreign_key_list({name})")
                if fk[2].lower() == "baseitems" and (fk[4] or "Id").lower() == "id"}
        if not refs and table.startswith("BaseItem"):
            refs = {r[1] for r in info} & {"ItemId", "BaseItemId"}
        if not refs:
            continue
        terms = []
        for col in sorted(refs):
            ref = "candidate." + quote_id(col)
            terms.append(f"({ref} IS NOT NULL AND trim({ref}) <> '' AND "
                         f"replace(trim({ref}), '-', '') <> '{'0'*32}' AND "
                         f"NOT EXISTS (SELECT 1 FROM BaseItems b WHERE b.Id={ref}))")
        key = ",".join(quote_id(r[1]) for r in sorted(info, key=lambda x:x[5]) if r[5]) or "rowid"
        yield table, f"{name} AS candidate WHERE " + " OR ".join(terms), key


def orphan_report(db):
    digest = hashlib.sha256()
    tables = {}
    for table, clause, order in orphan_queries(db):
        count = 0
        for row in db.execute(f"SELECT candidate.* FROM {clause} ORDER BY {order}"):
            digest.update(repr((table, row)).encode())
            count += 1
        if count:
            tables[table] = count
    return dict(tables=tables, total=sum(tables.values()), digest=digest.hexdigest())


def clean_orphans(db, expected):
    # Caller owns a savepoint or transaction. Never accept SQL or identifiers from the UI.
    if not expected["total"] or orphan_report(db) != expected:
        raise ValueError("orphanConflict")
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='trigger'").fetchone():
        raise ValueError("protected")
    for table, clause, _ in orphan_queries(db):
        count = expected["tables"].get(table)
        if not count:
            continue
        before = db.total_changes
        deleted = db.execute(f"DELETE FROM {clause}").rowcount
        if deleted != count or db.total_changes - before != count:
            raise ValueError("protected")


def validate_request(req):
    if not isinstance(req, dict):
        raise ValueError("invalidField")
    for kind, keys in ((str, "action query type group lib issue uid detail digest sql"),
                       (bool, "scan problems thumbnails whole"),
                       (int, "offset start page count limit minutes")):
        for key in keys.split():
            if key in req and type(req[key]) is not kind:
                raise ValueError("invalidField")
    if "ids" in req and (not isinstance(req["ids"], list) or not all(isinstance(i, str) for i in req["ids"])):
        raise ValueError("invalidField")
    if "fields" in req and (not isinstance(req["fields"], dict) or
                            not all(isinstance(v, str) for v in req["fields"].values())):
        raise ValueError("invalidField")
    if "plan" in req and not isinstance(req["plan"], dict):
        raise ValueError("invalidField")


class Editor:
    """One undo savepoint per operation, on an anonymous database only."""

    def __init__(self, work, data_dir, source_id=None):
        if work.execute("PRAGMA database_list").fetchone()[2]:
            raise ValueError("protected")
        self.work = work
        self.source_id = source_id
        self.originals = {}
        self.deleted_rows = {}
        self.cleanup = None
        self.orphans = None
        self.catalog = Catalog(work, data_dir)
        self.history = []
        self.changes = {}
        self.pending = None
        self.columns = {r[1] for r in work.execute("PRAGMA table_info(BaseItems)")}
        work.execute("PRAGMA foreign_keys=ON")
        work.execute("BEGIN")

    def refresh(self):
        old = self.catalog
        fresh = Catalog(self.work, old.data_dir)
        fresh.scanned = old.scanned
        fresh.initial = old.initial
        fresh.remembered = old.remembered
        self.catalog = fresh

    def preview(self, ids):
        if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
            raise ValueError("protected")
        targets = set(ids)
        if not targets.issubset(self.catalog.items):
            raise ValueError("protected")
        children = defaultdict(set)
        for field in self.columns.intersection({"ParentId", "SeriesId", "SeasonId"}):
            for uid, parent in self.work.execute(f"SELECT Id,{field} FROM BaseItems WHERE {field} IS NOT NULL"):
                children[parent].add(uid)
        for row in self.catalog.items.values():
            if row["group"] != row["id"]:
                children[row["group"]].add(row["id"])
        stack = list(targets)
        while stack:
            for child in children[stack.pop()]:
                if child not in self.catalog.items:
                    raise ValueError("protected")
                if child not in targets:
                    targets.add(child)
                    stack.append(child)
        if len(targets) > 50000:
            raise ValueError("tooMany")
        self.pending_storage = self.catalog.guard(targets)
        self.pending = sorted(targets)
        return {"preview": len(targets), "extra": len(targets - set(ids)),
                "examples": [self.catalog.items[i]["name"] for i in dict.fromkeys(ids)][:5]}

    def apply(self, req, pending):
        edit = req["action"] == "edit"
        if edit:
            uid = req.get("uid")
            fields = req.get("fields")
            if uid not in self.catalog.items:
                raise ValueError("protected")
            if not isinstance(fields, dict) or not fields or not set(fields) <= self.columns.intersection(EDITABLE):
                raise ValueError("invalidField")
            values = {k: clean_field(k, v) for k, v in fields.items()}
            previous = self.work.execute("SELECT " + ",".join(values) + " FROM BaseItems WHERE Id=?", (uid,)).fetchone()
            delta = dict(self.changes.get(uid, {}).get("fields", {}))
            if tuple(values.values()) == previous:
                return
            for key, old in zip(values, previous):
                initial = delta.get(key, (old,))[0]
                if initial == values[key]:
                    delta.pop(key, None)
                else:
                    delta[key] = (initial, values[key])
            targets = [uid]
        else:
            if not pending or req.get("count") != len(pending):
                raise ValueError("protected")
            targets = pending
            if self.catalog.guard(targets) != self.pending_storage:
                raise ValueError("storageChanged")
            for uid in targets:
                self.deleted_rows[uid] = dict(self.catalog.items[uid], checked=self.catalog.states[uid])
        before = {i: self.changes.get(i) for i in targets}
        for i in targets:
            if i not in self.originals:
                self.originals[i] = fingerprint(self.work, i)
        rows = self.catalog.items
        self.work.execute("PRAGMA query_only=OFF")
        try:
            self.work.execute("SAVEPOINT step")
            try:
                if edit:
                    sql = "UPDATE BaseItems SET " + ",".join(k + "=?" for k in values) + " WHERE Id=?"
                    if self.work.execute(sql, (*values.values(), uid)).rowcount != 1:
                        raise ValueError("protected")
                else:
                    count = self.work.execute("SELECT count(*) FROM BaseItems").fetchone()[0]
                    for pos in range(0, len(targets), 400):
                        part = targets[pos:pos+400]
                        self.work.execute("DELETE FROM BaseItems WHERE Id IN (" + ",".join("?" * len(part)) + ")", part)
                    if count - self.work.execute("SELECT count(*) FROM BaseItems").fetchone()[0] != len(targets):
                        raise ValueError("protected")
                self.refresh()
            except Exception:
                self.work.execute("ROLLBACK TO step")
                self.work.execute("RELEASE step")
                raise
        finally:
            self.work.execute("PRAGMA query_only=ON")
        for i in targets:
            if edit and not delta:
                self.changes.pop(i, None)
            else:
                self.changes[i] = dict(id=i, name=(before[i] or rows[i])["name"], kind=rows[i]["kind"],
                                       removed=not edit, fields=delta if edit else {})
        self.history.append(before)

    def handle(self, request):
        validate_request(request)
        req = dict(request)
        action = req.get("action")
        pending, self.pending = self.pending, None
        report, self.orphans = self.orphans, None
        if action == "disks":
            return {"disks": self.catalog.disks()}
        if action == "repairScan":
            return {"repairReport": REPAIR["inspect_repair"](self.work),
                    "pending": bool(self.changes or self.cleanup)}
        if action in ("orphans", "clean", "repairApply") and (self.changes or self.cleanup):
            raise ValueError("separateCleanup")
        if self.cleanup and action in ("preview", "delete", "edit"):
            raise ValueError("separateCleanup")
        if action == "orphans":
            self.orphans = orphan_report(self.work)
            return {"orphans": self.orphans}
        if action in ("clean", "repairApply"):
            if action == "clean" and (not report or report["digest"] != req.get("digest")):
                raise ValueError("orphanConflict")
            self.work.execute("PRAGMA query_only=OFF")
            try:
                self.work.execute("SAVEPOINT step")
                try:
                    if action == "repairApply":
                        plan = req.get("plan")
                        remaining = REPAIR["apply_repair"](self.work, plan)
                        report = dict(repair=plan, total=plan["total"], remaining=remaining)
                    else:
                        clean_orphans(self.work, report)
                    self.refresh()
                except Exception:
                    self.work.execute("ROLLBACK TO step")
                    self.work.execute("RELEASE step")
                    raise
            finally:
                self.work.execute("PRAGMA query_only=ON")
            self.cleanup = report
            self.history.append({})
        if action in ("sql", "script"):
            try:
                if action == "script":
                    return {"sqlResult": {"script": change_sql(self.work, self.changes)}}
                return {"sqlResult": query_copy(self.work, req.get("sql"))}
            except (ValueError, sqlite3.Error) as exc:
                diagnostic(exc)
                return {"sqlResult": {"error": "Invalid or unsupported query"}}
        if action == "prepareUpload":
            if not (self.changes or self.cleanup) or not self.source_id:
                raise ValueError("protected")
            changes = [{"id": uid, "before": self.originals[uid], "remove": item["removed"],
                        "fields": {k: "" if v is None else str(v) for k, (_, v) in item["fields"].items()}}
                       for uid, item in self.changes.items()]
            plan = {"source": self.source_id, "changes": changes}
            if self.cleanup and "repair" in self.cleanup:
                plan["repair"] = self.cleanup["repair"]
            elif self.cleanup:
                plan["cleanup"] = self.cleanup
            targets = [i for i, change in self.changes.items() if change["removed"]]
            if targets:
                plan["storage"] = self.catalog.guard(targets, self.deleted_rows)
                if any(self.catalog.states[uid] != self.deleted_rows[uid]["checked"] for uid in targets):
                    raise ValueError("storageChanged")
            return {"uploadPlan": plan}
        if action == "preview":
            return self.preview(req.get("ids"))
        if action == "compare":
            if self.cleanup and "repair" in self.cleanup:
                return {"repairReview": self.cleanup}
            if self.cleanup:
                return {"orphans": self.cleanup, "review": True}
            start = max(0, int(req.get("start", 0)))
            return dict(diff=list(self.changes.values())[start:start+25], start=start, size=len(self.changes))
        if action == "undo" and self.history:
            self.cleanup = None
            self.work.execute("PRAGMA query_only=OFF")
            try:
                self.work.execute("ROLLBACK TO step")
                self.work.execute("RELEASE step")
            finally:
                self.work.execute("PRAGMA query_only=ON")
            for uid, old in self.history.pop().items():
                if old is None:
                    self.changes.pop(uid, None)
                else:
                    self.changes[uid] = old
            self.refresh()
        elif action in ("edit", "delete"):
            self.apply(req, pending)
        if req.get("group") not in self.catalog.groups:
            req["group"] = ""
        result = self.catalog.page(req)
        result.update(dirty=self.cleanup["total"] if self.cleanup else len(self.changes),
                      cleanup=bool(self.cleanup), undo=len(self.history), group=req.get("group", ""))
        if self.cleanup and "repair" in self.cleanup:
            result["repairPending"] = self.cleanup
        return result


def send(data):
    print(json.dumps(data), flush=True)


def session(path, settings=None):
    os.umask(0o077)
    config = runpy.run_path(str(Path(__file__).with_name("diagnostics.py")))
    settings = settings or {}
    minutes = settings.get("minutes", 30)
    source_id = identity(path)
    with working_copy(path, lambda: config["service_status"]()["state"],
                      allow_service=not settings.get("custom")) as work:
        if source_id != identity(path):
            raise SourceChanged
        editor = Editor(work, path.parent.parent, None if settings.get("custom") else source_id)
        if settings and not settings.get("custom"):
            catalog = editor.catalog
            roots = {item["root"] or item["path"] for item in catalog.items.values()}
            catalog.remembered = remembered_disks(config["settings_path"]().with_name("mounts.json"),
                                                  catalog.active, roots)
        send(dict(editor.handle(settings), custom=settings.get("custom", ""), minutes=minutes, source=editor.source_id))
        while select.select([sys.stdin], [], [], minutes * 60)[0]:
            line = sys.stdin.readline(8 * 1024 * 1024)
            if not line:
                return
            try:
                if not line.endswith("\n") and len(line) == 8 * 1024 * 1024:
                    while line and not line.endswith("\n"):
                        line = sys.stdin.readline(65536)
                    raise ValueError("tooMany")
                request = json.loads(line)
                validate_request(request)
                if request.get("action") == "prepareUpload" and editor.source_id:
                    try:
                        if identity(path) != editor.source_id:
                            send({"rejected":"stale"})
                            continue
                    except OSError:
                        send({"rejected":"sourceUnavailable"})
                        continue
                if request.get("minutes") in config["OPTIONS"]["minutes"]:
                    minutes = request["minutes"]
                if request.get("action") == "extend":
                    send({"extended": True})
                else:
                    send(editor.handle(request))
            except (ValueError, RecursionError, TypeError, KeyError, OverflowError) as exc:
                if exc.args and exc.args[0] == "unsafeDisk":
                    send({"rejected": "unsafeDisk", "state": exc.args[1], "reason": exc.args[2]})
                else:
                    send({"rejected": str(exc) if str(exc) in ("invalidField", "protected", "tooMany",
                          "orphanConflict", "repairConflict", "separateCleanup", "storageChanged") else "failedEdit"})
            except sqlite3.Error as exc:
                diagnostic(exc)
                send({"rejected": "failedEdit"})
        send({"error": "expired"})


if __name__ == "__main__":
    config = runpy.run_path(str(Path(__file__).with_name("diagnostics.py")))
    try:
        settings = config["preferences"]()
        session(Path(settings["custom"]) if settings["custom"] else config["database_path"]()[0], settings)
    except TimeoutError:
        send({"error": "timeout"})
    except SourceChanged:
        send({"error": "unstable"})
    except (OSError, sqlite3.Error) as exc:
        diagnostic(exc)
        send({"error": "sqlite"})
