"""Install/remove the per-user AIRLOCK native host. No elevation or listener."""
import argparse
import json
import os
import re
import shutil
import sqlite3
import stat
import sys
import winreg
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "engine"
HOST = "org.airlock.paste"
CALLER = "chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/"
HOME = Path(os.environ["LOCALAPPDATA"]) / "AIRLOCK"
KEYS = {"chrome": r"Software\Google\Chrome", "edge": r"Software\Microsoft\Edge",
        "chromium": r"Software\Chromium"}


SITES = {"chatgpt": "https://chatgpt.com", "gemini": "https://gemini.google.com",
         "claude": "https://claude.ai", "gmail": "https://mail.google.com", "drive": "https://drive.google.com"}


def configure(args):
    name, folder, origin = HOST, HOME, SITES[args.site]
    if args.fixture:
        if not re.fullmatch("[0-9a-f]{16}", args.fixture) or not 1024 <= args.port <= 65535:
            raise ValueError("invalid fixture")
        name += ".test_" + args.fixture
        folder = HOME.parent / ("AIRLOCK-test-" + args.fixture)
        if not args.qualification:
            origin = "http://127.0.0.1:" + str(args.port)
        elif args.site != "chatgpt":
            raise ValueError("Unsupported qualification site")
    registry_path = KEYS[args.browser] + "\\NativeMessagingHosts\\" + name
    manifest = folder / "manifest.json"
    upload_host = registry_path.replace("org.airlock.paste","org.airlock.files")
    upload_manifest = folder / "gatekeeper.json"
    if args.command == "counts":
        db = folder / "events.sqlite"
        if not db.exists():
            print("Total events: 0")
            return
        with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as connection:
            print("Total events:", connection.execute("SELECT COUNT(*) FROM events").fetchone()[0])
            print("decision enforcement health warned count")
            for row in connection.execute("SELECT decision,enforcement,health,warned,count(*) "
                                          "FROM events GROUP BY 1,2,3,4 ORDER BY 1,2,3,4"):
                print(*row)
        return
    try:
        existing = winreg.QueryValue(winreg.HKEY_CURRENT_USER, registry_path)
    except FileNotFoundError:
        existing = None
    if existing is not None and existing != str(manifest):
        raise RuntimeError("Refusing to replace a different native host")
    try:
        upload_existing = winreg.QueryValue(winreg.HKEY_CURRENT_USER,upload_host)
    except FileNotFoundError:
        upload_existing = None
    if upload_existing not in (None,str(upload_manifest)):
        raise RuntimeError("Refusing to replace a different file host")
    if args.command == "unregister":
        if upload_existing:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER,upload_host)
        if existing is not None:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, registry_path)
        return
    if any(x in sys.executable for x in '%"\r\n') or any(x in str(folder) for x in '%"\r\n'):
        raise ValueError("Unsupported Windows path")
    # Chrome starts .cmd hosts through cmd.exe. Only the browser origin is forwarded.
    launcher = ('@echo off\r\nsetlocal DisableDelayedExpansion\r\n'
                f'"{sys.executable}" -I -B -S "%~dp0host.py" "%~1"\r\n').encode("ascii")
    # Windows Python 3.13+ applies a user/admin ACL to newly created private folders.
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Refusing a redirected AIRLOCK host directory")
    for filename in ["host.py", "detect.py", "model.py", "rules.py", "pipeline.py", "pii.py", "adapters.py", "contextual.py", "container_win.py", "aegis.py", "residual.py", "vendor_ids.py", "vault.py", "browser_link.py", "runtime_images.py", "install_paths.py"]:
        shutil.copyfile(ENGINE / filename, folder / filename)
    if not (folder / "policy.json").exists():
        shutil.copyfile(args.policy or ENGINE / "policy.json", folder / "policy.json")
    (folder / "origin.txt").write_text(origin, encoding="ascii")
    (folder / "start.cmd").write_bytes(launcher)
    manifest.write_text(json.dumps({
        "name": name, "description": "AIRLOCK local paste scanner",
        "path": str(folder / "start.cmd"), "type": "stdio", "allowed_origins": [CALLER],
    }, indent=2), encoding="utf-8")
    winreg.SetValue(winreg.HKEY_CURRENT_USER, registry_path, winreg.REG_SZ, str(manifest))
    python = HOME.parent / "AIRLOCK-Tools-v1" / "xray" / "Scripts" / "python.exe"
    if python.is_file():
        if any(c in str(python) for c in '%"\r\n'):
            raise ValueError("Unsupported file runtime path")
        workers = folder / "xray"
        workers.mkdir(exist_ok=True)
        if workers.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Redirected file runtime")
        for module in (ENGINE.parent / "xray").glob("*.py"):
            shutil.copyfile(module,workers / module.name)
        command = folder / "files.cmd"
        command.write_bytes(('@echo off\r\nsetlocal DisableDelayedExpansion\r\n'
             f'"{python}" -I -B "%~dp0xray\\gateway_host.py" "%~1"\r\n').encode("utf-8"))
        upload_manifest.write_text(json.dumps({
            "name":name.replace("org.airlock.paste","org.airlock.files"), "description":"AIRLOCK snapshot scanner",
            "path":str(command), "type":"stdio", "allowed_origins":[CALLER],
        }),encoding="utf-8")
        winreg.SetValue(winreg.HKEY_CURRENT_USER,upload_host,winreg.REG_SZ,str(upload_manifest))
    print("Registered", name, "for", origin, "on", args.browser)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("install", "unregister", "counts"))
    parser.add_argument("--browser", choices=KEYS, default="chrome")
    parser.add_argument("--site", choices=SITES, default="chatgpt")
    parser.add_argument("--fixture")
    parser.add_argument("--qualification", action="store_true")
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--port", type=int, default=0)
    configure(parser.parse_args())
