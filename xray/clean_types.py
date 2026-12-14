"""Shared constraints and wire vocabulary for explicitly approved transformations."""
import hashlib
import re
import unicodedata

MAX = 4 << 20
PIXELS = 12_000_000
IMAGES = {"jpeg", "png", "tiff", "webp"}
OFFICE = {"docx", "xlsx", "pptx"}
TEXT = set("txt log env json ini toml xml py yaml yml".split())
VERIFIED = "VERIFIED_FOR_SELECTED_REMOVALS"
STATES = {VERIFIED, "PARTIALLY_VERIFIED", "UNSUPPORTED", "FAILED", "CANCELLED"}
CHECKS = {
    "image": ["png_structure", "no_metadata", "dimensions", "pixel_comparison", "ocr_targets"],
    "pdf": ["pdf_objects", "streams", "no_text_layer", "page_geometry", "independent_render", "ocr_targets"],
    "office": ["package_graph", "private_properties", "preserved_parts"],
    "text": ["encoding", "syntax", "exact_edits", "target_search"],
    "zip": ["directory", "retained_members", "recursive_inspection", "target_search"],
}
WARN = {
    "image": "Rebuild as PNG. Remove ALL metadata and thumbnails. Normalize orientation. Unselected visible pixels remain.",
    "pdf": "Flatten ALL pages at 144 dpi. Discard ALL text, metadata, notes, links, forms, attachments, scripts and accessibility. Size and quality may change. Use only unsigned documents you own.",
    "office": "Clear all core and custom property values and remove package thumbnails. Preserve other package parts. Comments remain unless selected and supported.",
    "text": "Replace selected spans with AIRLOCK_REMOVED. Settings or code may stop working. No execution test.",
    "zip": "Rebuild a stored ZIP without member metadata. Preserve unselected contents. Check retained members before sharing.",
}


class Refuse(Exception):
    pass


class Residual(Exception):
    pass


def need(test: bool, reason: str = "unsupported_structure") -> None:
    if not test:
        raise Refuse(reason)


def check(test: bool) -> None:
    if not test:
        raise Residual


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalize(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKC", value).casefold() if c.isalnum())


def absent(values: list[str], content: str) -> None:
    text = normalize(content)
    for v in values:
        key = normalize(v)
        check(key and key not in text)


def plan_kind(fmt: str, ext: str) -> str:
    if fmt in IMAGES:
        return "image"
    if fmt in OFFICE:
        return "office"
    if fmt in {"text", "xml"} and ext in TEXT:
        return "text"
    need(fmt in {"pdf", "zip"}, "unsupported_format")
    return fmt


def count(p: dict) -> int:
    return sum(len(p[k]) for k in ("boxes", "omit", "edits", "groups"))


def validate(p: dict) -> None:
    need(type(p) is dict and set(p) == {"format","ext","kind","boxes","omit","groups","edits","targets"})
    kind = p["kind"]
    need(kind == plan_kind(p["format"], p["ext"]))
    for key in ("boxes","omit","groups","edits","targets"):
        need(type(p[key]) is list and len(p[key]) <= 128)
    groups = {"pdf":["flatten"], "image":["metadata"], "office":["properties"]}.get(kind, [])
    need(p["groups"] == groups or (p["format"] == "docx" and p["groups"] == groups+["comments"]))
    need(kind in {"image","pdf"} or not p["boxes"])
    need(kind == "zip" or not p["omit"])
    need(kind in {"text","zip"} or not p["edits"])
    need(count(p) > 0, "empty_selection")
    for row in p["boxes"] + p["edits"]:
        need(type(row) is list and all(type(v) is int and 0 <= v < 2**24 for v in row))
    need(all(len(b) == 5 for b in p["boxes"]) and all(len(e) == 3 for e in p["edits"]))
    need(all(type(i) is int and 1 <= i <= 256 for i in p["omit"]))
    need(len(set(p["omit"])) == len(p["omit"]))
    need(all(type(v) is str and 1 <= len(normalize(v)) and len(v) <= 256 for v in p["targets"]))
    need(re.fullmatch("[a-z0-9]{1,12}", p["ext"]) is not None)
