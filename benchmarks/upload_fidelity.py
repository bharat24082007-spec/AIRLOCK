"""Targeted PURIFY regressions for browser sharing. Generates every input locally."""
from pathlib import Path
import io
import sys
import tempfile
import zipfile
import hashlib

import pikepdf
from PIL import Image, ImageCms, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"xray"))
from controller import Inspector
from purify import Operation, choices, output_ext, VERIFIED


def pdf():
    out=io.BytesIO()
    with pikepdf.new() as src:
        font=src.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font,Subtype=pikepdf.Name.Type1,
                                                   BaseFont=pikepdf.Name.Helvetica))
        for i in (1,2):
            page=src.add_blank_page(page_size=(360,240))
            page.Resources=pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
            page.Contents=src.make_stream(
                f"BT /F1 22 Tf 32 115 Td (Public review notes) Tj 0 -35 Td (Approved page {i}) Tj ET".encode())
        src.pages[1].obj.Rotate=90
        src.save(out)
    return out.getvalue()


def image():
    picture=Image.new("RGBA",(900,260),(255,255,255,255))
    picture.putpixel((840,220),(34,155,86,128))
    d=ImageDraw.Draw(picture)
    d.text((20,130),"Sample transparency review",font=ImageFont.truetype("arial.ttf",52),fill="black")
    return picture


def zip_of(entries):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as archive:
        for k,v in entries.items():
            archive.writestr(k,v)
    return buf.getvalue()


def run():
    with tempfile.TemporaryDirectory() as directory:
        folder=Path(directory)
        inspector=Inspector(folder/"events.sqlite")
        def operation(name,blob):
            source=folder/name
            source.write_bytes(blob)
            return Operation(inspector,source,inspector.inspect(source))
        def export(op,plan):
            before=hashlib.sha256(op.path.read_bytes()).digest()
            assert op.run(plan)==VERIFIED,op.reason
            dest=folder/(op.path.stem+"-approved."+output_ext(plan))
            assert op.export(dest),op.reason
            assert hashlib.sha256(op.path.read_bytes()).digest()==before
            return dest
        try:
            op=operation("document.pdf",pdf())
            out=export(op,op.plan)
            with pikepdf.open(out) as document:
                assert len(document.pages)==2
                assert [tuple(p.MediaBox)[2:] for p in document.pages]==[(360,240),(240,360)]
                assert all("/Rotate" not in p.obj for p in document.pages)
            print("PASS two-page rotated PDF rendered to the expected normalized geometry and reopened before export")
            png=io.BytesIO()
            picture=image()
            picture.save(png,format="PNG")
            op=operation("alpha.png",png.getvalue())
            pngout=export(op,op.plan|{"boxes":[[1,0,0,130,95]]})
            with Image.open(pngout) as candidate:
                assert candidate.getpixel((840,220))==(34,155,86,128)
                assert candidate.getpixel((25,25))==(0,0,0,255)
            png=io.BytesIO()
            profile=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
            picture.save(png,format="PNG",icc_profile=profile)
            op=operation("profile.png",png.getvalue())
            assert op.run(op.plan)=="UNSUPPORTED"
            print("PASS transparency preserved outside region and profile-bearing image refused")
            nested=zip_of({"public.txt":b"Retain the public minutes"})
            text=b"APP_PASSWORD=LabOnlyPrima99!\nBACKUP_PASSWORD=SyntheticSecundus83!\n"
            op=operation("collection.zip",zip_of({"configuration.env":text,"nested.zip":nested}))
            edits=[e for e,_ in choices(op.report)]
            assert len(edits)>=2
            # One edit per non-overlapping source span.
            edits=[min((e for e in edits if e[1]>=text.index(b"=")+1 and e[2]==end),key=lambda e:e[2]-e[1])
                   for end in (text.index(b"\n"),len(text)-1)]
            out=export(op,op.plan|{"edits":edits})
            with zipfile.ZipFile(out) as archive:
                assert archive.read("nested.zip")==nested
                assert archive.read("configuration.env").count(b"AIRLOCK_REMOVED")==2
            print("PASS two selected values replaced while a nested archive remained byte-identical")
        finally:
            inspector.close()


if __name__=="__main__":
    run()
