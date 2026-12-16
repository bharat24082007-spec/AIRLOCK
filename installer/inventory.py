"""Inventory the extracted release and derive an SBOM from loaded distributions."""
from importlib.metadata import distributions
import json
from pathlib import Path
import re
import sqlite3
import sys
import tkinter
from packaging.utils import parse_wheel_filename
from pywintypes import error as win32_error
from win32api import GetFileVersionInfo

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "engine"))
from runtime_images import digest, inventory

NAME = re.compile(r"[-_.]+")
LOCK = re.compile(r"^([\w.-]+)==(\S+)((?:\s+--hash=sha256:[a-f0-9]{64})+)$")


def component(name, version, kind="library", url=None, sha=None, license_name=None):
    result = {"type": kind, "name": name, "version": version}
    if url:
        result["externalReferences"] = [{"type": "distribution", "url": url}]
    if sha:
        result["hashes"] = [{"alg": "SHA-256", "content": sha}]
    if license_name:
        result["licenses"] = [{"license": {"name": license_name}}]
    return result


def normalize(name: str) -> str:
    return NAME.sub("-", name).lower()


def locked_components(path: Path, lock: Path, wheels: dict, *, model: bool = False) -> list[dict]:
    declared = {}
    content = lock.read_text("utf-8").replace("\\\n", "")
    for line in content.splitlines():
        if line and not line.startswith("#"):
            match = LOCK.fullmatch(line)
            if match:
                name, version, hashes = match.groups()
                declared[normalize(name)] = (version, re.findall(r"[a-f0-9]{64}", hashes),
                                              f"https://pypi.org/project/{name}/{version}/")
            else:
                raise ValueError("unexpected dependency lock format")
    if model:
        declared["en-core-web-sm"] = (
            "3.8.0", ["1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85"],
            "https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0")
    result = []
    for package in distributions(path=[str(path)]):
        name = normalize(package.metadata["Name"])
        version, allowed, url = declared.pop(name)
        artifact = wheels[name, version]
        sha = digest(artifact)
        if package.version != version or sha not in allowed:
            raise ValueError(f"wheel does not match the lock: {name}")
        expression = package.metadata.get("License-Expression")
        license_name = package.metadata.get("License", "").strip()
        entry = component(name, version, url=url)
        entry["externalReferences"][0]["hashes"] = [{"alg": "SHA-256", "content": sha}]
        entry["properties"] = [{"name": "airlock:wheel:filename", "value": artifact.name},
                               {"name": "airlock:wheel:target", "value": (
                                   "resources/nlp-packages" if model else "python/Lib/site-packages")}]
        if expression:
            entry["licenses"] = [{"expression": expression}]
        elif license_name and len(license_name) <= 160:
            entry["licenses"] = [{"license": {"name": license_name}}]
        result.append(entry)
    if declared:
        raise ValueError(f"missing package metadata: {', '.join(sorted(declared))}")
    return result


def native_components(payload: Path, files: dict[str, str | None]) -> list[dict]:
    owners = {}
    for directory in ("python/Lib/site-packages", "resources/nlp-packages"):
        for distribution in distributions(path=[str(payload / directory)]):
            for entry in distribution.files or ():
                owners[f"{directory}/{entry.as_posix()}"] = distribution.metadata["Name"]
    entries = []
    for relative, checksum in files.items():
        if checksum is None or Path(relative).suffix.casefold() not in {".exe", ".dll", ".pyd"}:
            continue
        entry = {"type": "file", "bom-ref": "payload:" + relative, "name": relative,
                 "hashes": [{"alg": "SHA-256", "content": checksum}]}
        owner = owners.get(relative)
        if owner is None and relative.startswith("python/") and not relative.startswith("python/Lib/site-packages/"):
            owner = "CPython distribution"
        if owner:
            entry["properties"] = [{"name": "airlock:payload:distribution", "value": owner}]
        try:
            version = GetFileVersionInfo(str(payload / relative), "\\")
        except win32_error:
            pass
        else:
            upper, lower = version["FileVersionMS"], version["FileVersionLS"]
            if upper or lower:
                entry["version"] = ".".join(map(str, ((upper >> 16) & 65535, upper & 65535,
                                                        (lower >> 16) & 65535, lower & 65535)))
        entries.append(entry)
    return entries


def main():
    payload, out, version, python_uri, python_sha, inno_uri, inno_sha = sys.argv[1:]
    payload, out = Path(payload), Path(out)
    resources = payload / "resources"
    files = inventory(payload)
    files.pop("payload.json", None)
    (payload / "payload.json").write_text(json.dumps({"version": version, "files": files}, sort_keys=True), "utf-8")
    wheels = {}
    for wheel in (out / "wheels").glob("*.whl"):
        name, wheel_version, _, _ = parse_wheel_filename(wheel.name)
        key = name, str(wheel_version)
        if key in wheels:
            raise ValueError("ambiguous wheel artifact")
        wheels[key] = wheel
    components = locked_components(payload / "python" / "Lib" / "site-packages", REPO / "files.lock", wheels)
    components += locked_components(resources / "nlp-packages", REPO / "requirements.lock", wheels, model=True)
    components.extend((
        component("CPython", "3.12.16+20261215", "framework", python_uri, python_sha, "PSF License Version 2"),
        component("Tcl/Tk", str(tkinter.TkVersion), url="https://www.tcl-lang.org/software/tcltk/license.html"),
        component("SQLite", sqlite3.sqlite_version, url="https://www.sqlite.org/copyright.html"),
        component("Go runtime", "1.27.5", url="https://go.dev/LICENSE"),
        component("AIRLOCK launcher", version, "application", sha=digest(out / "AIRLOCK.exe")),
        component("AIRLOCK Go bridge", version, "application", sha=digest(resources / "bridge8.exe")),
        component("Gitleaks CLI", "8.30.1", "application", "https://github.com/gitleaks/gitleaks",
                  digest(resources / "gitleaks-cli.exe"), "MIT"),
        component("Tesseract English model", "4.1.0", "data", "https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0",
                  digest(resources / "eng.traineddata"), "Apache-2.0"),
        component("Inno Setup packaging engine", "7.1.1", "framework", inno_uri, inno_sha, "Inno Setup License"),
        component("AIRLOCK unpacked extension", version, "application", sha=digest(payload / "extension" / "manifest.json")),
    ))
    for line in (out / "go-modules.txt").read_text("utf-8-sig").splitlines():
        _, name, module_version, checksum = line.split()
        entry = component(name, module_version, url=f"https://pkg.go.dev/{name}@{module_version}")
        entry["properties"] = [{"name": "go:module:checksum", "value": checksum}]
        components.append(entry)
    components.extend(native_components(payload, files))
    sbom = {
        "bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
        "metadata": {"component": component("AIRLOCK", version, "application")},
        "components": sorted(components, key=lambda item: (item["name"], item.get("version", ""))),
    }
    (out / "airlock.cdx.json").write_text(json.dumps(sbom, indent=2) + "\n", "utf-8")


if __name__ == "__main__":
    main()
