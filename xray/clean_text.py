"""Source edits are restricted to offsets chosen from the latest inspection."""
import ast
import configparser
import json
import re
import tomllib
from extract import xml
from clean_types import need, check, absent


def decode(data: bytes) -> tuple[str, str, bytes]:
    bom, codec = b"", "utf-8"
    for marker, name in ((b"\xff\xfe","utf-16-le"), (b"\xfe\xff","utf-16-be"), (b"\xef\xbb\xbf","utf-8")):
        if data.startswith(marker):
            bom, codec = marker, name
            break
    return data[len(bom):].decode(codec), codec, bom


def syntax(text: str, ext: str) -> None:
    need("\0" not in text)
    if ext == "json":
        def unique(pairs):
            need(len(dict(pairs)) == len(pairs))
            return dict(pairs)
        json.loads(text, object_pairs_hook=unique, parse_constant=lambda _: need(False))
    elif ext == "toml":
        tomllib.loads(text)
    elif ext == "ini":
        configparser.ConfigParser(interpolation=None).read_string(text)
    elif ext == "xml":
        need(not re.search(r"(?i)<\?xml[^>]*encoding\s*=\s*['\"](?!utf-8)", text))
        xml(text.encode())
    elif ext == "py":
        ast.parse(text)
    elif ext in ("env", "yaml", "yml"):
        sep = r"=" if ext == "env" else r": +"
        seen = set()
        for line in text.splitlines():
            if not line.strip() or line.strip().startswith("#"):
                continue
            m = re.fullmatch(r"([a-zA-Z_][\w.-]*) *"+sep+r""" *(?:'[^'\r\n]*'|"[^"\\\r\n]*"|[a-zA-Z0-9._@/+!-]+) *""", line)
            need(m and m[1] not in seen, "simple_mapping_only")
            seen.add(m[1])


def segments(data: bytes, ext: str, edits: list) -> tuple:
    text, codec, bom = decode(data)
    syntax(text, ext)
    cursor = 0
    keep, targets = [], []
    for _, a, b in sorted(edits):
        need(cursor <= a < b <= len(text) and not re.search(r"[\r\n]", text[a:b]), "overlap_or_multiline")
        keep.append(text[cursor:a])
        targets.append(text[a:b])
        cursor = b
    keep.append(text[cursor:])
    return keep, targets, codec, bom


def replace(data: bytes, ext: str, edits: list) -> bytes:
    keep, _, codec, bom = segments(data, ext, edits)
    text = "AIRLOCK_REMOVED".join(keep)
    syntax(text, ext)
    return bom + text.encode(codec)


def verify_edit(src: bytes, out: bytes, ext: str, edits: list) -> list:
    keep, targets, codec, bom = segments(src, ext, edits)
    text, actual, prefix = decode(out)
    check((actual,prefix) == (codec,bom))
    syntax(text, ext)
    offset = 0
    for i, piece in enumerate(keep):
        if i:
            check(text.startswith("AIRLOCK_REMOVED",offset))
            offset += len("AIRLOCK_REMOVED")
        check(text.startswith(piece,offset))
        offset += len(piece)
    check(offset == len(text))
    absent(targets, text)
    return targets
