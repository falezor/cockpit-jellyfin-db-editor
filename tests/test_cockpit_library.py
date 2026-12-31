import os
import runpy
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path


library = runpy.run_path(str(Path(__file__).resolve().parents[1] / "cockpit/library.py"))


def browse(work, request):
    return library["Catalog"](work, Path("/var/lib/jellyfin")).page(request)


class LibraryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "Jellyfin #1.db"
        self.live = sqlite3.connect(self.path)
        self.addCleanup(self.live.close)
        self.live.execute("PRAGMA journal_mode=WAL")
        self.live.execute("CREATE TABLE BaseItems(Id TEXT PRIMARY KEY, Type TEXT, Name TEXT, Path TEXT)")

    def copy(self):
        work = sqlite3.connect("")
        self.addCleanup(work.close)
        library["snapshot"](self.path, work)
        return work

    def test_page_preferences(self):
        self.live.executemany("INSERT INTO BaseItems VALUES (?, 'Movie', ?, ?)",
                              [(str(i), str(i), "/movie/"+str(i)) for i in range(70)])
        self.live.commit()
        catalog = library["Catalog"](self.copy(), self.path.parent)
        catalog.picture = lambda *args: self.fail("Artwork disabled")
        page = catalog.page(dict(limit=25, thumbnails=False, page=2))
        self.assertEqual(len(page["rows"]), 20)
        self.assertEqual(catalog.page(dict(limit=999, thumbnails=False))["limit"], 50)

    def test_page_cache_and_invalidation(self):
        self.live.executemany("INSERT INTO BaseItems VALUES (?, 'Movie', ?, '')",
                              [(str(i), f"Film {i}") for i in range(70)])
        self.live.commit()
        catalog = library["Catalog"](self.copy(), self.path.parent)
        first = catalog.filtered({"query":"Film"})
        self.assertIs(first, catalog.filtered({"query":"film", "page":1, "offset":20}))
        self.assertEqual(catalog.page({"query":"Film 33"})["total"], 1)
        before = catalog.filtered({})
        catalog.thumbnails["test"] = "old"
        catalog.page({"scan":True, "thumbnails":False})
        self.assertIsNot(before, catalog.filtered({}))
        self.assertFalse(catalog.thumbnails)

    def test_isolation_and_wal(self):
        self.live.execute("INSERT INTO BaseItems VALUES ('1','TV.Series','A','/a')")
        self.live.commit()
        first = self.copy()
        self.live.execute("UPDATE BaseItems SET Name='B'")
        self.live.commit()
        second = self.copy()
        self.assertEqual(browse(first, {})["rows"][0]["name"], "A")
        self.assertEqual(browse(second, {})["rows"][0]["name"], "B")
        with self.assertRaises(sqlite3.OperationalError):
            first.execute("DELETE FROM BaseItems")

    def editor(self):
        self.live.commit()
        return library["Editor"](self.copy(), self.path.parent)

    def test_edit_diff_undo_and_isolation(self):
        self.live.execute("INSERT INTO BaseItems VALUES ('m','Movie','A','/a')")
        edit = self.editor().handle
        other = self.editor().handle
        for name in ("B", "C"):
            result = edit(dict(action="edit", uid="m", fields={"Name": name}))
            self.assertEqual(result["dirty"], 1)
            self.assertEqual(edit(dict(action="compare"))["diff"][0]["fields"]["Name"], ("A", name))
        self.assertEqual(other({})["rows"][0]["name"], "A")
        self.assertEqual(edit(dict(action="undo"))["rows"][0]["name"], "B")
        self.assertEqual(edit(dict(action="edit", uid="m", fields={"Name": "A"}))["dirty"], 0)
        self.assertEqual(self.live.execute("SELECT Name FROM BaseItems").fetchone()[0], "A")

    def test_protected_and_invalid_edits(self):
        self.live.executemany("INSERT INTO BaseItems VALUES (?,?,?,?)", [
            ("m", "Movie", "Good", "/a"), ("v", "UserView", "TV", "/b")])
        edit = self.editor().handle
        for request in [dict(action="edit", uid="v", fields={"Name": "No"}),
                        dict(action="edit", uid="m", fields={"Name": "  "}),
                        dict(action="edit", uid="m", fields={"Path": "/new"}),
                        dict(action="preview", ids=["m","v"]), dict(action="delete", count=1)]:
            with self.assertRaises(ValueError):
                edit(request)
        self.assertEqual(edit({})["dirty"], 0)
        with self.assertRaises(ValueError):
            library["Editor"](self.live, self.path.parent)

    def test_delete_undo_and_protected_child(self):
        self.live.execute("ALTER TABLE BaseItems ADD COLUMN ParentId REFERENCES BaseItems(Id) ON DELETE CASCADE")
        self.live.executemany("INSERT INTO BaseItems VALUES (?,?,?,?,?)", [
            ("s","Series","Series","/s",None), ("e","Episode","Episode","/e","s"),
            ("p","Movie","Movie","/p",None), ("v","UserView","TV",None,"p")])
        edit = self.editor().handle
        with self.assertRaises(ValueError):
            edit(dict(action="preview", ids=["p"]))
        edit(dict(action="edit", uid="e", fields={"Name":"Changed"}))
        self.assertEqual(edit(dict(action="preview", ids=["s"]))["preview"], 2)
        self.assertEqual(edit(dict(action="delete", count=2))["dirty"], 2)
        self.assertEqual(edit(dict(action="undo"))["dirty"], 1)
        self.assertEqual(edit(dict(detail="e"))["detail"]["Name"], "Changed")
        self.assertEqual(edit(dict(action="undo"))["dirty"], 0)

    def test_unavailable_root_blocks_group_and_auto_selection(self):
        root = self.path.parent / "media"
        self.live.execute("ALTER TABLE BaseItems ADD COLUMN TopParentId")
        self.live.execute("ALTER TABLE BaseItems ADD COLUMN SeasonId")
        self.live.executemany("INSERT INTO BaseItems VALUES (?,?,?,?,?,?)", [
            ("r","Folder","Root",str(root),"r",None),
            ("s","Season","Season",None,None,None),
            ("e","Episode","Episode",str(root/"episode"),"r","s")])
        editor = self.editor()
        edit = editor.handle
        selection = edit(dict(action="select"))
        self.assertEqual(selection["selection"], [])
        self.assertEqual(selection["skipped"], 1)
        self.assertEqual(edit(dict(scan=True, problems=True, issue="rootDown"))["total"], 1)
        with self.assertRaisesRegex(ValueError, "rootDown"):
            edit(dict(action="preview",ids=["s"]))
        root.mkdir()
        with self.assertRaisesRegex(ValueError, "emptyRoot"):
            edit(dict(action="preview",ids=["s"]))
        marker = root/"present"
        marker.touch()
        self.assertEqual(edit(dict(action="select"))["selection"], ["e"])
        self.assertEqual(edit(dict(action="preview",ids=["s"]))["preview"], 2)
        marker.unlink()
        with self.assertRaisesRegex(ValueError, "emptyRoot"):
            edit(dict(action="delete",count=2))
        self.assertEqual(edit({})["dirty"], 0)

    def test_mount_change_and_unknown_block_upload(self):
        self.live.execute("INSERT INTO BaseItems VALUES ('m','Movie','A','/file')")
        editor = self.editor()
        editor.source_id = "1:2"
        edit = editor.handle
        edit(dict(action="preview",ids=["m"]))
        edit(dict(action="delete",count=1))
        self.assertIn("storage", edit(dict(action="prepareUpload"))["uploadPlan"])
        for result in (({},set()), ({"/":"different"},set()), (editor.catalog.initial,{"/file"})):
            with patch.dict(library["mounts"].__globals__, mounts=lambda:result):
                with self.assertRaisesRegex(ValueError, "unsafeDisk"):
                    edit(dict(action="prepareUpload"))

    def test_orphans_skip_userdata_empty_references_and_undo(self):
        self.live.executescript("""
            INSERT INTO BaseItems VALUES ('m','Movie','A','/file');
            CREATE TABLE UserData(ItemId REFERENCES BaseItems(Id));
            INSERT INTO UserData VALUES ('missing');
            CREATE TABLE BaseItemLinks(ItemId, BaseItemId);
            INSERT INTO BaseItemLinks VALUES ('bad','bad2'), ('m',''), (NULL,'00000000-0000-0000-0000-000000000000');
            CREATE TABLE Images(ImageId, Owner REFERENCES BaseItems(Id));
            INSERT INTO Images VALUES (1,'bad');
        """)
        editor = self.editor()
        edit = editor.handle
        report = edit({"action":"orphans"})["orphans"]
        self.assertEqual(report["tables"], {"BaseItemLinks":1,"Images":1})
        with self.assertRaisesRegex(ValueError, "orphanConflict"):
            edit(dict(action="clean",digest="wrong"))
        edit({"action":"orphans"})
        self.assertEqual(edit(dict(action="clean",digest=report["digest"]))["dirty"], 2)
        self.assertEqual(editor.work.execute("SELECT COUNT(*) FROM UserData").fetchone()[0], 1)
        self.assertEqual(editor.work.execute("SELECT COUNT(*) FROM BaseItemLinks").fetchone()[0], 2)
        self.assertEqual(self.live.execute("SELECT COUNT(*) FROM Images").fetchone()[0], 1)
        with self.assertRaisesRegex(ValueError, "separateCleanup"):
            edit(dict(action="edit",uid="m",fields={"Name":"Changed"}))
        self.assertEqual(edit(dict(action="undo"))["dirty"], 0)
        self.assertEqual(edit({"action":"orphans"})["orphans"], report)

    def test_cleanup_rejects_cascade(self):
        self.live.executescript("""
            CREATE TABLE BaseItemLinks(Id INTEGER PRIMARY KEY, ItemId);
            INSERT INTO BaseItemLinks VALUES (1,'gone');
            CREATE TABLE UserData(LinkId REFERENCES BaseItemLinks(Id) ON DELETE CASCADE);
            INSERT INTO UserData VALUES (1);
        """)
        editor = self.editor()
        digest = editor.handle({"action":"orphans"})["orphans"]["digest"]
        with self.assertRaisesRegex(ValueError,"protected"):
            editor.handle(dict(action="clean",digest=digest))
        self.assertEqual(editor.work.execute("SELECT COUNT(*) FROM UserData").fetchone()[0],1)
        self.assertEqual(editor.work.execute("SELECT COUNT(*) FROM BaseItemLinks").fetchone()[0],1)

    def test_remembered_media_mount(self):
        memory = self.path.parent/"mounts.json"
        read = library["remembered_disks"]
        with patch("subprocess.check_output", return_value=b'{"blockdevices":[{"uuid":"disk","mountpoints":["/mnt/video"]}]}'):
            self.assertEqual(read(memory,{"/":"root","/mnt/video":"disk"},["/mnt/video/lib"]),{})
        with patch("subprocess.check_output", return_value=b'{"blockdevices":[{"uuid":"disk","mountpoints":[null]}]}'):
            self.assertEqual(read(memory,{"/":"root"},[]),{"/mnt/video":"unmounted"})
        with patch("subprocess.check_output", return_value=b'{"blockdevices":[]}'):
            self.assertEqual(read(memory,{"/":"root"},[]),{"/mnt/video":"detached"})
        with patch("subprocess.check_output", side_effect=OSError):
            self.assertEqual(read(memory,{"/":"root"},[]),{"/mnt/video":"offline"})

    def test_reappearing_file_blocks_preparation(self):
        file = self.path.parent/"movie.mkv"
        self.live.execute("INSERT INTO BaseItems VALUES ('m','Movie','Movie',?)",(str(file),))
        editor = self.editor()
        editor.source_id = "1:2"
        edit = editor.handle
        edit(dict(action="preview",ids=["m"]))
        edit(dict(action="delete",count=1))
        file.touch()
        with self.assertRaisesRegex(ValueError, "storageChanged"):
            edit(dict(action="prepareUpload"))

    def test_select_problems_all_pages(self):
        self.live.executemany("INSERT INTO BaseItems VALUES (?,?,?,?)",
                              [(str(i),"Movie","Test","/missing-test") for i in range(75)])
        edit = self.editor().handle
        self.assertEqual(len(edit({"action":"select"})["selection"]),75)
        self.assertEqual(edit({"action":"select","query":"absent"})["selection"],[])

    def test_bad_requests_preserve_copy(self):
        self.live.execute("INSERT INTO BaseItems VALUES ('m','Movie','A','/a')")
        edit = self.editor().handle
        edit(dict(action="edit", uid="m", fields={"Name":"Edited"}))
        for req in (None, [], {"action":[]}, {"detail":[]}, {"group":[]}, {"page":True},
                    {"ids":[{}]}, {"limit":"25"}, {"fields":{"Name":[]}}, {"plan":"x"}):
            with self.assertRaises(ValueError):
                edit(req)
        self.assertEqual(edit(dict(action="sql", sql="SELECT Name FROM BaseItems"))["sqlResult"]["rows"], [["Edited"]])
        self.assertEqual(edit(dict(action="undo"))["dirty"], 0)

    @unittest.skipUnless(os.path.exists('/proc/self/statm'), 'Linux')
    def test_legacy_sql_memory_restored(self):
        import resource
        initial = resource.getrlimit(resource.RLIMIT_AS)
        with self.assertRaises(ValueError):
            with library["query_memory"](object()):
                self.assertGreater(resource.getrlimit(resource.RLIMIT_AS)[0], 0)
                raise ValueError()
        self.assertEqual(resource.getrlimit(resource.RLIMIT_AS), initial)

    def test_sql_read_only_and_script(self):
        self.live.execute("INSERT INTO BaseItems VALUES ('m','Movie','A','/a')")
        edit = self.editor().handle
        edit(dict(action="edit", uid="m", fields={"Name":"O'Brien"}))
        for sql in ("DELETE FROM BaseItems", "PRAGMA query_only=OFF", "ATTACH ':memory:' AS other",
                    "ROLLBACK", "SELECT 1; DELETE FROM BaseItems", "SELECT load_extension('x')"):
            self.assertIn("error", edit(dict(action="sql", sql=sql))["sqlResult"])
        result = edit(dict(action="sql", sql="SELECT Name FROM BaseItems"))["sqlResult"]
        self.assertEqual(result["rows"], [["O'Brien"]])
        self.assertIn("Name='O''Brien'", edit(dict(action="script"))["sqlResult"]["script"])
        self.assertEqual(edit(dict(action="undo"))["dirty"], 0)
        self.assertEqual(self.live.execute("SELECT Name FROM BaseItems").fetchone()[0], "A")

    def test_search_filter_and_pagination(self):
        self.live.executemany("INSERT INTO BaseItems VALUES (?,?,?,?)", [
            ("a", "CollectionFolder", "Movies", "/"),
            ("b", "UserView", "TV", "/"),
            ("c", "PLACEHOLDER", None, None),
            ("d", "Movie", "ŁÓDŹ", "/abc/100%"),
            ("e", "Video", "hidden", "%MetadataPath%/views/test"),
        ] + [(str(i), "TV.Episode", "Episode", "/tv") for i in range(52)])
        self.live.commit()
        work = self.copy()
        self.assertEqual(browse(work, {})["counts"], {"Movie": 1, "Episode": 52})
        self.assertEqual(len(browse(work, {"page": 1, "type": "Episode"})["rows"]), 2)
        for term in ["łódź", "ABC", "%"]:
            self.assertEqual(browse(work, {"query": term})["total"], 1)
        self.assertEqual(browse(work, {"query": "' OR 1=1"})["total"], 0)

    def test_no_creation_of_missing_source(self):
        self.path = self.path.with_name("missing.db")
        with self.assertRaises(sqlite3.OperationalError):
            self.copy()
        self.assertFalse(self.path.exists())

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() != 0, "needs non-root Unix")
    def test_stopped_readonly_directory(self):
        self.live.execute("INSERT INTO BaseItems VALUES ('1','Movie','Test','/a')")
        self.live.commit()
        self.live.close()
        self.path.chmod(0o444)
        self.path.parent.chmod(0o555)
        self.addCleanup(self.path.parent.chmod, 0o700)
        original = self.path.read_bytes()
        copy = library["working_copy"]
        with copy(self.path, lambda: "inactive") as work:
            self.assertEqual(browse(work, {})["rows"][0]["name"], "Test")
            with self.assertRaises(sqlite3.OperationalError):
                work.execute("DELETE FROM BaseItems")
            work.rollback()
            edit = library["Editor"](work, self.path.parent).handle
            self.assertEqual(edit(dict(action="edit", uid="1", fields={"Name":"Edited"}))["dirty"], 1)
            self.assertEqual(edit(dict(action="undo"))["dirty"], 0)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
        for states in (["active"], ["unknown"], ["inactive", "active"]):
            with self.assertRaises(library["SourceChanged"]):
                with copy(self.path, iter(states).__next__):
                    self.fail("unsafe fallback")

    def test_sidecars_block_raw_copy(self):
        for suffix in ("-wal", "-shm", "-journal"):
            path = self.path.with_name("another.db")
            path.touch()
            sidecar = Path(str(path) + suffix)
            sidecar.touch()
            with self.assertRaises(library["SourceChanged"]):
                library["stopped_signature"](path, lambda: "inactive")
            sidecar.unlink()

    def test_collection_group_and_issues(self):
        for field in ("Data", "TopParentId", "SeriesId", "ParentId", "IndexNumber", "ParentIndexNumber"):
            self.live.execute("ALTER TABLE BaseItems ADD COLUMN " + field)
        self.live.executemany("INSERT INTO BaseItems VALUES (?,?,?,?,?,?,?,?,?,?)", [
            ("lib", "CollectionFolder", "Shows", "", '{"PhysicalFolderIds":["ab"]}', "", "", "", None, None),
            ("series", "TV.Series", "Demo", "", "", "A-B", "", "", None, None),
            ("season", "TV.Season", "First", "", "", "A-B", "series", "series", 1, None),
            ("e1", "TV.Episode", "A", str(self.path), "", "A-B", "series", "season", 1, 1),
            ("e2", "TV.Episode", "B", str(self.path), "", "A-B", "series", "season", 1, 1),
        ])
        self.live.commit()
        catalog = library["Catalog"](self.copy(), self.path.parent)
        data = catalog.page({"lib": "lib", "group": "series"})
        self.assertEqual(data["groups"], 1)
        self.assertEqual([r["id"] for r in data["rows"]], ["series", "season", "e1", "e2"])
        issues = catalog.page({"scan": True, "problems": True})
        self.assertEqual(issues["total"], 2)
        self.assertEqual(set(issues["rows"][0]["issues"]), {"dupEpisode", "dupPath"})
        self.assertEqual(catalog.page({"detail": "e1"})["detail"]["Name"], "A")

    def test_path_states(self):
        check = library["check_path"]
        missing = str(self.path.parent / "missing")
        self.assertEqual(check(missing, "", set()), "missing")
        self.assertEqual(check(missing + "/a", missing, set()), "rootDown")
        self.assertEqual(check(missing + "/a", missing, {missing}), "offline")
        self.assertEqual(check(str(self.path), "", set()), "found")
        self.assertEqual(check("%AppDataPath%", "", set()), "virtual")

    def test_artwork(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("requires python3-pil")
        import base64
        import io
        art = self.path.with_suffix(".jpg")
        Image.new("RGB", (800, 1200), "blue").save(art)
        picture = library["thumbnail"]
        self.assertIsNone(picture(art, [art.parent / "other"]))
        for large, limit in ((False, 96), (True, 540)):
            raw = picture(art, [art.parent], large)
            with Image.open(io.BytesIO(base64.b64decode(raw))) as image:
                self.assertEqual(image.height, limit)

    def test_reject_thumbnail_outside_and_fake(self):
        folder = self.path.parent / "authorized"
        folder.mkdir()
        image = folder / "x.png"
        image.write_bytes(b"not an image")
        thumb = library["thumbnail"]
        self.assertIsNone(thumb(image, [folder]))
        link = folder / "external.jpg"
        link.symlink_to(self.path)
        self.assertIsNone(thumb(link, [folder]))

    def test_unreadable_wal(self):
        if not hasattr(os, "geteuid") or os.geteuid() == 0:
            self.skipTest("requires non-root Unix account")
        wal = Path(str(self.path) + "-wal")
        wal.chmod(0)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                self.copy()
        finally:
            wal.chmod(0o600)
