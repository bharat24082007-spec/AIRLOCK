"""Supplement to aggregate results. Check page and structural attribution on generated PDFs."""
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
KINDS = {
    "normal": set(),
    "markup": {"form", "form_field", "annotation", "link", "bookmark"},
    "objects": {"pdf_attachment", "pdf_action", "javascript", "xmp"},
    "obscured": {"possible_obscured_text"},
}


def verify(folder: Path) -> None:
    sys.path.insert(0, str(HERE.parent / "xray"))
    from controller import Inspector

    inspector = Inspector(folder / "events.sqlite")
    try:
        for kind, required in KINDS.items():
            result = inspector.inspect(folder / (kind + ".pdf"))
            fields = {item["category"] for item in result["metadata"]}
            assert required <= fields, sorted(required - fields)
            matches = {item["detector"] for item in result["findings"]
                       if item["category"] == "email" and item["location"].get("page") == 1
                       and item["location"].get("field") == "page-text"}
            assert matches and result["integrity"] == "verified"
            assert result["activity"] == "finished"
            print(kind, result["status"], "email on page 1", sorted(matches), "verified features", sorted(required))
        assert b"@example.invalid" not in (folder / "events.sqlite").read_bytes()
    finally:
        inspector.close()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--inspect":
        verify(Path(sys.argv[2]))
    else:
        sys.path.insert(0, str(HERE))
        from file_cases import pdf

        with tempfile.TemporaryDirectory() as temp:
            for index, name in enumerate(KINDS):
                (Path(temp) / (name + ".pdf")).write_bytes(pdf("demo@example.invalid", name, index))
            subprocess.run([sys.argv[1], "-I", "-B", str(Path(__file__).resolve()), "--inspect", temp], check=True)
