"""Decode once per job. New files contain pixels only, never source streams."""
import io
import math
import zlib
from PIL import Image, ImageOps
import pikepdf as q
import pypdfium2 as pdfium
from clean_types import need, PIXELS
from media import recognize
from extract import Extraction


def frames(data: bytes, fmt: str):
    if fmt != "pdf":
        with Image.open(io.BytesIO(data), formats=[fmt.upper()]) as im:
            need(im.width*im.height <= PIXELS and getattr(im, "n_frames", 1) == 1, "single_frame_only")
            need(im.mode in ("RGB", "RGBA", "L") and not im.info.get("icc_profile"), "color_profile")
            mode = "RGBA" if im.mode == "RGBA" or "transparency" in im.info else "RGB"
            im = ImageOps.exif_transpose(im).convert(mode)
            im.info.clear()
            yield im, im.size
        return
    with q.open(io.BytesIO(data), attempt_recovery=False) as doc:
        need(not doc.is_encrypted and 0 < len(doc.pages) <= 12 and len(doc.objects) <= 8000)
        need(not any(k in doc.Root for k in ("/Perms","/DSS","/OCProperties","/Collection")))
        need("/AcroForm" not in doc.Root or "/XFA" not in doc.Root.AcroForm)
        for obj in doc.objects:
            if isinstance(obj, (q.Dictionary,q.Stream)):
                need(obj.get("/FT") != q.Name.Sig and obj.get("/Type") != q.Name.Sig
                     and "/ByteRange" not in obj and "/SigFlags" not in obj, "signature")
        n = len(doc.pages)
    total = 0
    with pdfium.PdfDocument(data) as pdf:
        need(len(pdf) == n)
        for page in pdf:
            size = page.get_size()
            w,h = (math.ceil(x*2) for x in size)
            total += w*h
            need(min(w,h) > 0 and max(w,h) <= 10000 and total <= PIXELS, "pixel_limit")
            bitmap = page.render(scale=2, draw_annots=False)
            result = bitmap.to_pil().convert("RGB")
            need(result.size == (w,h))
            bitmap.close()
            page.close()
            yield result, size


def redacted(im: Image.Image, boxes: list, number: int) -> Image.Image:
    copy = im.copy()
    for page,x,y,r,b in boxes:
        if page == number:
            need(0 <= x < r <= im.width and 0 <= y < b <= im.height, "invalid_selection")
            copy.paste("black", (x,y,r,b))
    return copy


def transform(data: bytes, p: dict) -> bytes:
    out = io.BytesIO()
    if p["kind"] == "image":
        im, _ = next(frames(data, p["format"]))
        redacted(im, p["boxes"], 1).save(out, format="PNG")
    else:
        with q.new() as pdf:
            for i,(im,size) in enumerate(frames(data, "pdf"), 1):
                image = redacted(im, p["boxes"], i)
                page = pdf.add_blank_page(page_size=size)
                stream = pdf.make_stream(zlib.compress(image.tobytes()))
                for key,value in dict(Type=q.Name.XObject, Subtype=q.Name.Image, ColorSpace=q.Name.DeviceRGB,
                                      BitsPerComponent=8, Width=im.width, Height=im.height,
                                      Filter=q.Name.FlateDecode).items():
                    stream["/"+key] = value
                page.Resources = q.Dictionary(XObject=q.Dictionary(Im=stream))
                page.Contents = pdf.make_stream(f"q {size[0]:.6f} 0 0 {size[1]:.6f} 0 0 cm /Im Do Q".encode())
            pdf.save(out, deterministic_id=True, object_stream_mode=q.ObjectStreamMode.disable)
    return out.getvalue()


def preview(data: bytes, fmt: str, page: int, suggest: bool) -> tuple:
    selected = None
    total = 0
    for total,(im,_) in enumerate(frames(data,fmt),1):
        if total == page:
            selected = im
    need(selected is not None)
    boxes = []
    if suggest:
        import tesserocr
        scan = Extraction()
        recognize(scan,selected,{})
        api = scan.api
        api.SetImage(selected.convert("RGB"))
        api.Recognize()
        it = api.GetIterator()
        if it:
            level = tesserocr.RIL.WORD
            for word in tesserocr.iterate_level(it, level):
                rect = word.BoundingBox(level)
                if rect:
                    x,y,r,b = rect
                    boxes.append([page,max(0,x-4),max(0,y-4),min(selected.width,r+4),min(selected.height,b+4)])
                if len(boxes) == 100:
                    break
    size = selected.size
    selected.thumbnail((1100,1200))
    return selected.convert("RGB"), list(size), total, boxes
