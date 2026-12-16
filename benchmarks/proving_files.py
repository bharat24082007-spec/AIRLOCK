"""Fresh synthetic inspection cases. Create fixtures or score masked reports, never both at once."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("text-unicode.txt", "text", "complete", "password", {}),
    ("text-reference.txt", "text", "complete", None, {}),
    ("layer.pdf", "pdf", "complete", "password", {"page": 1}),
    ("image-note.png", "png", "complete", None, {}),
    ("image-print.png", "png", "complete", "password", {}),
    ("table.docx", "docx", "partial", "password", {}),
    ("table-no-thumbnail.docx", "docx", "complete", "password", {}),
    ("nested.zip", "zip", "complete", "password", {"member": "2/1"}),
    ("partial.zip", "zip", "partial", "password", {"member": "1"}),
    ("damaged.pdf", "pdf", "corrupt", None, {}),
    ("unsupported.bin", "unsupported", "unsupported", None, {}),
)


def zipped(members):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, value in members.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            archive.writestr(info, value, compress_type=zipfile.ZIP_DEFLATED)
    return output.getvalue()


def without_thumbnail(path):
    from lxml import etree

    with zipfile.ZipFile(path) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    root_relationships = "_rels/.rels"
    relationships = etree.fromstring(members[root_relationships],
                                     parser=etree.XMLParser(resolve_entities=False, no_network=True))
    thumbnail, = [node for node in relationships if node.get("Type", "").endswith("/metadata/thumbnail")]
    assert thumbnail.get("Target") == "docProps/thumbnail.jpeg"
    del members[thumbnail.get("Target")]
    relationships.remove(thumbnail)
    members[root_relationships] = etree.tostring(relationships)
    return zipped(members)


def generate(directory):
    from docx import Document
    from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
    import pikepdf

    directory.mkdir()
    (directory / "text-unicode.txt").write_bytes(
        "Fictional kiln checklist\n\npassword = LoomArchiveDemo682\nEnd of row.".encode("utf-16"))
    (directory / "text-reference.txt").write_text("Fictional kiln reference: LoomArchiveDemo682", encoding="utf-8")
    with pikepdf.Pdf.new() as pdf:
        first = pdf.add_blank_page(page_size=(610, 400))
        font = pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1,
                                                   BaseFont=pikepdf.Name.Helvetica))
        first.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
        first.Contents = pdf.make_stream(b"BT /F1 14 Tf 25 290 Td (Fictional desk) Tj "
                                        b"0 -22 Td (password = CordDisplayDemo823) Tj ET")
        pdf.save(directory / "layer.pdf", deterministic_id=True)
    image = Image.new("RGB", (940, 250), "white")
    font = ImageFont.load_default(size=40)
    ImageDraw.Draw(image).text((40, 70), "Fictional visitor desk", font=font, fill="black")
    notes = PngImagePlugin.PngInfo()
    notes.add_itxt("Comment", "Synthetic route card")
    notes.add_itxt(
        "XML:com.adobe.xmp",
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" xmlns:exif="http://ns.adobe.com/exif/1.0/" '
        'exif:GPSLatitude="00,00.000N" exif:GPSLongitude="00,00.000E"/>'
        '</rdf:RDF></x:xmpmeta>',
    )
    image.save(directory / "image-note.png", pnginfo=notes)
    ImageDraw.Draw(image).text((40, 140), "password = FinchDemo821", font=font, fill="black")
    image.save(directory / "image-print.png")
    document = Document()
    document.add_heading("Synthetic workshop", 0)
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Station note"
    table.cell(0, 1).text = "password = BellTowerDemo481"
    table_path = directory / "table.docx"
    document.save(table_path)
    (directory / "table-no-thumbnail.docx").write_bytes(without_thumbnail(table_path))
    config = b"password = HarborNoteDemo294"
    (directory / "nested.zip").write_bytes(zipped({"run/info.txt": b"Fictional rehearsal notes",
                                                  "inside.zip": zipped({"stage/check.txt": config})}))
    (directory / "partial.zip").write_bytes(zipped({"credential-note.txt": config, "old.doc":
                                                   bytes.fromhex("d0cf11e0a1b11ae1")}))
    (directory / "damaged.pdf").write_bytes(b"%PDF-1.7\nA deliberately truncated synthetic document.")
    (directory / "unsupported.bin").write_bytes(b"MZ\x00\x00 Synthetic non-executable.")


def qualify(directory):
    sys.path.insert(0, str(ROOT / "xray"))
    from controller import Inspector

    details = {}
    summary = Counter()
    with tempfile.TemporaryDirectory() as tmp:
        inspector = Inspector(Path(tmp) / "activity.sqlite")
        try:
            for name, fmt, status, category, location in CASES:
                path = directory / name
                before = sha256(path.read_bytes()).hexdigest()
                report = inspector.inspect(path)
                findings = report["findings"]
                categories = sorted({f["category"] for f in findings})
                matching = [f for f in findings if f["category"] == category]
                checks = {
                    "format": report["format"] == fmt,
                    "state": report["status"] == status,
                    "target_category": bool(matching) if category else not findings,
                    "original_preserved": report["integrity"] == "verified"
                    and before == sha256(path.read_bytes()).hexdigest() == report["sha256"] == report.get("after_sha256"),
                }
                if location:
                    checks["target_location"] = any(
                        all(f["location"].get(key) == value for key, value in location.items()) for f in matching)
                metadata = {item["category"] for item in report["metadata"]}
                if name == "image-note.png":
                    checks["location_metadata"] = {"gps", "xmp"} <= metadata
                summary.update(key for key, passed in checks.items() if passed)
                details[name] = {"sha256": before, "format": report["format"], "state": report["status"],
                                 "issues": report["issues"], "categories": categories,
                                 "detector_locations": len(findings), "recognized_items": len(report["items"]),
                                 "ocr_characters": sum(sample["characters"] for sample in report["ocr"]),
                                 "metadata": sorted(metadata),
                                 "checks": checks}
        finally:
            inspector.close()
    return {"cases": len(CASES), "passed_checks": summary, "details": details}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("generate", "qualify"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.operation == "generate":
        generate(args.directory)
    else:
        result = qualify(args.directory.resolve())
        print(json.dumps(result, indent=2))
        if any(not all(row["checks"].values()) for row in result["details"].values()):
            sys.exit(1)
