import base64
import hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import importlib.util

spec = importlib.util.spec_from_file_location('updates', Path(__file__).parents[1] / 'cockpit/updates.py')
u = importlib.util.module_from_spec(spec)
spec.loader.exec_module(u)


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.data = b"native package"
        self.sha = hashlib.sha256(self.data).hexdigest()
        self.raw = ("    deb) file='pkg.deb'; expected='" + self.sha + "' ;;\n"
                    "    deb) printf '%s' '" + base64.b64encode(self.data).decode() + "' ;;\n").encode()
        self.digest = hashlib.sha256(self.raw).hexdigest()
        name = "Cockpit-Jellyfin-CLI-Installer-1.0.10.sh"
        self.url = f"https://github.com/{u.REPO}/releases/download/v1.0.10/{name}"
        self.asset = dict(name=name, browser_download_url=self.url, state="uploaded",
                          size=len(self.raw), digest="sha256:" + self.digest)
        self.meta = dict(tag_name="v1.0.10", draft=False, prerelease=False, assets=[self.asset])
        key = Ed25519PrivateKey.generate()
        keys = patch.object(u, "UPDATE_KEYS", (key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex(),))
        keys.start()
        self.addCleanup(keys.stop)
        self.signature = key.sign(u.signature_message("1.0.10", self.asset["name"], self.asset["size"],
                                                      self.asset["digest"][7:]))
        self.manifest = self.folder / "manifest.json"
        self.manifest.write_text('{"version":"1.0.9"}')
        for mock in (patch.object(u, "MANIFEST", self.manifest),
                     patch.object(u, "fetch", side_effect=self.fetch)):
            mock.start()
            self.addCleanup(mock.stop)

    def fetch(self, url, limit):
        return {u.API: json.dumps(self.meta).encode(), self.url: self.raw, self.url + ".sig": self.signature}[url]

    def test_signature_is_bound_to_release_and_asset(self):
        args = ["1.0.10", self.asset["name"], self.asset["size"], self.asset["digest"][7:]]
        u.verify_update(self.signature, *args)
        for i, bad in enumerate(("1.0.11", "wrong", 0, "0" * 64)):
            with self.assertRaises(ValueError):
                u.verify_update(self.signature, *args[:i], bad, *args[i+1:])
        for sig in (b"", self.signature + b"x", bytes(64)):
            with self.assertRaises(ValueError):
                u.verify_update(sig, *args)
        with patch.object(u, "UPDATE_KEYS", ()), self.assertRaises(ValueError):
            u.verify_update(self.signature, *args)

    def test_schedule(self):
        for action in ("auto", "auto"):
            self.assertTrue(u.check(action, self.folder)["available"])
        self.assertEqual(u.fetch.call_count, 1)
        u.check("disable", self.folder)
        with patch.object(u.time, "time", return_value=2000000000):
            self.assertFalse(u.check("auto", self.folder)["enabled"])
            self.assertEqual(u.fetch.call_count, 1)
            u.check("enable", self.folder)
            self.assertEqual(u.fetch.call_count, 2)
            u.check("check", self.folder)
            self.assertEqual(u.fetch.call_count, 3)

    def test_local_build(self):
        self.assertLess(u.version("1.0.2.9"), u.version("1.0.2.23"))
        self.assertLess(u.version("1.0.2.23"), u.version("1.0.3"))
        self.manifest.write_text('{"version":"1.0.9.23"}')
        self.assertTrue(u.check("check", self.folder)["available"])
        self.assertTrue(u.check("auto", self.folder)["available"])
        self.manifest.write_text('{"version":"1.0.10.1"}')
        self.assertFalse(u.check("check", self.folder)["available"])
        with patch.dict(self.meta, tag_name="v1.0.11.1"), self.assertRaises(ValueError):
            u.release()
        with patch.object(u.os, "geteuid", return_value=0), self.assertRaises(ValueError):
            u.install("1.0.11.1", self.digest)
        for bad in ("1.0.2.", "1.0.2.1.1", "1.0.2.23-dev"):
            with self.assertRaises(ValueError):
                u.version(bad)

    def test_reject_untrusted(self):
        for change in (dict(prerelease=True), dict(draft=True), dict(tag_name="v1.1.0-rc1")):
            with patch.dict(self.meta, change), self.assertRaises(ValueError):
                u.release()
        for change in (dict(browser_download_url="https://example.org"), dict(digest=None), dict(size=u.LIMIT+1)):
            with patch.dict(self.asset, change), self.assertRaises(ValueError):
                u.release()
        with patch.object(u, "fetch", side_effect=OSError):
            self.assertTrue(u.check("auto", self.folder)["error"])
        with self.assertRaises(ValueError):
            u.unpack(self.raw.replace(self.sha.encode(), b'0'*64), "deb")

    @patch.object(u, "package_family", return_value="deb")
    @patch.object(u.subprocess, "run")
    def test_install(self, run, family):
        self.manifest.write_text('{"version":"1.0.9.23"}')
        def simulate(args, **kw):
            self.assertEqual(args[:2], ["/usr/bin/dpkg", "--install"])
            self.assertEqual(Path(args[-1]).read_bytes(), self.data)
            self.manifest.write_text('{"version":"1.0.10"}')
        run.side_effect = simulate
        with patch.object(u.os, "geteuid", return_value=1000), self.assertRaises(PermissionError):
            u.install("1.0.10", self.digest)
        with patch.object(u.os, "geteuid", return_value=0):
            with self.assertRaises(ValueError):
                u.install("1.0.10", "0"*64)
            with patch.object(self, "raw", self.raw+b"!"), self.assertRaises(ValueError):
                u.install("1.0.10", self.digest)
            with patch.object(u, 'UPDATE_KEYS', ()), self.assertRaises(ValueError):
                u.install('1.0.10', self.digest)
            run.assert_not_called()
            self.assertEqual(u.install("1.0.10", self.digest), {"installed":"1.0.10"})
            for old in ("1.0.10", "1.0.1"):
                with self.assertRaises(PermissionError):
                    u.install(old, self.digest)
            run.assert_called_once()
