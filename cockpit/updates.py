"""Stable GitHub updates. Unprivileged cache is never an installation input."""
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

REPO = "falezor/cockpit-jellyfin-db-editor"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
MANIFEST = Path("/usr/share/cockpit/jellyfin-db-editor/manifest.json")
LIMIT = 8 * 1024 * 1024
DAY = 86400
ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C", "DEBIAN_FRONTEND": "noninteractive"}


# Pin raw Ed25519 public keys here before distributing a release.
# During rotation, ship both keys in a transition release signed by the old key.
UPDATE_KEYS = ("7dcf869c2711f1096dd5351c9b0d2d5c4388b2cf953db660c7f6d0d896b64f08",)


def signature_message(version, name, size, digest):
    return f"JF-UPDATE-1\n{REPO}\n{version}\n{name}\n{size}\n{digest}\n".encode("ascii")


def verify_update(signature, version, name, size, digest):
    if not UPDATE_KEYS or len(signature) != 64:
        raise ValueError("Missing update trust key or signature")
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise ValueError("Update verification requires cryptography") from exc
    message = signature_message(version, name, size, digest)
    for key in UPDATE_KEYS:
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(signature, message)
            return
        except InvalidSignature:
            continue
    raise ValueError("Untrusted update signature")


def version(value, *, stable=False):
    """The fourth component is local only. GitHub targets must be X.Y.Z."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){2,3}", value):
        raise ValueError("Invalid version")
    parts = tuple(map(int, value.split(".")))
    if stable and len(parts) != 3:
        raise ValueError("Invalid stable version")
    return parts


def installed():
    return json.loads(MANIFEST.read_bytes())["version"]


class AssetsOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        dest = urlsplit(newurl)
        if dest.scheme != "https" or dest.netloc not in (
                "release-assets.githubusercontent.com", "objects.githubusercontent.com"):
            raise ValueError("Unexpected release redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit):
    request = Request(url, headers={"User-Agent": "Cockpit-Jellyfin-DB-Editor"})
    with build_opener(AssetsOnly()).open(request, timeout=15) as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Size limit exceeded")
    return raw


def release():
    data = json.loads(fetch(API, 1024 * 1024))
    tag = data["tag_name"]
    if data["draft"] is not False or data["prerelease"] is not False or not tag.startswith("v"):
        raise ValueError("Not a public stable release")
    latest = tag[1:]
    version(latest, stable=True)
    name = f"Cockpit-Jellyfin-CLI-Installer-{latest}.sh"
    url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
    for asset in data["assets"]:
        if (asset["name"] == name and asset["state"] == "uploaded"
                and asset["browser_download_url"] == url and type(asset["size"]) is int
                and 0 < asset["size"] <= LIMIT and re.fullmatch("sha256:[a-f0-9]{64}", asset["digest"] or "")):
            return dict(latest=latest, digest=asset["digest"][7:], size=asset["size"], url=url,
                        notes=str(data.get("body") or "")[:8000])
    raise ValueError("Missing verified installer")


def check(action, folder):
    current = installed()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    file = folder / "updates.json"
    with (folder / "updates.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            state = json.loads(file.read_bytes())
            enabled = state.get("enabled") is not False
            if state.get("latest"):
                try:
                    version(state["latest"], stable=True)
                except ValueError:
                    state = {}
            if state.get("current") != current or not isinstance(state.get("last"), int):
                state = {}
        except (OSError, ValueError, AttributeError):
            state, enabled = {}, True
        if action in ("enable", "disable"):
            enabled = action == "enable"
        now = int(time.time())
        if action == "check" or (enabled and action in ("auto", "enable")
                                and not 0 <= now - state.get("last", 0) < DAY):
            try:
                state = release()
                state.pop("url")
            except Exception:
                state = {"error": True}
            state["last"] = now
        state.update(current=current, enabled=enabled)
        state["available"] = bool(state.get("latest") and version(state["latest"]) > version(current))
        with tempfile.NamedTemporaryFile("w", dir=folder, delete=False) as tmp:
            json.dump(state, tmp)
        os.replace(tmp.name, file)
        return dict(state, nextCheck=max(1, min(DAY, state.get("last", 0) + DAY - int(time.time()))))


def package_family():
    distro = platform.freedesktop_os_release()["ID"]
    if distro in "ubuntu debian linuxmint raspbian neon pop elementary zorin".split():
        return "deb"
    if distro in "fedora rhel centos rocky almalinux ol opensuse opensuse-leap opensuse-tumbleweed".split():
        return "rpm"
    if distro in "arch manjaro endeavouros".split():
        return "arch"
    raise ValueError("Unsupported distribution")


def unpack(raw, family):
    # Read the single native package as data. Never source or execute the downloaded shell script.
    text = raw.decode("utf-8")
    line = re.search(r"^    " + family + r"\) printf '%s' '([A-Za-z0-9+/=]+)' ;;$", text, re.M)
    checksum = re.search(r"^ +" + family + r"\) file='[^']+'; expected='([a-f0-9]{64})' ;;$", text, re.M)
    if not line or not checksum:
        raise ValueError("Unsupported installer format")
    data = base64.b64decode(line[1], validate=True)
    if not data or hashlib.sha256(data).hexdigest() != checksum[1]:
        raise ValueError("Invalid native package")
    return data


def install(target, digest):
    if os.geteuid() != 0 or version(target, stable=True) <= version(installed()):
        raise PermissionError("Requires administrative access and a newer version")
    asset = release()
    if asset["latest"] != target or asset["digest"] != digest:
        raise ValueError("Release changed")
    verify_update(fetch(asset["url"] + ".sig", 64), target, asset["url"].rsplit("/", 1)[1],
                  asset["size"], digest)
    raw = fetch(asset["url"], asset["size"])
    if len(raw) != asset["size"] or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Installer verification failed")
    family = package_family()
    command, suffix = {
        "deb": (["/usr/bin/dpkg", "--install"], ".deb"),
        "rpm": (["/usr/bin/rpm", "-U"], ".rpm"),
        "arch": (["/usr/bin/pacman", "-U", "--noconfirm"], ".pkg.tar.zst"),
    }[family]
    with tempfile.TemporaryDirectory(dir="/var/tmp", prefix="cockpit-jf-") as tmp:
        package = Path(tmp) / ("cockpit-jellyfin-db-editor" + suffix)
        package.write_bytes(unpack(raw, family))
        subprocess.run([*command, str(package)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       env=ENV, check=True)
    if installed() != target:
        raise RuntimeError("Installed version mismatch")
    return {"installed": target}


if __name__ == "__main__":
    action, *args = sys.argv[1:]
    if action in ("auto", "check", "disable", "enable"):
        print(json.dumps(check(action, Path.home() / ".cache/cockpit-jellyfin-db-editor")))
    elif action == "install" and os.geteuid() == 0 and len(args) == 2:
        version(args[0], stable=True)
        if not re.fullmatch("[a-f0-9]{64}", args[1]):
            raise ValueError("Invalid checksum")
        # A disconnected browser must not interrupt a native package transaction.
        subprocess.run(["/usr/bin/systemd-run", "--quiet", "--collect", "--wait", "--pipe",
                        "/usr/bin/python3", "-I", "-B", str(Path(__file__).resolve()), "job", *args],
                       stdin=subprocess.DEVNULL, env=ENV, check=True)
    elif action == "job" and os.geteuid() == 0:
        import runpy
        admin = runpy.run_path(str(Path(__file__).with_name("admin.py")))
        print(json.dumps(admin["perform"]("pluginUpdate", args[0], plan=args[1])))
    else:
        raise PermissionError("Cockpit administrative access required")
