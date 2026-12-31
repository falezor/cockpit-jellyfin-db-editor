import io
import json
import os
import shutil
from pathlib import Path
import runpy
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch, Mock


if os.name != "posix":
    raise unittest.SkipTest("Cockpit administrative actions require Linux")
import pwd
admin = runpy.run_path(str(Path(__file__).resolve().parents[1] / "cockpit/admin.py"))


class AdminTest(unittest.TestCase):
    def test_live_session_transfer_includes_wal(self):
        lib = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'cockpit/library.py'))
        self.assertTrue(Path(str(self.source) + '-wal').stat().st_size)
        actor = pwd.getpwuid(os.getuid())
        errors = []
        def run(data):
            try:
                admin['send_session_copy'](actor.pw_name, data['snapshot'], data['source'], actor)
            except Exception as exc:
                errors.append(exc)
        def request(data):
            thread = threading.Thread(target=run, args=(data,), daemon=True)
            thread.start()
            self.addCleanup(thread.join, 2)
        def export(out, account):
            admin['export_snapshot'](self.source, lambda: 'active', out)
            out.flush()
        original = lib['snapshot']
        def denied(path, work):
            if path == self.source:
                raise sqlite3.OperationalError('attempt to write a readonly database')
            original(path, work)
        with patch.dict(admin['DIAG'], database_path=lambda: (self.source, 'default')), \
                patch.dict(admin['send_session_copy'].__globals__, export_to=export), \
                patch.dict(lib['snapshot'].__globals__, snapshot=denied, send=request, peer_uid=lambda c:0):
            with lib['working_copy'](self.source, lambda:'active', allow_service=True) as db:
                self.assertEqual(db.execute('SELECT Name FROM BaseItems').fetchone(), ('Demo',))
                db.execute('PRAGMA query_only=OFF')
                db.execute("UPDATE BaseItems SET Name='private'")
                db.commit()
            self.assertEqual(self.live.execute('SELECT Name FROM BaseItems').fetchone(), ('Demo',))
            self.assertFalse(errors)
            with self.assertRaises(lib['SourceChanged']):
                with lib['working_copy'](self.source, lambda:'active', allow_service=False):
                    self.fail('custom paths cannot ask for service access')

    def test_session_copy_rejects_stale_source(self):
        with patch.dict(admin['DIAG'], database_path=lambda: (self.source, 'default')):
            with self.assertRaises(RuntimeError):
                admin['send_session_copy']('test', '0'*64, '0:0', None)

    def test_session_copy_rejects_unprivileged_sender(self):
        import socket
        lib = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'cockpit/library.py'))
        def connect(data):
            with socket.socket(socket.AF_UNIX) as conn:
                conn.connect(chr(0) + 'jf-copy-' + data['snapshot'])
        with patch.dict(lib['snapshot'].__globals__, send=connect, peer_uid=lambda c:1000):
            with self.assertRaises(PermissionError):
                with lib['service_copy'](self.source):
                    self.fail('unexpected sender')

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.source = self.folder / "jellyfin.db"
        self.live = sqlite3.connect(self.source)
        self.addCleanup(self.live.close)
        self.live.execute("PRAGMA journal_mode=WAL")
        self.live.execute("CREATE TABLE BaseItems(Id, Type, Name, Path)")
        self.live.execute("INSERT INTO BaseItems VALUES (1,'Movie','Demo','/file')")
        self.live.commit()

    def test_import_process_drops_root(self):
        account = Mock(pw_uid=65534, pw_gid=65534)
        with patch("os.geteuid", return_value=0), patch("pwd.getpwnam", return_value=account), \
             patch("subprocess.run", return_value=Mock(returncode=0)) as run:
            admin["validate_import"](self.source)
        opts = run.call_args.kwargs
        self.assertEqual((opts["user"], opts["group"], opts["extra_groups"]), (65534,65534,[]))
        self.assertEqual(opts["stdin"].mode, "rb")
        self.assertNotIn(str(self.source), run.call_args.args[0])

    def test_admin_json_shape(self):
        for plan in ([], {"source":[]}, {"source":"1:2","changes":[[]]},
                     {"source":"1:2","changes":[{"before":123,"remove":True}]}):
            with self.assertRaises(ValueError):
                admin["parse_plan"](json.dumps(plan).encode())

    def test_private_diagnostic(self):
        with patch("syslog.syslog") as write:
            error = admin["DIAG"]["diagnostic"](OSError(13, "private-data"))
        self.assertEqual(error, "Operation failed")
        self.assertNotIn("private-data", str(write.call_args))
        self.assertIn("errno=13", str(write.call_args))

    def test_history_migration_and_cursor(self):
        old = [{"n": i} for i in reversed(range(100))]
        legacy = self.folder / ".history.json"
        legacy.write_text(json.dumps(old))
        page = admin["history_page"](self.folder)
        self.assertEqual(page["history"], old[:50])
        admin["remember"](self.folder, {"n": 100})
        second = admin["history_page"](self.folder, page["cursor"])
        self.assertEqual(second, {"history": old[50:], "cursor": None})
        self.assertEqual(admin["history_page"](self.folder)["history"][0]["n"], 100)
        self.assertEqual(json.loads(legacy.read_text()), old)

    def test_history_reuses_space(self):
        cap = 256 * 1024
        with patch.dict(admin["open_history"].__globals__, HISTORY_BYTES=cap):
            db = admin["open_history"](self.folder)
            self.addCleanup(db.close)
            with db:
                for n in range(1500):
                    admin["append_history"](db, {"n": n, "reason": "x"*410})
            self.assertLessEqual((self.folder / ".history.sqlite3").stat().st_size, cap)
            self.assertLess(db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 1500)
            self.assertEqual(admin["history_page"](self.folder)["history"][0]["n"], 1499)

    def test_account_preferences(self):
        prefs = admin["DIAG"]["preferences"]
        path = self.folder / "user1/settings.json"
        with patch.dict(prefs.__globals__, settings_path=lambda: path):
            saved = prefs(dict(limit=25, minutes=60, width=900, backup=False, theme="dark",
                               custom=str(self.source), thumbnails=0))
            self.assertEqual(prefs(), saved)
            self.assertEqual(saved["limit"], 25)
            self.assertEqual(saved["width"], 520)
            self.assertIs(saved["thumbnails"], True)
            self.assertFalse(saved["backup"])
            self.assertEqual(path.stat().st_mode & 0o077, 0)
            with self.assertRaises(ValueError):
                prefs({"custom": "../bad.db"})
            self.assertEqual(prefs(), saved)
            path = self.folder / "user2/settings.json"
            self.assertEqual(prefs()["theme"], "auto")
            self.assertTrue(prefs()["backup"])
            self.assertFalse(path.exists())

    def verify(self, state):
        stream = io.BytesIO()
        admin["export_snapshot"](self.source, lambda: state, stream)
        target = self.folder / "verified.db"
        target.write_bytes(stream.getvalue())
        db = sqlite3.connect(target.as_uri() + "?immutable=1", uri=True)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT Name FROM BaseItems").fetchone(), ("Demo",))
        self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))

    def test_backup_active(self):
        self.assertTrue(Path(str(self.source) + "-wal").exists())
        self.verify("active")
        self.live.execute("INSERT INTO BaseItems VALUES (2,'Movie','After','/file2')")
        self.live.commit()

    def test_backup_stopped(self):
        self.live.close()
        before = self.source.read_bytes()
        self.verify("inactive")
        self.assertEqual(before, self.source.read_bytes())
        self.assertFalse(Path(str(self.source) + "-wal").exists())

    def test_limited_access(self):
        with patch("os.geteuid", return_value=1000), patch("subprocess.run") as run:
            for action in ("start", "stop", "backup", "list", "restore", "deleteBackup", "upload",
                           "status", "history", "compare", "importBackup", "downloadBackup", "retention"):
                with self.assertRaises(PermissionError):
                    admin["perform"](action)
            run.assert_not_called()

    def test_stage_skips_shared_parent_and_checks_ancestors(self):
        unsafe = self.folder / "shared"
        unsafe.mkdir()
        unsafe.chmod(0o770)
        nested = unsafe / "data"
        nested.mkdir()
        stage = admin["restore_stage"](nested / "jellyfin.db", nested)
        self.assertEqual(stage.parent, self.folder)
        self.assertEqual(stage.stat().st_mode & 0o777, 0o700)

    def test_untrusted_sqlite_workspace_aborts_before_stop(self):
        self.prepare_restore()
        self.folder.chmod(0o770)
        with patch.dict(admin["restore_stage"].__globals__,
                        mount_id=lambda p: 1 if p == self.folder else 2):
            with self.assertRaisesRegex(PermissionError, "protected staging"):
                self.simulate()
        self.assertEqual(self.events, [])
        self.assertEqual(self.source.read_bytes(), self.original)

    def separate_storage(self):
        # Use a second mount when available. Model a Jellyfin-owned mount
        # root by excluding its ancestors from the trusted workspace list.
        shm = Path("/dev/shm")
        base = shm if (os.access(shm, os.W_OK) and
                       shutil.disk_usage(shm).free > 65 * 1024**2) else self.folder
        tmp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(tmp.cleanup)
        data = Path(tmp.name)
        data.chmod(0o770)
        self.source = Path(shutil.move(self.source, data / "jellyfin.db"))
        overrides = dict(trusted_stage_parent=lambda p: p == self.folder)
        if admin["mount_id"](data) == admin["mount_id"](self.folder):
            overrides["mount_id"] = lambda p: 1 if p == data else 2
        patcher = patch.dict(admin["restore_stage"].__globals__, **overrides)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_automatic_private_restore(self):
        self.prepare_restore()
        self.separate_storage()
        result = self.simulate()
        self.assertEqual(result["restored"], self.name)
        self.assertEqual(self.events, ["stop", "start"])
        self.assertEqual(self.source.stat().st_mode & 0o777, 0o640)
        self.assertEqual(self.source.parent.stat().st_mode & 0o777, 0o770)
        self.assertFalse(list(self.source.parent.glob(".jf-restore-*")))
        self.assertFalse(list(self.folder.glob(".jf-sqlite-*")))

    def test_private_stage_space_checked_before_stop(self):
        self.prepare_restore()
        self.separate_storage()
        usage = shutil.disk_usage
        with patch("shutil.disk_usage", side_effect=lambda p:
                   Mock(free=0) if p == self.folder else usage(p)):
            with self.assertRaisesRegex(OSError, "temporary SQLite"):
                self.simulate()
        self.assertEqual(self.events, [])
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_automatic_private_upload_and_rollback(self):
        self.prepare_upload()
        self.separate_storage()
        original = self.source.read_bytes()
        result = self.simulate(plan=dict(self.plan(), keepBackup=False), fail_start=True)
        self.assertTrue(result["rolledBack"])
        self.assertEqual(self.source.read_bytes(), original)
        self.assertFalse(list(self.source.parent.glob(".jf-restore-*")))
        self.assertEqual(self.simulate(plan=self.plan())["uploaded"], 1)
        self.assertTrue(self.safe.exists())

    def test_private_stage_tracks_directory_identity(self):
        self.prepare_restore()
        stage = admin["PrivateStage"](self.source, self.folder, 1)
        with stage.stack:
            path = self.folder / stage.name
            self.assertEqual(path.stat().st_mode & 0o777, 0o700)
            path.rename(self.folder / "moved")
            path.mkdir()
            with self.assertRaises(admin["Conflict"]):
                stage.publish_copy(self.chosen)
        self.assertTrue(path.is_dir())
        self.assertFalse(list(path.iterdir()))

    def prepare_restore(self):
        self.live.close()
        self.name = "jellyfin-20261222T123456123456Z.db"
        self.chosen = self.folder / self.name
        self.safe = self.folder / "jellyfin-20261222T123456654321Z.db"
        shutil.copyfile(self.source, self.chosen)
        with sqlite3.connect(self.chosen) as db:
            db.execute("PRAGMA journal_mode=DELETE")
            db.execute("UPDATE BaseItems SET Name='Old'")
        db.close()
        self.chosen.chmod(0o600)
        self.source.chmod(0o640)
        self.original = self.source.read_bytes()
        self.events = []

    def simulate(self, running=True, fail_start=False, fail_backup=False, plan=None):
        status = "active" if running else "inactive"
        def control(action):
            nonlocal status
            self.events.append(action)
            status = "active" if action == "start" else "inactive"
            if fail_start and action == "start" and self.events.count("start") == 1:
                Path(str(self.source) + "-wal").write_bytes(b"failed startup")
                raise RuntimeError("start failed")
        def backup(*args):
            self.assertEqual(status, "inactive")
            self.assertTrue(args[3])
            self.events.append("backup")
            if fail_backup:
                raise OSError("disk full")
            shutil.copyfile(self.source, self.safe)
            return {"path": str(self.safe)}
        def export(out, account):
            out.write(self.source.read_bytes())
        restore = admin["tracked_restore"]
        with patch.dict(restore.__globals__, control=control, state=lambda:status, save_backup=backup, export_to=export), \
                patch.dict(admin["DIAG"], database_path=lambda:(self.source,None)), patch("time.sleep"):
            return restore(self.folder, self.name, None, running, "test", plan)

    def plan(self, delete=False):
        lib = admin["LIB"]
        with lib["working_copy"](self.source, lambda: "inactive") as work:
            handle = lib["Editor"](work, self.folder, lib["identity"](self.source)).handle
            if delete:
                handle({"action":"preview", "ids":["a"]})
                handle({"action":"delete", "count":1})
            else:
                handle({"action":"edit", "uid":"a", "fields":{"Name":"Changed"}})
            raw = json.dumps(handle({"action":"prepareUpload"})["uploadPlan"])
            return admin["parse_plan"](raw)

    def write(self, sql):
        with sqlite3.connect(self.source) as db:
            db.execute(sql)
        db.close()

    def prepare_upload(self):
        self.prepare_restore()
        self.write("UPDATE BaseItems SET Id='a'")
        self.write("ALTER TABLE BaseItems ADD COLUMN ParentId TEXT")

    def test_repair_undo_and_upload(self):
        self.prepare_upload()
        for key in admin["LIB"]["REPAIR"]["SYSTEM_ROW"]:
            if key.startswith("Is"):
                self.write(f"ALTER TABLE BaseItems ADD COLUMN {key} INTEGER")
        self.write("CREATE UNIQUE INDEX ids ON BaseItems(Id)")
        self.write("CREATE TABLE UserData(ItemId REFERENCES BaseItems(Id),UserId,CustomDataKey,RetentionDate)")
        self.write("INSERT INTO UserData VALUES ('a','u','k',NULL),('gone','u','m',NULL)")
        lib = admin["LIB"]
        with lib["working_copy"](self.source, lambda: "inactive") as work:
            handle = lib["Editor"](work, self.folder, lib["identity"](self.source)).handle
            report = handle(dict(action="repairScan"))["repairReport"]
            plan = dict(mode="purge", placeholder=True, total=2, digest=report["digest"])
            request = dict(action="repairApply", plan=plan)
            self.assertEqual(handle(request)["dirty"], 2)
            self.assertEqual(handle(dict(action="compare"))["repairReview"]["remaining"], 0)
            self.assertEqual(handle(dict(action="undo"))["dirty"], 0)
            handle(request)
            raw = handle(dict(action="prepareUpload"))["uploadPlan"]
            raw["keepBackup"] = False
            upload = admin["parse_plan"](json.dumps(raw))
        self.assertTrue(upload["keepBackup"])
        self.assertEqual(self.simulate(plan=upload)["uploaded"], 2)
        self.assertIn("backup", self.events)
        with sqlite3.connect(self.source) as db:
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("SELECT ItemId FROM UserData").fetchall(), [("a",)])
            self.assertEqual(lib["REPAIR"]["inspect_repair"](db)["state"], "present")
        db.close()

    def cleanup_plan(self):
        self.prepare_upload()
        self.write("CREATE TABLE BaseItemLinks(ItemId TEXT)")
        self.write("INSERT INTO BaseItemLinks VALUES ('a'),('gone')")
        lib = admin["LIB"]
        with lib["working_copy"](self.source, lambda: "inactive") as work:
            handle = lib["Editor"](work, self.folder, lib["identity"](self.source)).handle
            report = handle(dict(action="orphans"))["orphans"]
            handle(dict(action="clean", digest=report["digest"]))
            return admin["parse_plan"](json.dumps(handle(dict(action="prepareUpload"))["uploadPlan"]))

    def test_upload_cleanup(self):
        plan = self.cleanup_plan()
        self.assertEqual(self.simulate(plan=plan)["uploaded"],1)
        with sqlite3.connect(self.source) as db:
            self.assertEqual(db.execute("SELECT * FROM BaseItemLinks").fetchall(),[("a",)])
        db.close()

    def test_cleanup_conflict_same_count(self):
        plan = self.cleanup_plan()
        self.write("UPDATE BaseItemLinks SET ItemId='other' WHERE ItemId='gone'")
        self.assertTrue(self.simulate(plan=plan)["conflict"])
        with sqlite3.connect(self.source) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM BaseItemLinks").fetchone()[0],2)
        db.close()

    def test_storage_conflict_blocks_admin_delete(self):
        self.prepare_upload()
        plan = self.plan(delete=True)
        del plan["storage"]
        with self.assertRaises(ValueError):
            admin["parse_plan"](json.dumps(plan))
        plan["storage"] = "0"*64
        self.assertTrue(self.simulate(plan=plan)["conflict"])

    def test_upload_preserves_new_data_and_blocks_second_admin(self):
        self.prepare_upload()
        plan = self.plan()
        self.write("INSERT INTO BaseItems VALUES ('b','Movie','Other','/b',NULL)")
        result = self.simulate(plan=plan)
        self.assertEqual(result["uploaded"], 1)
        self.assertEqual(self.events, ["stop","backup","start"])
        self.assertTrue(self.simulate(plan=plan)["conflict"])
        self.assertEqual(self.events, ["stop","backup","start"])
        for path, expected in ((self.source, "Changed"), (self.safe, "Demo")):
            db = sqlite3.connect(path)
            self.assertEqual(dict(db.execute("SELECT Id,Name FROM BaseItems")), {"a": expected,"b":"Other"})
            db.close()

    def test_upload_conflict_no_overwrite(self):
        self.prepare_upload()
        plan = self.plan()
        self.write("UPDATE BaseItems SET Name='Jellyfin'")
        before = self.source.read_bytes()
        self.assertTrue(self.simulate(plan=plan)["conflict"])
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(self.events, ["stop","backup","start"])

    def test_file_returns_before_switch(self):
        self.prepare_upload()
        film = self.folder/"movie.mkv"
        with sqlite3.connect(self.source) as db:
            db.execute("UPDATE BaseItems SET Path=?",(str(film),))
        db.close()
        plan = self.plan(delete=True)
        before = self.source.read_bytes()
        def apply(path, plan):
            check = admin["apply_plan"](path, plan)
            film.touch()
            return check
        with patch.dict(admin["restore"].__globals__, apply_plan=apply):
            self.assertTrue(self.simulate(plan=plan)["conflict"])
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(self.events, ["stop","backup","start"])

    def test_delete_stable_storage(self):
        self.prepare_upload()
        result = self.simulate(plan=self.plan(delete=True))
        self.assertEqual(result["uploaded"], 1)
        with sqlite3.connect(self.source) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM BaseItems").fetchone()[0],0)
        db.close()

    def test_upload_new_child_blocks_delete(self):
        self.prepare_upload()
        plan = self.plan(delete=True)
        self.write("INSERT INTO BaseItems VALUES ('b','Episode','Other','/b','a')")
        self.assertTrue(self.simulate(running=False, plan=plan)["conflict"])
        self.assertEqual(self.events, ["backup"])

    def test_upload_rollback_and_field_whitelist(self):
        self.prepare_upload()
        plan = self.plan()
        before = self.source.read_bytes()
        self.assertTrue(self.simulate(fail_start=True, plan=plan)["rolledBack"])
        self.assertEqual(before, self.source.read_bytes())
        plan["changes"][0]["fields"] = {"Path": "/new"}
        with self.assertRaises(ValueError):
            admin["parse_plan"](json.dumps(plan))

    def test_restore_active_and_stopped(self):
        self.prepare_restore()
        self.assertEqual(self.simulate()["restored"], self.name)
        self.assertEqual(self.events, ["stop","start"])
        self.assertFalse(self.safe.exists())
        self.assertEqual(self.source.stat().st_mode & 0o777, 0o640)
        with sqlite3.connect(self.source) as db:
            self.assertEqual(db.execute("SELECT Name FROM BaseItems").fetchone()[0], "Old")
            self.assertEqual(db.execute("PRAGMA journal_mode").fetchone()[0], "wal")
        db.close()
        self.events.clear()
        self.assertEqual(self.simulate(False)["state"], "inactive")
        self.assertEqual(self.events, [])
        self.assertEqual(len(admin["history_page"](self.folder)["history"]), 2)

    def test_database_replaced_while_stopping(self):
        self.prepare_restore()
        replacement = self.folder / "other.db"
        shutil.copyfile(self.source, replacement)
        expected = replacement.stat().st_ino
        save_status = admin["record_status"]
        def replace_on_stop(directory, data):
            save_status(directory, data)
            if data["phase"] == "stoppingService":
                os.replace(replacement, self.source)
        with patch.dict(admin["tracked_restore"].__globals__, record_status=replace_on_stop):
            result = self.simulate()
        self.assertTrue(result["conflict"])
        self.assertEqual(self.source.stat().st_ino, expected)
        self.assertEqual(self.events, ["stop", "start"])

    def test_last_moment_external_change(self):
        self.prepare_restore()
        save_status = admin["record_status"]
        def update_at_switch(directory, data):
            save_status(directory, data)
            if data["phase"] == "replacing":
                self.write("UPDATE BaseItems SET Name='External'")
        with patch.dict(admin["tracked_restore"].__globals__, record_status=update_at_switch):
            result = self.simulate()
        self.assertTrue(result["conflict"])
        self.assertFalse(result["rolledBack"])
        with sqlite3.connect(self.source) as db:
            self.assertEqual(db.execute("SELECT Name FROM BaseItems").fetchone()[0], "External")
        db.close()
        self.assertEqual(self.events, ["stop", "start"])

    def test_rollback_after_start_failure(self):
        self.prepare_restore()
        result = self.simulate(fail_start=True)
        self.assertTrue(result["rolledBack"])
        self.assertEqual(self.events, ["stop","start","stop","start"])
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertFalse(Path(str(self.source) + "-wal").exists())

    def test_bad_backup_and_path(self):
        self.prepare_restore()
        self.assertEqual(admin["backup_list"](self.folder)[0]["name"], self.name)
        with self.assertRaises(ValueError):
            admin["checked_backup"](self.folder, "../" + self.name)
        self.chosen.write_bytes(b"not sqlite")
        with self.assertRaises(sqlite3.DatabaseError):
            self.simulate()
        self.assertEqual(self.events, [])
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_jfbackup_exchange(self):
        self.prepare_restore()
        output = io.BytesIO()
        admin["download_backup"](self.folder,self.name,output,portable=True)
        data = output.getvalue()
        self.assertEqual(data[:10], b'JFBACKUP\x01\x02')
        self.assertEqual(data[64:],self.chosen.read_bytes())
        for bad in (data[:32]+bytes(32)+data[64:],data[:-1],data[64:]):
            with self.assertRaises(ValueError):
                admin["import_backup"](self.folder,"test",len(bad),io.BytesIO(bad),io.BytesIO(),True)
        self.assertEqual(list(self.folder.glob("*-imported.db")),[])
        result = admin["import_backup"](self.folder,"test",len(data),io.BytesIO(data),io.BytesIO(),True)
        self.assertEqual(result["origin"],"cockpit")
        self.assertEqual(Path(result["path"]).read_bytes(),data[64:])

    def test_import_export_binary_round_trip(self):
        self.prepare_restore()
        with sqlite3.connect(self.chosen) as db:
            db.execute("CREATE TABLE TestData(data)")
            db.execute("INSERT INTO TestData VALUES(randomblob(2200000))")
        db.close()
        data = self.chosen.read_bytes()
        requests = io.BytesIO()
        result = admin["import_backup"](self.folder,"test",len(data),io.BytesIO(data),requests)
        self.assertEqual(requests.getvalue(), b">>>")
        saved = Path(result["path"])
        self.assertEqual(saved.stat().st_mode & 0o077,0)
        self.assertTrue(saved.name.endswith("-imported.db"))
        output = io.BytesIO()
        admin["download_backup"](self.folder,saved.name,output)
        self.assertEqual(output.getvalue(), data)
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertEqual(list(self.folder.glob(".partial-*")), [])

    def test_reject_invalid_backups_and_cancelled_import(self):
        self.prepare_restore()
        data = self.chosen.read_bytes()
        unrelated = self.folder/"other.db"
        with sqlite3.connect(unrelated) as db:
            db.execute("CREATE TABLE Wrong(Id)")
        db.close()
        wrong = unrelated.read_bytes()
        for size, payload in [(0,b""),(512,b"x"*512),(len(data),data[:-16]),(len(data),data+b"x"),
                              (len(data)+512,data+bytes(512)),(len(wrong),wrong)]:
            with self.assertRaises((ValueError, sqlite3.Error)):
                admin["import_backup"](self.folder,"test",size,io.BytesIO(payload),io.BytesIO())
        with patch("shutil.disk_usage",return_value=Mock(free=0)):
            with self.assertRaisesRegex(ValueError, "free space"):
                admin["import_backup"](self.folder,"test",len(data),io.BytesIO(data),io.BytesIO())
        self.assertEqual(list(self.folder.glob(".partial-*")), [])
        self.assertEqual(list(self.folder.glob("*-imported.db")), [])
        with self.assertRaises(ValueError):
            admin["download_backup"](self.folder,"../"+self.name,io.BytesIO())
        self.assertEqual(self.source.read_bytes(),self.original)

    def test_imported_restore_is_explicit(self):
        self.prepare_restore()
        data = self.chosen.read_bytes()
        path = admin["import_backup"](self.folder,"test",len(data),io.BytesIO(data),io.BytesIO())["path"]
        self.name = Path(path).name
        self.assertEqual(self.source.read_bytes(),self.original)
        self.assertEqual(self.simulate()["restored"],self.name)

    def extra_backup(self, n, kind):
        path = self.folder / f"jellyfin-20261222T{n:012d}Z-{kind}.db"
        shutil.copyfile(self.chosen, path)
        path.chmod(0o600)
        return path

    def test_retention_revision_limit_and_exclusions(self):
        self.prepare_restore()
        automatic = [self.extra_backup(i,"upload" if i%2 else "safety") for i in range(13)]
        others = [self.chosen,self.extra_backup(15,"manual"),self.extra_backup(16,"imported")]
        view = lambda: admin["archive_view"](self.folder)
        save = admin["save_retention"]
        initial = view()
        self.assertEqual(initial["keep"],10)
        for limit in (-1,11,True):
            with self.assertRaises(ValueError):
                save(self.folder,limit,initial["revision"])
        self.assertEqual(save(self.folder,0,initial["revision"])["removed"],0)
        self.assertEqual(view()["keep"],0)
        with self.assertRaisesRegex(ValueError,"changed"):
            save(self.folder,1,initial["revision"])
        old = view()
        others.append(self.extra_backup(17,"manual"))
        with self.assertRaisesRegex(ValueError,"changed"):
            save(self.folder,1,old["revision"])
        self.assertEqual(save(self.folder,2,view()["revision"])["removed"],11)
        self.assertEqual([p for p in automatic if p.exists()],automatic[-2:])
        self.assertTrue(all(p.exists() for p in others))
        self.assertEqual(view()["keep"],2)
        (self.folder/".retention.json").write_text("bad")
        self.assertEqual(view()["keep"],0)

    def test_only_successful_upload_with_backup_rotates(self):
        self.prepare_upload()
        automatic = [self.extra_backup(i,"upload") for i in range(12)]
        plan = self.plan()
        self.assertTrue(self.simulate(plan=plan,fail_start=True)["rolledBack"])
        self.assertTrue(all(p.exists() for p in automatic))
        self.safe = self.folder / "jellyfin-20261222T000000000000Z-upload.db"
        result = self.simulate(plan=self.plan())
        self.assertEqual(result["retention"]["removed"],2)
        self.assertTrue(self.safe.exists())
        self.assertEqual(sum(p.exists() for p in automatic),10)

    def test_backup_labels_and_delete(self):
        self.prepare_restore()
        manual = self.folder / self.name.replace(".db", "-manual.db")
        safety = self.folder / self.name.replace(".db", "-safety.db")
        for path in (manual, safety):
            shutil.copyfile(self.chosen, path)
            path.chmod(0o600)
        rows = admin["backup_list"](self.folder)
        self.assertEqual({r["kind"] for r in rows}, {"manual", "safety", "legacy"})
        result = admin["delete_backup"](self.folder, safety.name)
        self.assertEqual(result["deleted"], safety.name)
        self.assertFalse(safety.exists())
        self.assertEqual({r["name"] for r in result["backups"]}, {manual.name, self.name})
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_delete_rejects_non_backup_files(self):
        self.prepare_restore()
        delete = admin["delete_backup"]
        for bad in ("../" + self.name, self.source.name, str(self.chosen)):
            with self.assertRaises(ValueError):
                delete(self.folder, bad)
        self.chosen.unlink()
        self.chosen.symlink_to(self.source)
        with self.assertRaises(PermissionError):
            delete(self.folder, self.name)
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_fail_before_switch(self):
        self.prepare_upload()
        self.original = self.source.read_bytes()
        self.assertTrue(self.simulate(fail_backup=True, plan=self.plan())["aborted"])
        self.assertEqual(self.events, ["stop","backup","start"])
        self.assertEqual(self.source.read_bytes(), self.original)
        with sqlite3.connect(self.chosen) as db:
            db.execute("CREATE TABLE Other(id)")
        db.close()
        self.assertIn("schema", self.simulate()["reason"])
        self.assertEqual(self.source.read_bytes(), self.original)

    def job(self):
        with (self.folder / ".lock").open("a") as lock:
            return admin["read_status"](self.folder, lock)

    def test_second_admin_changes_backups_or_source(self):
        self.prepare_restore()
        action = admin["locked_action"]
        with patch.dict(action.__globals__, BACKUPS=self.folder, current_source=lambda: "1:2"):
            view = action("list", "", "alice", None)
            rev = view["revision"]
            with self.assertRaisesRegex(ValueError, "Database replaced"):
                action("restore", self.name, "alice", [rev, "1:1"])
            self.extra_backup(15, "manual")
            with self.assertRaisesRegex(ValueError, "Backup list changed"):
                action("restore", self.name, "alice", [rev, view["source"]])
            with self.assertRaisesRegex(ValueError, "Backup list changed"):
                action("deleteBackup", self.name, "alice", rev)
            self.assertTrue(self.chosen.exists())
            self.assertEqual(self.source.read_bytes(), self.original)
            fresh = action("list", "", "alice", None)
            action("deleteBackup", self.name, "alice", fresh["revision"])
            self.assertFalse(self.chosen.exists())

    def test_corrupt_status(self):
        (self.folder / ".operation.json").write_text("{")
        self.assertEqual(self.job(), {"phase":"unconfirmed", "running":False})

    def test_no_space_before_service_stop(self):
        self.prepare_restore()
        with patch("shutil.disk_usage") as usage:
            usage.return_value.free = 1
            with self.assertRaisesRegex(OSError, "Insufficient free space"):
                self.simulate()
        self.assertFalse(self.events)
        self.assertEqual(self.job()["phase"], "operationError")
        self.assertEqual(self.source.read_bytes(), self.original)

    @unittest.skipUnless(os.name == "posix", "Linux lock")
    def test_concurrent_admin_and_interrupted_worker(self):
        import fcntl
        perform = admin["perform"]
        with (self.folder / ".lock").open("a") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            self.assertEqual(self.job(), {"phase":"locked", "running":True})
            admin["record_status"](self.folder, {"running": True, "phase":"checkingCopy"})
            self.assertTrue(self.job()["running"])
            with patch.dict(perform.__globals__, BACKUPS=self.folder), patch("os.geteuid",return_value=0), \
                    patch("pathlib.Path.lstat") as info, patch("subprocess.run") as run:
                info.return_value.st_uid = 0
                info.return_value.st_mode = 0o40700
                for action in ("stop", "upload", "restore", "deleteBackup"):
                    self.assertTrue(perform(action)["busy"])
                run.assert_not_called()
        self.assertEqual(self.job()["phase"], "unconfirmed")

    def test_replace_failure_recovers_sidecar_and_service(self):
        self.prepare_restore()
        sidecar = Path(str(self.source) + "-shm")
        sidecar.write_bytes(b"old shared memory")
        replace = os.replace
        def inject(src, dst):
            if Path(src).name == "replacement.db":
                raise OSError("replacement blocked")
            return replace(src, dst)
        with patch("os.replace", side_effect=inject):
            self.assertTrue(self.simulate()["aborted"])
        self.assertEqual(self.events, ["stop", "start"])
        self.assertEqual(sidecar.read_bytes(), b"old shared memory")
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertEqual(self.job()["phase"], "aborted")

    def test_reconnect_sees_result_even_when_output_is_lost(self):
        self.prepare_restore()
        main = admin["main"]
        with patch.dict(main.__globals__, perform=lambda *args: self.simulate()), \
                patch("sys.argv", ["admin.py", "restore-job", "test", self.name]), \
                patch("os.umask"), patch("builtins.print", side_effect=BrokenPipeError):
            with self.assertRaises(BrokenPipeError):
                main()
        self.assertEqual(self.job()["phase"], "completed")
        self.assertFalse(self.job()["running"])
        self.assertIsNone(self.job()["safety"])
        self.assertEqual(self.job()["actor"], "test")

    def test_failed_rollback_retains_original(self):
        self.prepare_restore()
        replace = os.replace
        def inject(src, dst):
            if Path(src).name == "original.db":
                raise OSError("rollback blocked")
            return replace(src, dst)
        with patch("os.replace", side_effect=inject):
            with self.assertRaisesRegex(RuntimeError, "Recovery incomplete"):
                self.simulate(fail_start=True)
        self.assertEqual(self.job()["phase"], "recoveryFailed")
        self.assertEqual(next(self.folder.glob(".jf-restore-*/original.db")).read_bytes(), self.original)
        self.assertFalse(self.safe.exists())

    def test_upload_without_backup(self):
        self.prepare_upload()
        plan = dict(self.plan(), keepBackup=False)
        result = self.simulate(plan=plan)
        self.assertEqual(result["uploaded"], 1)
        self.assertIsNone(result["safety"])
        self.assertEqual(self.events, ["stop", "start"])
        self.assertFalse(self.safe.exists())
        with self.assertRaises(ValueError):
            admin["parse_plan"](json.dumps(dict(plan, keepBackup="false")))

    def test_upload_without_backup_rollback(self):
        self.prepare_upload()
        original = self.source.read_bytes()
        result = self.simulate(plan=dict(self.plan(), keepBackup=False), fail_start=True)
        self.assertTrue(result["rolledBack"])
        self.assertEqual(self.source.read_bytes(), original)
        self.assertFalse(self.safe.exists())

    def test_compare_two_archives(self):
        self.prepare_restore()
        shutil.copyfile(self.source, self.safe)
        self.safe.chmod(0o600)
        result = admin["compare_databases"](self.folder, self.name, self.safe.name, None)
        self.assertEqual(result["counts"], dict(added=0, removed=0, modified=1))
        self.assertEqual(result["rows"][0]["fields"]["Name"], ["Old","Demo"])
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_fixed_service_only(self):
        perform = admin["perform"]
        with patch.dict(perform.__globals__, BACKUPS=self.folder), patch("os.geteuid", return_value=0), \
                patch("subprocess.run") as run, patch("pathlib.Path.lstat") as info, \
                patch.dict(admin["DIAG"], service_status=unittest.mock.Mock(
                    side_effect=[{"state":state} for state in ("active","inactive","inactive","active")])):
            info.return_value.st_uid = 0
            info.return_value.st_mode = 0o40700
            self.assertEqual(perform("stop"), {"state":"inactive"})
            self.assertEqual(perform("start"), {"state":"active"})
            with self.assertRaises(PermissionError):
                perform("restart")
            self.assertEqual([x.args[0] for x in run.call_args_list], [
                ["/usr/bin/systemctl", "--no-ask-password", op, "jellyfin.service"] for op in ("stop","start")])
