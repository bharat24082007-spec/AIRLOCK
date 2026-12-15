"""Install new per-role read-only worker images. No user documents or shared profile grants."""
import ctypes as c
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import uuid

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "engine"))
from container_win import A, K, U, ROOT, FILE_MODULES, identity, require, digest, installation


def inventory(folder: Path) -> dict[str, str]:
    result = {}
    for item in folder.rglob("*"):
        if item.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise PermissionError("redirected image entry")
        if item.is_file():
            result[item.relative_to(folder).as_posix()] = digest(item)
    return result


def audit(folder: Path) -> None:
    manifest = ROOT / (folder.name + ".inventory.json")
    expected = json.loads(manifest.read_bytes())
    if not expected or inventory(folder) != expected:
        raise ValueError("worker image drift")
    print(folder.name.split("-")[0], len(expected), "files checked")


def copy(source: Path, dest: Path) -> None:
    if source.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise OSError("redirected dependency")
    if source.is_dir():
        dest.mkdir()
        for child in source.iterdir():
            if child.name not in ("__pycache__", "site-packages", "test", "idlelib", "ensurepip"):
                copy(child, dest / child.name)
    else:
        shutil.copyfile(source, dest)
        if digest(source) != digest(dest):
            raise ValueError("copy failed")


def stage(kind: str) -> None:
    if kind not in {"parsers", "nlp", "bridge", "cli"} or sys.version_info[:3] != (3, 12, 16):
        raise ValueError("runtime")
    folder = ROOT / (kind + "-" + uuid.uuid4().hex)
    folder.mkdir()
    roles = ("parse", "build", "preview", "verify") if kind == "parsers" else ("",)
    for role in roles:
        profile = folder.name + ("-" + role if role else "")
        create_profile(folder, profile, kind)
    populate(folder, kind)


def create_profile(folder: Path, profile: str, kind: str) -> None:
    created = c.c_void_p()
    if U.CreateAppContainerProfile(profile, profile, "AIRLOCK " + kind,
                                   None, 0, c.byref(created)) != 0:
        raise OSError("cannot create package profile")
    A.FreeSid(created)
    with identity(profile) as sid:
        name = c.c_wchar_p()
        require(A.ConvertSidToStringSidW(sid, c.byref(name)))
        try:
            exe = Path(os.environ["SYSTEMROOT"]) / "System32" / "icacls.exe"
            subprocess.run([str(exe), str(folder), "/grant:r", "*" + name.value + ":(OI)(CI)RX"],
                           check=True, stdout=subprocess.DEVNULL)
        finally:
            K.LocalFree(name)


def populate(folder: Path, kind: str) -> None:
    if kind == "cli":
        copy(ROOT / "gitleaks-cli.exe", folder / "gitleaks-cli.exe")
    elif kind == "bridge":
        copy(ROOT / "bridge8.exe", folder / "bridge.exe")
    else:
        runtime = Path(sys.base_prefix)
        for item in ["python.exe", "DLLs", "Lib", *[p.name for p in runtime.glob("*.dll")]]:
            copy(runtime / item, folder / item)
        for binary in ("python.exe", "python312.dll"):
            (ROOT / (folder.name+"."+binary+".sha256")).write_text(digest(folder / binary), "ascii")
        packages = Path(sys.prefix) / "Lib" / "site-packages"
        if kind == "nlp":
            copy(packages, folder / "packages")
            copy(BASE / "engine" / "pii.py", folder / "pii.py")
        else:
            (folder / "packages").mkdir()
            for item in packages.iterdir():
                if item.name.startswith(("PIL", "pillow", "pikepdf", "lxml", "defusedxml",
                                         "pypdfium2", "tesserocr", "packaging")):
                    copy(item, folder / "packages" / item.name)
            for module in FILE_MODULES:
                copy(BASE / "xray" / module, folder / module)
            copy(ROOT / "eng.traineddata", folder / "eng.traineddata")
    manifest = ROOT / (folder.name + ".inventory.json")
    with manifest.open("x", encoding="ascii") as stream:
        json.dump(inventory(folder), stream, sort_keys=True)
    audit(folder)
    marker = ROOT / (folder.name + ".tmp")
    marker.write_text(folder.name, "ascii")
    marker.replace(ROOT / (kind + ".current"))
    print("Staged", kind)


if __name__ == "__main__":
    if sys.argv[1:] == ["--audit"]:
        for name in ("bridge", "cli", "nlp", "parsers"):
            audit(installation(name))
    else:
        stage(sys.argv[1])
