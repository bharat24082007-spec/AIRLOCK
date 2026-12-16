"""Prepare and switch one installed release under the setup or launcher lock."""
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import uuid
import winreg

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / name) for name in ("engine", "desktop", "scripts")]

from client import Client
from install_paths import DATA, INSTALLED, TOOLS
from model import VERSION, policy_file
from runtime_images import KINDS, active_generation, digest, inventory, plain, read_json, write_json
from stage import activate, stage_generation, verify_generation
from container_win import ADMISSION, current_images

APP = BASE.parents[1]
ID = re.compile(r"r-[a-f0-9]{24}")
HASH = re.compile(r"[a-f0-9]{64}")
SELECTION = "release-selection.txt"
CALLER = "chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/"
KEYS = {"chrome": r"Software\Google\Chrome", "edge": r"Software\Microsoft\Edge"}
HOSTS = (("org.airlock.paste", "manifest.json", "AIRLOCK-Paste.exe"),
         ("org.airlock.files", "gatekeeper.json", "AIRLOCK-Files.exe"))
REGISTRY = winreg.HKEY_CURRENT_USER
VIEW = winreg.KEY_WOW64_32KEY
DATA_OWNER = {"schema": 1, "product": "AIRLOCK LAUNCHPAD"}
COMPATIBLE_RELEASES = {"0.15.0-dev", VERSION}
IMAGE = re.compile(rf"(?:{'|'.join(KINDS)})-[a-f0-9]{{32}}")
GENERATION_FILE = re.compile(r"runtime-[a-f0-9]{32}\.json")
ADMISSION_SLOTS = {f"{kind}-{number}.slot" for kind, count in ADMISSION.items() for number in range(count)}


def payload_index(folder: Path, expected: str | None, versions: set[str]) -> dict:
    plain(folder, directory=True)
    manifest = folder / "payload.json"
    value = digest(manifest)
    if expected is not None and (not HASH.fullmatch(expected) or value != expected):
        raise ValueError("package manifest checksum failed")
    if folder.name != "r-" + value[:24]:
        raise ValueError("package identity failed")
    payload = read_json(manifest, 16 << 20)
    if (type(payload) is not dict or type(payload.get("version")) is not str
            or payload["version"] not in versions or set(payload) != {"version", "files"}
            or type(payload["files"]) is not dict or not payload["files"]):
        raise ValueError("package version mismatch")
    return payload["files"]


def verify_payload(folder: Path, expected: str | None = None, *, previous: bool = False) -> None:
    files = payload_index(folder, expected, COMPATIBLE_RELEASES if previous else {VERSION})
    entries = {}
    for item in folder.iterdir():
        if item.name in ("payload.json", "workers"):
            continue
        if item.is_dir():
            entries[item.name + "/"] = None
            entries.update({item.name + "/" + key: value for key, value in inventory(item).items()})
        else:
            entries[item.name] = digest(item)
    if entries != files:
        raise ValueError("package contents differ from the verified inventory")


def selected() -> tuple[str, str]:
    path = APP / SELECTION
    try:
        plain(path, single=True)
        with path.open("rb") as stream:
            values = stream.read(128).decode("ascii").splitlines()
    except FileNotFoundError:
        return "-", "-"
    if len(values) != 2 or not ID.fullmatch(values[0]) or (
            values[1] != "-" and (not ID.fullmatch(values[1]) or values[1] == values[0])):
        raise ValueError("invalid release selection")
    return values[0], values[1]


