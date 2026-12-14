"""Create synthetic documents only in a newly created disposable directory."""
import io
import json
from pathlib import Path
import stat
import sys
import zipfile
import piexif
import pikepdf as q
from PIL import Image,ImageDraw,ImageFont,PngImagePlugin
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import docx
import xlsxwriter
from pptx import Presentation
from pptx.util import Inches


def picture(text,index=0):
    im=Image.new("RGB",(1080,220),["white","#eaf3fa","#ffffea"][index%3])
    pen=ImageDraw.Draw(im)
    font=ImageFont.truetype(["arial.ttf","calibri.ttf","consola.ttf"][index%3],36+4*(index%4))
    pen.text((32,64),text,fill="#122334",font=font)
    if index%6==5:
        im=im.rotate(2,fillcolor="white")
    return im


def image(text,ext,index):
    out=io.BytesIO()
    kwargs={}
    if ext in ("jpeg","webp"):
        kwargs["exif"]=piexif.dump({"0th":{271:b"Demo Camera",272:b"Unissued"},
            "GPS":{1:b"N",2:((0,1),(0,1),(0,1)),3:b"E",4:((0,1),(0,1),(0,1))},
            "Exif":{36867:b"2001:01:01 00:00:00",42033:b"NO-DEVICE"}})
    if ext=="png":
        png=PngImagePlugin.PngInfo()
        png.add_text("Comment","Synthetic comment")
        kwargs["pnginfo"]=png
    picture(text,index).save(out,format=ext,**kwargs)
    return out.getvalue()


def pdf(text,kind,index):
    stream=io.BytesIO()
    doc=canvas.Canvas(stream,pagesize=(620,240),invariant=1)
    doc.setAuthor("Synthetic test lab")
    doc.setTitle("Controlled draft")
    doc.setFont("Helvetica",21)
    if kind=="scanned":
        doc.drawImage(ImageReader(picture(text,index)),10,60,590,130)
    else:
        doc.drawString(24,140,text)
    if kind=="obscured":
        doc.setFillColorRGB(0,0,0)
        doc.rect(18,123,590,55,fill=1)
    if kind=="markup":
        doc.textAnnotation("Synthetic note",Rect=(40,50,80,80))
        doc.linkURL("https://example.invalid/",(12,30,110,45))
        doc.bookmarkPage("lab")
        doc.addOutlineEntry("Synthetic bookmark","lab")
        doc.acroForm.textfield(name="lab",value="Synthetic form",x=130,y=30)
    doc.save()
    if kind in ("encrypted","objects"):
        out=io.BytesIO()
        with q.open(io.BytesIO(stream.getvalue())) as src:
            if kind=="objects":
                src.attachments["sample.txt"]=b"harmless attachment"
                src.Root.OpenAction=q.Dictionary(S=q.Name.JavaScript,JS=q.String("/* inert */"))
                with src.open_metadata() as meta:
                    meta["dc:description"]="Generated example"
                src.save(out)
            else:
                src.save(out,encryption=q.Encryption(owner="fixture owner",user="nonfunctional test"))
        return out.getvalue()
    return stream.getvalue()


def archive(members):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name,data in members:
            z.writestr(name,data)
    return out.getvalue()


def office(ext,text,i):
    buf=io.BytesIO()
    if ext=="docx":
        d=docx.Document()
        d.core_properties.author="Synthetic"
        p=d.add_paragraph("Practice document")
        if i%5==0:
            run=p.add_run(text)
            run.font.hidden=True
        elif i%5==1:
            d.sections[0].header.paragraphs[0].text=text
        elif i%5==2:
            d.sections[0].footer.paragraphs[0].text=text
        elif i%5==3:
            d.add_comment(p.runs[0],text=text,author="Synthetic")
        else:
            d.core_properties.subject=text
        d.save(buf)
    elif ext=="xlsx":
        d=xlsxwriter.Workbook(buf,{"in_memory":True,"strings_to_urls":False})
        d.add_worksheet("Public")
        s=d.add_worksheet("Lab")
        if i%2: s.very_hidden()
        else: s.hide()
        if i%3==0: s.write_comment(2,1,text)
        elif i%3==1: d.define_name("lab",'="'+text+'"')
        else: s.write_string(i+1,2,text)
        d.close()
    else:
        d=Presentation()
        s=d.slides.add_slide(d.slide_layouts[6])
        if i%2:
            s.notes_slide.notes_text_frame.text=text
        else:
            s._element.set("show","0")
            s.shapes.add_textbox(Inches(1),Inches(2),Inches(6),Inches(2)).text=text
        d.save(buf)
    return buf.getvalue()


