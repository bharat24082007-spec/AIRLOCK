"""Read pixels and PDF structures in the disposable parser only."""
import hashlib
import io
import re
import time
import warnings
from pathlib import Path
from PIL import Image, ImageOps, ExifTags, IptcImagePlugin, __version__ as pillow_version
from extract import Limit, Encrypted, Corrupt, xml

Image.MAX_IMAGE_PIXELS=16_000_000
MODEL="7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
META={271:"camera_make",272:"camera_model",305:"software",306:"timestamp",315:"artist",
      270:"description",36867:"timestamp",36868:"timestamp",37510:"comment",42033:"device_serial",
      42037:"lens_serial",42036:"lens_model",42032:"owner",33432:"copyright",34853:"gps",
      40092:"comment",40093:"artist",700:"xmp",33723:"iptc"}


def pixels(scan,w,h):
    if min(w,h)<1 or w*h>16_000_000 or max(w,h)>18000:
        raise Limit
    scan.pixels+=w*h
    if scan.pixels>48_000_000:
        raise Limit


def recognize(scan,im,at):
    start=time.perf_counter()
    import tesserocr
    if scan.api is None:
        folder=Path(__file__).resolve().parent
        # CreateProcessW pins the worker's current directory. Tesseract's
        # narrow Windows path cannot open a Unicode absolute model path.
        if Path.cwd().resolve() != folder or hashlib.sha256((folder/"eng.traineddata").read_bytes()).hexdigest()!=MODEL:
            raise RuntimeError("model unavailable")
        scan.api=tesserocr.PyTessBaseAPI(path=".",lang="eng",psm=tesserocr.PSM.AUTO)
        scan.versions["tesseract"]=tesserocr.tesseract_version().splitlines()[0]
    api=scan.api
    api.SetImage(im.convert("RGB"))
    text=api.GetUTF8Text().strip()
    if not text and im.height<500:
        api.SetPageSegMode(tesserocr.PSM.SINGLE_BLOCK)
        text=api.GetUTF8Text().strip()
        confidence=api.MeanTextConf() if text else 0
        api.SetPageSegMode(tesserocr.PSM.AUTO)
    else:
        confidence=api.MeanTextConf() if text else 0
    api.Clear()
    ms=round((time.perf_counter()-start)*1000,2)
    scan.times["ocr"]=round(scan.times.get("ocr",0)+ms,2)
    loc=at | {"ocr_confidence":confidence}
    scan.ocr.append(dict(location=loc,ms=ms,characters=len(text)))
    if confidence<65:
        scan.issues.add("low_ocr" if text else "no_ocr_text")
    scan.part(text,loc)
    return text


def metadata(scan,im,at):
    def report(key,value):
        loc=at | {"field":key}
        scan.note(key,loc,sensitivity="high" if key in ("gps","device_serial","owner","lens_serial") else "review")
        if key=="xmp" and isinstance(value,(str,bytes)):
            node=xml(value)
            for element in node.iter():
                for tag,data in [(element.tag,element.text),*element.attrib.items()]:
                    if "gps" in tag.lower():
                        scan.note("gps",loc,sensitivity="high")
                    if data:
                        scan.part(data,loc)
        elif isinstance(value,(str,bytes)):
            if isinstance(value,bytes):
                value=value.decode("utf-8","replace").strip("\0")
            scan.part(value,loc)
    exif=im.getexif()
    if exif:
        scan.note("exif",at)
        for group in (exif,exif.get_ifd(34665)):
            for k,v in group.items():
                if k in META:
                    report(META[k],v)
        if 34853 in exif:
            if not exif.get_ifd(34853):
                scan.issues.add("invalid_gps_directory")
        if 513 in exif.get_ifd(ExifTags.IFD.IFD1):
            scan.note("embedded_thumbnail",at)
            scan.issues.add("thumbnail_unread")
    for label,value in im.info.items():
        name=label.lower()
        if "xmp" in name:
            report("xmp",value)
        elif name in ("description","comment","author","creation time","copyright","title","software"):
            report(name.replace(" ","_"),value)
        elif isinstance(value,str):
            report("text_metadata",value)
    iptc=IptcImagePlugin.getiptcinfo(im)
    if iptc:
        scan.note("iptc",at)
        for value in iptc.values():
            for entry in value if isinstance(value,list) else [value]:
                if isinstance(entry,bytes):
                    scan.part(entry.decode("utf8","replace"),at | {"field":"iptc"})


