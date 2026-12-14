"""Independent inspection of the produced container, streams, pixels and OCR."""
import io
import re
import struct
import zlib
import pikepdf as q
import pypdfium2 as pdfium
from PIL import Image, ImageDraw
from clean_types import check, absent, PIXELS
from clean_visual import frames
from extract import Extraction
from media import recognize


def png(data: bytes) -> Image.Image:
    check(data.startswith(b"\x89PNG\r\n\x1a\n"))
    cursor, names, stream = 8, [], bytearray()
    while cursor < len(data):
        n, tag = struct.unpack_from(">I4s",data,cursor)
        end = cursor+n+8
        check(end+4 <= len(data) and zlib.crc32(data[cursor+4:end]) == struct.unpack_from(">I",data,end)[0])
        names.append(tag)
        if tag == b"IDAT":
            stream.extend(data[cursor+8:end])
        if tag == b"IEND":
            check(n == 0)
        cursor = end+4
    check(names[0] == b"IHDR" and names[-1] == b"IEND" and set(names[1:-1]) == {b"IDAT"})
    z = zlib.decompressobj()
    raw = z.decompress(stream, PIXELS*5+1)
    check(z.eof and not z.unused_data and not z.unconsumed_tail)
    with Image.open(io.BytesIO(data),formats=["PNG"]) as im:
        check(im.mode in ("RGB","RGBA") and im.width*im.height <= PIXELS and not im.info and not im.getexif())
        check(len(raw) == im.height*(im.width*len(im.getbands())+1))
        return im.copy()


def inspect_pdf(data: bytes, targets: list) -> list:
    check(data.count(b"startxref") == 1 and data.rstrip().endswith(b"%%EOF"))
    rows = []
    with q.open(io.BytesIO(data),attempt_recovery=False) as doc:
        check(not doc.is_encrypted and set(doc.Root.keys()) == {"/Type","/Pages"})
        check(set(doc.trailer.keys()) <= {"/Root","/Size","/ID"} and not doc.attachments)
        check(1 <= len(doc.pages) <= 12 and len(doc.objects) == 2+3*len(doc.pages))
        check(set(doc.Root.Pages.keys()) == {"/Type","/Kids","/Count"})
        total = 0
        for pg in doc.pages:
            check(set(pg.obj.keys()) == {"/Parent","/Type","/MediaBox","/Resources","/Contents"})
            check(set(pg.Resources.keys()) == {"/XObject"} and set(pg.Resources.XObject.keys()) == {"/Im"})
            img = pg.Resources.XObject.Im
            check(set(img.keys()) == {"/Type","/Subtype","/Width","/Height","/BitsPerComponent","/ColorSpace","/Filter","/Length"})
            check(img.Type == q.Name.XObject and img.Subtype == q.Name.Image and img.ColorSpace == q.Name.DeviceRGB
                  and img.BitsPerComponent == 8 and img.Filter == q.Name.FlateDecode)
            w,h = int(img.Width),int(img.Height)
            total += w*h
            check(0 < min(w,h) and total <= PIXELS)
            inflater = zlib.decompressobj()
            pixels = inflater.decompress(img.read_raw_bytes(), 3*w*h+1)
            check(inflater.eof and not inflater.unused_data and len(pixels) == w*h*3)
            check(set(pg.Contents.keys()) <= {"/Length","/Filter"})
            commands = pg.Contents.read_bytes()
            check(re.fullmatch(rb"q [0-9.]+ 0 0 [0-9.]+ 0 0 cm /Im Do Q",commands))
            for token in targets:
                check(token.encode() not in pixels and token.encode() not in commands)
            rows.append((w,h,pixels))
        check(not doc.get_warnings())
    return rows


def verify(data: bytes, out: bytes, plan: dict) -> dict:
    is_pdf = plan["kind"] == "pdf"
    targets = plan["targets"]
    images = inspect_pdf(out,targets) if is_pdf else []
    scan = Extraction()
    page_count = 0
    confidence = []
    pdf = pdfium.PdfDocument(out) if is_pdf else None
    try:
        for page_count,(before,size) in enumerate(frames(data,plan["format"]),1):
            expected = before.copy()
            for page,x,y,r,b in plan["boxes"]:
                if page == page_count:
                    check(0 <= x < r <= before.width and 0 <= y < b <= before.height)
                    ImageDraw.Draw(expected).rectangle((x,y,r-1,b-1),fill="black")
            if is_pdf:
                w,h,pixels = images[page_count-1]
                check((w,h) == before.size and pixels == expected.tobytes())
                page = pdf[page_count-1]
                check(all(abs(a-b) < .001 for a,b in zip(size,page.get_size())))
                text = page.get_textpage()
                check(text.count_chars() == 0)
                text.close()
                bitmap = page.render(scale=2)
                actual = bitmap.to_pil().convert("RGB")
                bitmap.close()
                page.close()
            else:
                actual = png(out)
            check(actual.size == before.size and actual.mode == before.mode and actual.tobytes() == expected.tobytes())
            words = recognize(scan, actual, {"page":page_count})
            absent(targets, words)
            confidence.append(scan.ocr[-1]["location"]["ocr_confidence"])
        check(not is_pdf or page_count == len(images) == len(pdf))
        check(all(1 <= row[0] <= page_count for row in plan["boxes"]))
        return {"pages":page_count,"confidence":confidence}
    finally:
        if pdf is not None:
            pdf.close()
