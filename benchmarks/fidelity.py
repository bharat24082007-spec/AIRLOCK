"""Outside the shipping application. Reopen only controlled synthetic benchmark copies."""
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageChops, ImageStat
import json
import io
import sys
import hashlib
import subprocess
import tempfile
import zipfile
import docx
import openpyxl
import pptx
import pikepdf
import re


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(path):
    with tempfile.TemporaryDirectory() as td:
        base=Path(td)/"lab"
        subprocess.run(["pdftoppm","-r","144","-hide-annotations","-singlefile",str(path),str(base)],
                       capture_output=True,timeout=15,check=True)
        with Image.open(base.with_suffix(".ppm")) as im:
            return im.copy()


def contents(path):
    if path.suffix==".docx":
        d=docx.Document(path)
        return [p.text for p in d.paragraphs]+[p.text for s in d.sections for part in (s.header,s.footer) for p in part.paragraphs]
    if path.suffix==".xlsx":
        w=openpyxl.load_workbook(path,keep_links=False)
        return ([(sheet.title,sheet.sheet_state,list(sheet.values)) for sheet in w],
                [(name,a.attr_text) for name,a in w.defined_names.items()])
    d=pptx.Presentation(path)
    return [(s._element.get("show"),[sh.text for sh in s.shapes if sh.has_text_frame],
             s.notes_slide.notes_text_frame.text if s.has_notes_slide else None) for s in d.slides]


def run(src,dest,only):
    rows=json.loads((src/"purify.json").read_text())
    counts=Counter()
    errors=defaultdict(list)
    diffs=[]
    for i,row in enumerate(rows):
        group=row["group"]
        if only and group not in only:
            continue
        before=src/row["name"]
        assert before.resolve().parent==src.resolve() and before.stem==f"{i:03d}"
        marker=row.get("target","")
        proof=dest/(before.stem+".receipt.json")
        if group in ("cancel","refuse"):
            assert not proof.exists()
            continue
        if not proof.is_file():
            errors["missing_export"].append(i)
            continue
        receipt=json.loads(proof.read_text())
        after=dest/(before.stem+"."+receipt["format"])
        assert after.resolve().parent==dest.resolve()
        try:
            assert receipt["exported"] and receipt["disk_reverified"]
            assert sha(before)==receipt["original_sha256"] and sha(after)==receipt["output_sha256"]
            assert not marker or marker not in proof.read_text()
            counts["matching_receipts"]+=1
            if group in ("image","metadata"):
                with Image.open(before) as raw, Image.open(after) as actual:
                    expected=ImageOps.exif_transpose(raw)
                    assert expected.size==actual.size and expected.mode==actual.mode
                    if marker:
                        rect=(88,0,200,1080) if row["rotate"] else (0,20,1080,132)
                        expected.paste("black",rect)
                    assert expected.tobytes()==actual.tobytes()
                    counts["orientation_changed"]+=int(raw.size!=expected.size)
                    counts["with_alpha"]+=int(actual.mode=="RGBA")
                    counts["decoded_pixels"]+=actual.width*actual.height
            elif group=="pdf":
                with pikepdf.open(after) as pdf:
                    assert len(pdf.pages)==1 and not pdf.attachments
                    assert list(pdf.pages[0].MediaBox)==[0,0,620,240]
                    for obj in pdf.objects:
                        if isinstance(obj,pikepdf.Stream):
                            assert marker.encode() not in obj.read_bytes()
                actual=render(after)
                original=render(before)
                assert actual.size==original.size==(1240,480)
                assert actual.crop((5,5,1235,359)).getbbox() is None
                diff=ImageChops.difference(actual.crop((0,370,1240,480)),original.crop((0,370,1240,480)))
                diffs.append(round(sum(ImageStat.Stat(diff).mean)/3,4))
                assert min(actual.crop((600,403,1100,470)).getextrema()[0])<100
                counts["revision_sources"]+=int(before.read_bytes().count(b"startxref")>1)
            elif group in ("docx","xlsx","pptx","zip"):
                with zipfile.ZipFile(before) as z,zipfile.ZipFile(after) as cleaned:
                    assert cleaned.testzip() is None
                    assert not any(marker.encode() in cleaned.read(k) for k in cleaned.namelist())
                    if group=="zip":
                        keep=z.namelist()[-1]
                        assert z.read(keep)==cleaned.read(keep)
                        assert len(cleaned.namelist())==1+row["replace"]
                        counts["nested_intact"]+=int(keep.endswith(".zip"))
                    else:
                        assert contents(before)==contents(after)
                        if row["comments"]:
                            assert "word/comments.xml" not in cleaned.namelist()
                            counts["comments_removed"]+=1
            else:
                codec="utf-16" if before.read_bytes().startswith(b"\xff\xfe") else "utf8"
                old=before.read_bytes().decode(codec)
                value=after.read_bytes().decode(codec)
                assert marker in old and old.replace(marker,"AIRLOCK_REMOVED")==value
            counts[group]+=1
        except Exception as err:
            errors[group+"_"+type(err).__name__].append(i)
    if counts["metadata"]+counts["image"]:
        paths=[str(dest/(Path(row["name"]).stem+".png")) for row in rows if row["group"] in ("metadata","image")
               and (dest/(Path(row["name"]).stem+".png")).exists()]
        tags=json.loads(subprocess.check_output(["exiftool","-j","-EXIF:all","-IPTC:all","-XMP:all","-PNG:Author",
                  "-PNG:Comment","-PNG:Description",*paths],stderr=subprocess.DEVNULL,timeout=60))
        assert len(tags)==len(paths) and all(set(row)=={"SourceFile"} for row in tags)
        counts["exiftool_clean"]=len(tags)
    return dict(checks=counts,failures=errors,poppler_footer_mean_abs_error_max=max(diffs,default=None))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:]),indent=2))
