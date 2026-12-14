"""Author small synthetic documents for Phase 6 in a fresh directory only."""
import io
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from lxml import etree
import piexif
sys.path.insert(0,str(Path(__file__).parent))
from file_cases import pdf, office, archive, picture
from reportlab.pdfgen import canvas


def presentation(marker: str,i: int) -> bytes:
    # Author a package without printer settings, outside this reader's supported subset.
    data=office("pptx",marker,i)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        parts={name:z.read(name) for name in z.namelist() if not name.endswith(".bin")}
    for name in ("ppt/_rels/presentation.xml.rels","[Content_Types].xml"):
        root=etree.fromstring(parts[name])
        for node in list(root):
            if ".bin" in str(dict(node.attrib)) or node.get("Extension")=="bin":
                root.remove(node)
        parts[name]=etree.tostring(root)
    return archive(list(parts.items()))


def raster(i: int,marker: str,fmt: str,rotate=False) -> bytes:
    im=picture(marker,i)
    draw=ImageDraw.Draw(im)
    draw.text((48,154),"Keep this line",font=ImageFont.truetype("arial.ttf",31),fill="black")
    if fmt=="png" and i%2:
        im=im.convert("RGBA")
        im.putpixel((100,140),(99,20,77,128))
    exif=piexif.dump({"0th":{271:b"Lab",315:b"PrivateCamera",274:6 if rotate else 1},
        "Exif":{42033:b"PrivateSerial",36867:b"2000:01:01 00:00:00"},
        "GPS":{1:b"N",2:((1,1),(0,1),(0,1)),3:b"E",4:((2,1),(0,1),(0,1))}})
    out=io.BytesIO()
    if fmt=="png":
        info=PngImagePlugin.PngInfo()
        info.add_text("Author","Generated Author")
        im.save(out,fmt,exif=exif,pnginfo=info)
    else:
        im.save(out,fmt,exif=exif)
    return out.getvalue()


def revision(data: bytes) -> bytes:
    old=int(data.rsplit(b"startxref",1)[1].split()[0])
    import re
    root=re.search(rb"/Root\s+(\d+)\s+0\s+R",data)[1].decode()
    n=int(re.search(rb"/Size\s+(\d+)",data)[1])
    obj=f"{n} 0 obj\n<< /Author (PrivateRevision) >>\nendobj\n".encode()
    return data+obj+(f"xref\n{n} 1\n{len(data):010d} 00000 n \ntrailer\n<< /Root {root} 0 R /Info {n} 0 R /Size {n+1} /Prev {old} >>\nstartxref\n{len(data)+len(obj)}\n%%EOF\n").encode()


def generate(root: Path):
    root.mkdir()
    rows=[]
    def add(group,ext,data,**kw):
        name=f"{len(rows):03d}.{ext}"
        (root/name).write_bytes(data)
        rows.append(dict(group=group,name=name,**kw))

    for i in range(10):
        marker=f"OfflineOnly{i}Draft!"
        values={"json":json.dumps({"password":marker,"other":i}),"ini":f"[lab]\npassword={marker}\nkeep=yes",
          "env":f"APP_PASSWORD={marker}\nKEEP=1","py":f'password = "{marker}"\nkeep = {i}',
          "toml":f'password = "{marker}"\nkeep = true',"xml":f"<data><password>{marker}</password><keep/></data>",
          "txt":f"Keep this {i}\nMy password is {marker}","log":f"Line {i}\nINFO password={marker}\nEnd",
          "yaml":f"password: {marker}\nkeep: yes","yml":f"api_key: '{marker}'\nkeep: item{i}"}
        for ext,body in values.items():
            if i%2:
                body=body.replace("\n","\r\n")
            add("text",ext,(body+"\n").encode(["utf-8","utf-8-sig","utf-16"][i%3]),target=marker)
    for i in range(40):
        ext=["png","jpeg","webp","tiff"][i%4]
        marker=f"PrivateDemo{i}"
        rot=i%5==0 and ext=="jpeg"
        add("metadata" if i<16 else "image",ext,raster(i,marker,ext,rot),
            target=marker if i>=16 else "",rotate=rot)
    for i in range(36):
        kind=["normal","objects","markup","obscured","scanned","revision"][i%6]
        marker=f"PrivateDemo{i}"
        data=pdf(marker,kind,i)
        if "--blank" not in sys.argv:
            import pikepdf
            updated=io.BytesIO()
            with pikepdf.open(io.BytesIO(data)) as document:
                document.pages[0].contents_add(b"\nBT /F1 20 Tf 310 16 Td (Preserve this footer) Tj ET\n")
                document.save(updated)
            data=updated.getvalue()
        if kind=="revision":
            data=revision(data)
        add("pdf","pdf",data,target=marker,variant=kind)
    for i in range(10):
        for ext in ("docx","xlsx","pptx"):
            raw=presentation("Unchanged note",i) if ext=="pptx" else office(ext,"Unchanged note",i if ext=="docx" else 1+i%2)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                parts={n:z.read(n) for n in z.namelist()}
            tree=etree.fromstring(parts["docProps/core.xml"])
            etree.SubElement(tree,"{http://purl.org/dc/elements/1.1/}description").text=f"PrivateDemo{i}"
            parts["docProps/core.xml"]=etree.tostring(tree)
            add(ext,ext,archive(list(parts.items())),target=f"PrivateDemo{i}",comments=ext=="docx" and i%5==3)
    for i in range(36):
        marker=f"PrivateDemo{i}"
        keep=archive([("safe.txt",f"Keep this {i}")]) if i%2 else b"Keep this line"
        name="child.zip" if i%2 else "keep.txt"
        add("zip","zip",archive([(f"work{i}/.env",f"password={marker}"),(name,keep)]),
            target=marker,replace=i%3==0)
    for fmt,data in [("pdf",pdf("Fixture","encrypted",0)),("png",b"\x89PNG"),
            ("xml",b"<!DOCTYPE a><a/>"),("pptx",office("pptx","Inert",2)),
            ("zip",archive([("../x","x")])),("zip",archive([("a.txt","0"*300000)])),
            ("zip",archive([("a.txt","hi"),("A.txt","demo")])),
            ("bin",b"MZ\0"),("txt",b"a"*(4*1024*1024+1)),("pdf",b"%PDF-broken"),
            ("zip",archive([(f"{i}.txt","x") for i in range(257)])),("doc",bytes.fromhex("d0cf11e0a1b11ae1"))]:
        add("refuse",fmt,data)
    for i in range(4):
        add("cancel","txt",f"my password is UnusedDemo{i}".encode())
    (root/"purify.json").write_text(json.dumps(rows),encoding="utf8")
    print("Created",len(rows),"synthetic files")


if __name__=="__main__":
    generate(Path(sys.argv[1]))
