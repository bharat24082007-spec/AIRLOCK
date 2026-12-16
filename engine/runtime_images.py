"""Versioned worker selection and local installation drift checks."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import uuid

from model import VERSION

KINDS = ("bridge", "cli", "nlp", "parsers")
ACTIVE = "runtime.current.json"
GENERATION = re.compile(r"[a-f0-9]{32}")


def plain(path: Path, *, directory: bool = False, single: bool = False) -> None:
    info = path.lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if (info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not expected(info.st_mode) or (single and info.st_nlink != 1)):
        raise OSError("unsafe_runtime_path")


def read_json(path: Path, limit: int) -> object:
    plain(path, single=True)
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("runtime_manifest_limit")

    def unique(pairs: list[tuple[str, object]]) -> dict:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("invalid_runtime_manifest")
        return result

    return json.loads(data, object_pairs_hook=unique)


def image(root: Path, kind: str, name: object) -> Path:
    if kind not in KINDS or type(name) is not str or not name.startswith(kind + "-"):
        raise ValueError("invalid_runtime_image")
    if not GENERATION.fullmatch(name[len(kind) + 1:]):
        raise ValueError("invalid_runtime_image")
    plain(root, directory=True)
    folder = root / name
    plain(folder, directory=True)
    return folder


def generation(root: Path, token: str) -> dict[str, Path]:
    if not GENERATION.fullmatch(token):
        raise ValueError("invalid_runtime_generation")
    plain(root, directory=True)
    value = read_json(root / ("runtime-" + token + ".json"), 4096)
    if (type(value) is not dict or set(value) != {"schema", "version", "images"}
            or type(value["schema"]) is not int or value["schema"] != 1 or value["version"] != VERSION
            or type(value["images"]) is not dict or set(value["images"]) != set(KINDS)):
        raise ValueError("incompatible_runtime_generation")
    return {kind: image(root, kind, value["images"][kind]) for kind in KINDS}


def active_generation(root: Path) -> str | None:
    plain(root, directory=True)
    try:
        value = read_json(root / ACTIVE, 256)
    except FileNotFoundError:
        return None
    if type(value) is not str or not GENERATION.fullmatch(value):
        raise ValueError("invalid_runtime_generation")
    return value


def digest(path: Path, *, single: bool = True) -> str:
    plain(path, single=single)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(folder: Path) -> dict[str, str | None]:
    plain(folder, directory=True)
    result = {}
    for entry in folder.iterdir():
        info = entry.lstat()
        if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError("unsafe_runtime_path")
        if stat.S_ISDIR(info.st_mode):
            result[entry.name + "/"] = None
            result.update({entry.name + "/" + key: value for key, value in inventory(entry).items()})
        else:
            result[entry.name] = digest(entry)
    return result


def verify_image(root: Path, folder: Path) -> int:
    expected = read_json(root / (folder.name + ".inventory.json"), 16 << 20)
    actual = inventory(folder)
    if type(expected) is not dict or not expected or actual != expected:
        raise ValueError("worker_image_drift")
    return len(expected)


def write_json(path: Path, value: object, *, replace: bool = False) -> None:
    staged = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with staged.open("x", encoding="ascii") as stream:
            json.dump(value, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            staged.replace(path)
        else:
            staged.rename(path)
    finally:
        staged.unlink(missing_ok=True)
