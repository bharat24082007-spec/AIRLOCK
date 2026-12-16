"""Install new per-role read-only worker images. No user documents or shared profile grants."""
import ctypes as c
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import uuid

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "engine"))
from container_win import A, K, U, ROOT, FILE_MODULES, check_python, current_images, identity, require
from adapters import BRIDGE_HASH, CLI_HASH
from model import VERSION
from install_paths import INSTALLED, RESOURCES
from runtime_images import (ACTIVE, GENERATION, KINDS, active_generation, digest, generation,
                            inventory, plain, verify_image, write_json)


def audit(folder: Path) -> None:
    count = verify_image(ROOT, folder)
    print(folder.name.split("-")[0], count, "entries checked")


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
        if digest(source, single=False) != digest(dest):
            raise ValueError("copy failed")


def stage(kind: str) -> Path:
    if kind not in KINDS or sys.version_info[:3] != (3, 12, 16):
        raise ValueError("runtime")
    plain(ROOT, directory=True)
    folder = ROOT / (kind + "-" + uuid.uuid4().hex)
    folder.mkdir()
    roles = ("parse", "build", "preview", "verify") if kind == "parsers" else ("",)
    for role in roles:
        profile = folder.name + ("-" + role if role else "")
        create_profile(folder, profile, kind)
    populate(folder, kind)
    return folder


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
    source = RESOURCES if INSTALLED else ROOT
    if kind == "cli":
        copy(source / "gitleaks-cli.exe", folder / "gitleaks-cli.exe")
    elif kind == "bridge":
        copy(source / "bridge8.exe", folder / "bridge.exe")
    else:
        runtime = Path(sys.base_prefix)
        for item in ["python.exe", "DLLs", "Lib", *[p.name for p in runtime.glob("*.dll")]]:
            copy(runtime / item, folder / item)
        for binary in ("python.exe", "python312.dll"):
            (ROOT / (folder.name+"."+binary+".sha256")).write_text(digest(folder / binary), "ascii")
        packages = (RESOURCES / "nlp-packages" if INSTALLED and kind == "nlp" else
                    (ROOT / "runtime" if kind == "nlp" else Path(sys.prefix)) / "Lib" / "site-packages")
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
            copy(source / "eng.traineddata", folder / "eng.traineddata")
    write_json(ROOT / (folder.name + ".inventory.json"), inventory(folder))
    audit(folder)
    print("Staged", kind)


def verify_generation(images: dict[str, Path]) -> None:
    for folder in images.values():
        audit(folder)
    for kind, name, expected in (("bridge", "bridge.exe", BRIDGE_HASH), ("cli", "gitleaks-cli.exe", CLI_HASH),
                                 ("parsers", "eng.traineddata",
                                  "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2")):
        if digest(images[kind] / name) != expected:
            raise ValueError("unexpected_worker_dependency")
    for kind, source, modules in (("nlp", BASE / "engine", ("pii.py",)),
                                  ("parsers", BASE / "xray", FILE_MODULES)):
        check_python(images[kind])
        for module in modules:
            if digest(images[kind] / module) != digest(source / module, single=False):
                raise ValueError("worker_source_mismatch")


def activate(token: str) -> None:
    verify_generation(generation(ROOT, token))
    write_json(ROOT / ACTIVE, token, replace=True)
    print("Active runtime generation", token)


def stage_generation() -> str:
    token = uuid.uuid4().hex
    images = {kind: stage(kind).name for kind in KINDS}
    write_json(ROOT / ("runtime-" + token + ".json"), {"schema": 1, "version": VERSION, "images": images})
    return token


def list_generations() -> None:
    selected = active_generation(ROOT)
    referenced = set()
    for manifest in sorted(ROOT.glob("runtime-*.json")):
        token = manifest.stem.removeprefix("runtime-")
        if not GENERATION.fullmatch(token):
            continue
        try:
            images = generation(ROOT, token)
        except (OSError, ValueError):
            state = "unavailable"
        else:
            referenced.update(folder.name for folder in images.values())
            state = "active" if token == selected else "retained"
        print(token, state)
    for kind in KINDS:
        count = sum(1 for item in ROOT.glob(kind + "-*")
                    if GENERATION.fullmatch(item.name[len(kind)+1:]) and item.name not in referenced)
        print(kind, count, "image names outside compatible generation manifests")


if __name__ == "__main__":
    if sys.argv[1:] == ["--audit"]:
        verify_generation(current_images())
    elif sys.argv[1:] == ["--activate-all"]:
        activate(stage_generation())
    elif len(sys.argv) == 3 and sys.argv[1] == "--rollback":
        activate(sys.argv[2])
    elif sys.argv[1:] == ["--list"]:
        list_generations()
    else:
        sys.exit("Use --activate-all, --audit, --list or --rollback GENERATION")