def select(active: str, previous: str) -> None:
    path = APP / SELECTION
    temporary = path.with_name("selection-" + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(f"{active}\n{previous}\n".encode("ascii"))
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def data_directory() -> None:
    DATA.mkdir(exist_ok=True)
    plain(DATA, directory=True)
    marker = DATA / "layout.json"
    if not marker.exists() and not any(DATA.iterdir()):
        write_json(marker, DATA_OWNER)
    if read_json(marker, 256) != DATA_OWNER:
        raise ValueError("unexpected application data directory")
    config = DATA / "policy.json"
    if not config.exists():
        with config.open("xb") as stream:
            stream.write((BASE / "engine" / "policy.json").read_bytes())
    plain(config, single=True)
    policy_file(config)
    database = DATA / "events.sqlite"
    for path in (database, DATA / "events.sqlite-wal", DATA / "events.sqlite-shm"):
        if path.exists():
            plain(path, single=True)
    if database.exists():
        with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
            if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise ValueError("existing activity database requires recovery")


def registry_value(key: str, view: int) -> str | None:
    try:
        with winreg.OpenKey(REGISTRY, key, 0, winreg.KEY_QUERY_VALUE | view) as handle:
            value, kind = winreg.QueryValueEx(handle, "")
            if kind != winreg.REG_SZ:
                raise ValueError("unexpected native host registration")
            return value
    except FileNotFoundError:
        return None


def remove_registration(key: str, marker: Path) -> None:
    if registry_value(key, VIEW) != str(marker):
        return
    with winreg.OpenKey(REGISTRY, key, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE | VIEW) as handle:
        winreg.DeleteValue(handle, "")
        empty = winreg.QueryInfoKey(handle)[:2] == (0, 0)
    if empty:
        winreg.DeleteKeyEx(REGISTRY, key, VIEW, 0)


def register(browsers: list[str], undo: list[tuple[str, Path]]) -> None:
    entries = []
    for browser in browsers:
        for name, filename, launcher in HOSTS:
            key = KEYS[browser] + "\\NativeMessagingHosts\\" + name
            marker = DATA / filename
            if any(registry_value(key, view) not in (None, str(marker)) for view in
                   (VIEW, winreg.KEY_WOW64_64KEY)):
                raise ValueError("an existing AIRLOCK browser host owns the registration")
            entries.append((key, marker, launcher, name))
    origin = DATA / "origin.txt"
    if not origin.exists():
        with origin.open("x", encoding="ascii") as stream:
            stream.write("https://chatgpt.com\n")
    plain(origin, single=True)
    if origin.read_bytes() not in (b"https://chatgpt.com\n", b"https://chatgpt.com\r\n"):
        raise ValueError("unexpected browser origin configuration")
    for key, marker, launcher, name in entries:
        binary = APP / launcher
        plain(binary, single=True)
        write_json(marker, {"name": name, "description": "AIRLOCK local inspection",
                            "path": str(binary), "type": "stdio", "allowed_origins": [CALLER]}, replace=True)
        if registry_value(key, VIEW) is None:
            with winreg.CreateKeyEx(REGISTRY, key, 0, winreg.KEY_SET_VALUE | VIEW) as handle:
                winreg.SetValueEx(handle, "", 0, winreg.REG_SZ, str(marker))
            undo.append((key, marker))


def ready() -> None:
    for name in ("TCL_LIBRARY", "TK_LIBRARY", "TCLLIBPATH"):
        os.environ.pop(name, None)
    import tkinter
    from tkinterdnd2 import TkinterDnD

    tk = TkinterDnD.Tk()
    tk.withdraw()
    tk.destroy()
    client = Client(expo=True)
    try:
        client.start()
        report = client.call("health", timeout=80)
    finally:
        client.close()
    if (report.get("positive_control") is not True or report.get("sqlite_available") is not True
            or report.get("file_pipeline") != "complete" or report.get("ocr_result") != "recognized"
            or report.get("dependency_integrity") != "local_worker_inventory_checked"
            or report.get("file_roles") != dict.fromkeys(("parse", "preview", "build", "verify"), "launched")):
        print(json.dumps({"stage": "readiness", "result": report}, sort_keys=True), flush=True)
        raise ValueError("local detector, OCR, ledger or worker readiness failed")


def prepare(expected: str, browsers: list[str]) -> None:
    old, previous = selected()
    verify_payload(BASE, expected)
    retained = previous if old == BASE.name else old
    if retained != "-":
        payload_index(BASE.parent / retained, None, COMPATIBLE_RELEASES)
    data_directory()
    TOOLS.mkdir(exist_ok=True)
    plain(TOOLS, directory=True)
    if active_generation(TOOLS) is None:
        activate(stage_generation())
    else:
        verify_generation(current_images())
    ready()
    added = []
    try:
        if browsers:
            register(browsers, added)
        select(BASE.name, retained)
    except Exception:
        for key, marker in reversed(added):
            remove_registration(key, marker)
        raise


def rollback() -> None:
    active, previous = selected()
    if active != BASE.name or previous == "-":
        raise ValueError("no previous release selected")
    folder = BASE.parent / previous
    verify_payload(folder, previous=True)
    executable = folder / "python" / "python.exe"
    command = [str(executable), "-I", "-B", str(folder / "installer" / "deploy.py"), "check"]
    subprocess.run(command, check=True, cwd=folder, timeout=150, creationflags=subprocess.CREATE_NO_WINDOW)
    select(previous, active)


def owned_worker_entries() -> tuple[list[Path], list[Path], list[Path], list[Path]]:
    files: list[Path] = []
    ownership_records: list[Path] = []
    directories: list[Path] = []
    roots: list[Path] = []
    for folder in BASE.parent.iterdir():
        if not ID.fullmatch(folder.name):
            continue
        plain(folder, directory=True)
        workers = folder / "workers"
        if not os.path.lexists(workers):
            continue
        payload_index(folder, None, COMPATIBLE_RELEASES)
        plain(workers, directory=True)
        roots.append(workers)
        records = {entry.name.removesuffix(".inventory.json"): entry for entry in workers.iterdir()
                   if entry.name.endswith(".inventory.json")
                   and IMAGE.fullmatch(entry.name.removesuffix(".inventory.json"))}
        known = set()
        for name, record in records.items():
            expected = read_json(record, 16 << 20)
            if type(expected) is not dict or not expected:
                raise ValueError(f"invalid worker ownership record: {record}")
            known.update((name, record.name))
            ownership_records.append(record)
            for suffix in (".python.exe.sha256", ".python312.dll.sha256"):
                marker = workers / (name + suffix)
                if os.path.lexists(marker):
                    plain(marker, single=True)
                    known.add(marker.name)
                    files.append(marker)
            image = workers / name
            if not os.path.lexists(image):
                continue
            actual = inventory(image)
            if any(relative not in expected or expected[relative] != checksum
                   for relative, checksum in actual.items()):
                raise ValueError(f"unverified worker inventory: {image}")
            directories.append(image)
            for relative, checksum in actual.items():
                (directories if checksum is None else files).append(image / relative)
        for entry in workers.iterdir():
            if entry.name in known:
                continue
            if entry.name == "runtime.current.json" or GENERATION_FILE.fullmatch(entry.name):
                plain(entry, single=True)
                files.append(entry)
            elif entry.name == "worker-admission":
                plain(entry, directory=True)
                directories.append(entry)
                for slot in entry.iterdir():
                    plain(slot, single=True)
                    if slot.name not in ADMISSION_SLOTS or slot.stat().st_size != 0:
                        raise ValueError(f"unowned admission resource left in place: {slot}")
                    files.append(slot)
            else:
                raise ValueError(f"unowned worker resource left in place: {entry}")
    return files, sorted(directories, key=lambda path: len(path.parts), reverse=True), ownership_records, roots


def uninstall(remove_data: bool) -> None:
    if DATA.exists():
        plain(DATA, directory=True)
        if read_json(DATA / "layout.json", 256) != DATA_OWNER:
            raise ValueError("unexpected application data directory")
    files, directories, ownership_records, roots = owned_worker_entries()
    for path in files:
        path.unlink()
    for path in directories:
        path.rmdir()
    for path in ownership_records:
        path.unlink()
    for path in roots:
        path.rmdir()
    if DATA.exists():
        for vendor in KEYS.values():
            for name, filename, _ in HOSTS:
                remove_registration(vendor + "\\NativeMessagingHosts\\" + name, DATA / filename)
        for name in ("manifest.json", "gatekeeper.json", "origin.txt"):
            (DATA / name).unlink(missing_ok=True)
        if remove_data:
            for name in ("policy.json", "events.sqlite", "events.sqlite-wal", "events.sqlite-shm",
                         "events.sqlite-journal"):
                (DATA / name).unlink(missing_ok=True)
    (APP / SELECTION).unlink(missing_ok=True)


def main(args: list[str]) -> None:
    if not INSTALLED or not ID.fullmatch(BASE.name) or sys.version_info[:3] != (3, 12, 16):
        raise ValueError("incompatible private interpreter or release directory")
    for path in (BASE, BASE.parent, APP):
        plain(path, directory=True)
    if len(args) >= 2 and args[0] == "prepare" and len(args[2:]) == len(set(args[2:])):
        if not set(args[2:]) <= KEYS.keys():
            raise ValueError("unknown browser selection")
        prepare(args[1], args[2:])
    elif args == ["rollback"]:
        rollback()
    elif args == ["check"]:
        verify_payload(BASE)
        data_directory()
        verify_generation(current_images())
        ready()
    elif args in (["uninstall"], ["uninstall", "remove-data"]):
        uninstall(args[-1] == "remove-data")
    else:
        raise ValueError("unsupported deployment action")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:
        print(f"AIRLOCK deployment failed ({type(exc).__name__}): {exc}", file=sys.stderr)
        sys.exit(1)