def generate(root:Path):
    root.mkdir()
    rows=[]
    def add(group,ext,content,expected="",feature="",status=""):
        name=f"{len(rows):03d}.{ext}"
        (root/name).write_bytes(content)
        rows.append(dict(file=name,group=group,expected=expected,feature=feature,status=status))
    for i,ext in enumerate("txt json yaml toml ini env xml py js ts java c cpp sh sql log".split()):
        for j in range(5):
            email=f"desk{i}-dry@example.invalid"
            values=["Release notes\nNext shift starts at 09:00","Read the configuration reference.",
                    f"my password is NonService.{i}X!",email,"api key is DummyOnly_QA71"]
            value=values[j]
            content={"xml":f"<root><note>{value}</note></root>","json":json.dumps({"note":value}),
                "yaml":"message: "+json.dumps(value),"ini":"[app]\nname="+value,
                "toml":"message = "+json.dumps(value),"env":'NOTE="'+value+'"',
                "py":"# "+value,"js":"// "+value,"ts":"/* "+value+" */",
                "java":"class Draft { /* "+value+" */ }","sql":"-- "+value,
                "sh":"# "+value,"c":"// "+value,"cpp":"/* "+value+" */",
                "log":"INFO 07:15 "+value}.get(ext,value)
            add("text",ext,content.encode(["utf8","utf-16","utf-8-sig"][i%3]),
                ["","","password","email","api_key"][j])
    for i in range(32):
        ext=["jpeg","png","tiff","webp"][i%4]
        value=f"my password is LabFake_{i}!" if i<24 else "Monday morning schedule"
        add("image",ext,image(value,ext,i),"password" if i<24 else "",
            "gps" if ext in ("jpeg","webp") else "comment" if ext=="png" else "")
    for i in range(25):
        kind=["normal","scanned","obscured","markup","objects"][i%5]
        value=f"my password is Disabled_{i}!" if i<20 else "Schedule for next week"
        add("pdf","pdf",pdf(value,kind,i),"password" if i<20 else "",
            {"obscured":"possible_obscured_text","markup":"annotation","objects":"pdf_attachment","scanned":"embedded_image"}.get(kind,""))
    for ext in ("docx","xlsx","pptx"):
        for i in range(10):
            feature={"docx":["hidden_text","header","footer","comments","document_properties"][i%5],
                     "xlsx":"very_hidden_sheet" if i%2 else "hidden_sheet",
                     "pptx":"speaker_notes" if i%2 else "hidden_slide"}[ext]
            add(ext,ext,office(ext,f"my password is OfficeDemo{i}!" if i<8 else "Sample note",i),
                "password" if i<8 else "",feature)
    for i in range(24):
        blob=archive([(f"service{i}/.env",f"password=NoSuchService{i}!" if i<18 else "MODE=offline"),
                      (".config/README","Synthetic data")])
        for n in range(i%3):
            blob=archive([(f"nested{n}.zip",blob)])
        add("zip","zip",blob,"password" if i<18 else "","sensitive_filename")
    for ext,data in [("pdf",b"%PDF-1.7\nbroken"),("png",b"\x89PNG\r\n"),("zip",b"PK\x03\x04broken"),
                     ("xml",b'<broken>'),("xml",b'<!DOCTYPE root><root/>'),("jpg",b'\xff\xd8broken')]:
        add("guard",ext,data,status="corrupt")
    add("guard","pdf",pdf("Synthetic","encrypted",0),status="encrypted")
    add("guard","exe",b"MZ\0\0unsupported",status="unsupported")
    add("guard","doc",bytes.fromhex("d0cf11e0a1b11ae1"),status="unsupported")
    add("guard","txt",b"\xfe\xfc\x80",status="partial")
    add("guard","pdf",b"Simple renamed text",feature="extension_mismatch")
    add("guard","txt",image("Synthetic text","png",1),feature="extension_mismatch")
    add("guard","zip",archive([("../outside.txt","harmless")]),feature="unsafe_member",status="partial")
    link=zipfile.ZipInfo("alias")
    link.external_attr=(stat.S_IFLNK|0o777)<<16
    add("guard","zip",archive([(link,"outside")]),feature="unsafe_member",status="partial")
    add("guard","zip",archive([("large.txt","z"*200000)]),status="limit")
    add("guard","zip",archive([(str(n),b"") for n in range(257)]),status="limit")
    blob=archive([("leaf","harmless")])
    for _ in range(5): blob=archive([("inner.zip",blob)])
    add("guard","zip",blob,status="partial")
    add("guard","bin",b"0"*(16*1024*1024+1),status="limit")
    add("guard","zip",archive([("legacy.doc",bytes.fromhex("d0cf11e0a1b11ae1"))]),status="partial")
    add("guard","txt",b'hello\nworld',status="complete")
    (root/"cases.json").write_text(json.dumps(rows),encoding="utf8")
    print(len(rows),"synthetic cases")


if __name__=="__main__":
    generate(Path(sys.argv[1]))