def image(scan,data:bytes,loc:dict,fmt:str):
    scan.versions["pillow"]=pillow_version
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error",Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data),formats=[fmt.upper()]) as probe:
                probe.verify()
            with Image.open(io.BytesIO(data),formats=[fmt.upper()]) as im:
                frames=getattr(im,"n_frames",1)
                if frames>10:
                    raise Limit
                for i in range(frames):
                    im.seek(i)
                    pixels(scan,*im.size)
                    im.load()
                    at=loc | {"frame":i+1}
                    start=time.perf_counter()
                    metadata(scan,im,at)
                    scan.times["metadata"]=round(scan.times.get("metadata",0)+(time.perf_counter()-start)*1000,3)
                    recognize(scan,ImageOps.exif_transpose(im),at)
    except (Image.DecompressionBombWarning,Image.DecompressionBombError):
        raise Limit from None


def pdf(scan,data:bytes,loc:dict):
    import pikepdf as q
    import pypdfium2 as pdfium
    from pypdfium2.version import PYPDFIUM_INFO
    scan.versions.update(pikepdf=q.__version__,pdfium=str(PYPDFIUM_INFO))
    if data.count(b"startxref")>1:
        scan.note("possible_incremental_update",loc,"heuristic")
        scan.issues.add("older_revisions_unread")
    try:
        with q.open(io.BytesIO(data),attempt_recovery=False) as doc:
            if doc.is_encrypted:
                raise Encrypted
            if len(doc.pages)>20 or len(doc.objects)>8000:
                raise Limit
            if not len(doc.pages):
                raise Corrupt
            if doc.docinfo:
                scan.note("pdf_properties",loc)
                for i,(key,val) in enumerate(doc.docinfo.items()):
                    scan.part(str(val),loc | {"field":"pdf-info","index":i+1})
            if "/Metadata" in doc.Root:
                scan.note("xmp",loc)
                tree=xml(doc.Root.Metadata.read_bytes())
                scan.part("\n".join(tree.itertext()),loc | {"field":"xmp"})
                for x in tree.iter():
                    for value in x.attrib.values():
                        scan.part(value,loc | {"field":"xmp"})
            if "/AcroForm" in doc.Root:
                scan.note("form",loc)
            pages={annot.objgen:i for i,p in enumerate(doc.pages,1) for annot in p.obj.get("/Annots",[])}
            for obj in doc.objects:
                if not isinstance(obj,(q.Dictionary,q.Stream)):
                    continue
                at=loc | {"object":obj.objgen[0]}
                if obj.objgen in pages:
                    at["page"]=pages[obj.objgen]
                    scan.note("annotation",at)
                if obj.get("/Subtype")==q.Name.Image:
                    scan.note("embedded_image",at)
                if obj.get("/Type")==q.Name.EmbeddedFile or "/EF" in obj:
                    scan.note("pdf_attachment",at)
                    scan.issues.add("attachment_unread")
                if "/FT" in obj:
                    scan.note("form_field",at)
                if "/Title" in obj and "/Parent" in obj:
                    scan.note("bookmark",at)
                for key in ("/Title","/Contents","/T","/V","/DV","/Subject","/Alt","/URI","/F"):
                    val=obj.get(key)
                    if isinstance(val,q.String):
                        scan.part(str(val),at | {"field":key[1:]})
                for action in [obj,obj.get("/A"),obj.get("/OpenAction")]:
                    if not isinstance(action,(q.Dictionary,q.Stream)):
                        continue
                    if "/JS" in action or action.get("/S")==q.Name.JavaScript:
                        scan.note("javascript",at,sensitivity="high")
                    if "/URI" in action:
                        scan.note("link",at)
                        scan.part(str(action.URI),at | {"field":"link"})
                if any(k in obj for k in ("/A","/AA","/OpenAction")):
                    scan.note("pdf_action",at)
            if doc.get_warnings():
                scan.issues.add("pdf_warnings")
            count=len(doc.pages)
        # No JS engine or form environment initialization.
        with pdfium.PdfDocument(data) as rendered:
            if len(rendered)!=count:
                raise Corrupt
            for index in range(count):
                page=rendered[index]
                at=loc | {"page":index+1}
                w,h=page.get_size()
                pixels(scan,int(w*2+1),int(h*2+1))
                textpage=page.get_textpage()
                if textpage.count_chars()>100000:
                    raise Limit
                content=textpage.get_text_bounded().replace("\r\n","\n")
                scan.part(content,at | {"field":"page-text"})
                bitmap=page.render(scale=2)
                im=bitmap.to_pil().copy()
                visible=recognize(scan,im,at)
                words=lambda s:set(re.findall(r"\w{5,}",s.casefold()))
                if words(content)-words(visible):
                    scan.note("possible_obscured_text",at,"heuristic")
                    scan.issues.add("render_discrepancy")
                if not content.strip() and not visible:
                    scan.issues.add("unreadable_page")
                bitmap.close()
                textpage.close()
                page.close()
    except q.PasswordError:
        raise Encrypted from None
    except (q.PdfError,pdfium.PdfiumError):
        raise Corrupt from None
