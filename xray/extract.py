"""One bounded, in-memory extraction. No path from a document is opened."""
import io
import re
import stat
import time
import zipfile
from pathlib import PurePosixPath
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

MIB = 1 << 20
FORMATS = {"pdf": "pdf", "jpeg": "jpeg", "jpg": "jpeg", "png": "png", "tif": "tiff",
           "tiff": "tiff", "webp": "webp", "zip": "zip", "docx": "docx", "xlsx": "xlsx",
           "pptx": "pptx", "xml": "xml", "doc": "legacy", "xls": "legacy", "ppt": "legacy"}
TEXT = set("txt json jsonl yaml yml toml ini cfg conf env py js jsx ts tsx java c h cpp cc hpp sh bash sql log ps1 md csv".split())
ROOTS = {"word/document.xml": "docx", "xl/workbook.xml": "xlsx", "ppt/presentation.xml": "pptx"}


class Limit(Exception):
    pass


class Corrupt(Exception):
    pass


class Encrypted(Exception):
    pass


def xml(data: bytes):
    if len(data) > 2*MIB:
        raise Limit
    return ElementTree.fromstring(data, forbid_dtd=True, forbid_entities=True, forbid_external=True)


def identify(data: bytes) -> str:
    for signature, fmt in ((b"%PDF-", "pdf"), (b"\xff\xd8", "jpeg"), (b"\x89PNG", "png"),
                           (b"II*\0", "tiff"), (b"MM\0*", "tiff"), (b"PK\x03\x04", "zip"),
                           (b"PK\x05\x06", "zip"), (b"PK\x07\x08", "zip"),
                           (bytes.fromhex("d0cf11e0a1b11ae1"), "legacy")):
        if data.startswith(signature):
            return fmt
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith((b"MZ", b"\x7fELF", b"GIF8", b"Rar!", b"7z\xbc\xaf", b"\x1f\x8b")):
        return "unsupported"
    if zipfile.is_zipfile(io.BytesIO(data)):
        return "zip"
    if b"%PDF-" in data[:1024]:
        return "pdf"
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "text"
    if b"\0" in data[:8192]:
        return "unsupported"
    if data.lstrip(b"\xef\xbb\xbf \t\n\r").startswith((b"<?xml",b"<!DOCTYPE")):
        return "xml"
    return "text"


class Extraction:
    def __init__(self):
        self.items = []
        self.parts = []
        self.notes = []
        self.issues = set()
        self.used = self.entries = self.characters = self.pixels = 0
        self.times = {}
        self.versions = {}
        self.ocr = []
        self.api = None

    def note(self, kind: str, at: dict, confidence="structural", sensitivity="review"):
        if len(self.notes) >= 400:
            raise Limit
        self.notes.append(dict(category=kind, location=at, confidence=confidence, sensitivity=sensitivity))

    def part(self, text: str, at: dict):
        if not text or not text.strip():
            return
        self.characters += len(text.encode("utf8"))
        if len(self.parts) >= 300 or self.characters > 512*1024:
            raise Limit
        if "\0" in text:
            self.issues.add("encoding")
        self.parts.append((at,text.replace("\0","\n")))

    def inspect(self, data: bytes, ext: str, member="", depth=0):
        fmt = identify(data)
        loc = {"member":member} if member else {}
        item = dict(member=member, format=fmt, size=len(data), status="complete")
        self.items.append(item)
        before = time.perf_counter()
        try:
            if depth > 3:
                raise Limit
            if not data:
                raise Corrupt
            if fmt == "zip":
                self.archive(data, item, loc, depth)
            elif fmt == "pdf":
                from media import pdf
                pdf(self,data,loc)
            elif fmt in ("jpeg","png","tiff","webp"):
                from media import image
                image(self,data,loc,fmt)
            elif fmt == "legacy":
                if "EncryptedPackage".encode("utf-16le") in data:
                    raise Encrypted
                item["status"] = "unsupported"
            elif fmt == "unsupported":
                item["status"] = "unsupported"
            else:
                encoding = "utf-16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"
                try:
                    text = data.decode(encoding)
                except UnicodeError:
                    text = data.decode(encoding,"replace")
                    self.issues.add("encoding")
                if fmt == "xml" or ext == "xml":
                    item["format"]="xml"
                    tree=xml(data)
                    # Preserve physical lines and include comments in standalone XML.
                    # Parsed text and attributes also expose character references.
                    self.part(text,loc | {"field":"xml-source"})
                    self.part("\n".join(tree.itertext()),loc | {"field":"xml-content"})
                    for node in tree.iter():
                        for val in node.attrib.values():
                            self.part(val,loc | {"field":"xml-attribute"})
                else:
                    if ext in FORMATS and data.startswith((b"%PDF",b"PK\x03",b"\x89PN")):
                        raise Corrupt
                    self.part(text,loc)
        except Limit:
            item["status"]="limit"
        except Encrypted:
            item["status"]="encrypted"
        except (Corrupt, zipfile.BadZipFile, ElementTree.ParseError, DefusedXmlException,
                UnicodeError, EOFError, OSError, ValueError, KeyError, IndexError):
            item["status"]="corrupt"
        except MemoryError:
            item["status"]="limit"
        except Exception:
            item["status"]="parser_failure"
        expected = FORMATS.get(ext,"text" if ext in TEXT else "")
        if expected and expected != item["format"] and not (expected=="text" and item["format"]=="xml"):
            try:
                self.note("extension_mismatch",loc)
            except Limit:
                item["status"]="limit"
        if item["status"]!="complete":
            self.issues.add(item["status"])
        item["elapsed_ms"]=round((time.perf_counter()-before)*1000,2)

    def archive(self,data:bytes,item:dict,loc:dict,depth:int):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            files=archive.infolist()
            self.entries+=len(files)
            if self.entries>256:
                raise Limit
            names=set(archive.namelist())
            roots=set(ROOTS)&names
            office=bool(roots and "[Content_Types].xml" in names)
            if office:
                if len(roots)!=1:
                    raise Corrupt
                item["format"]=ROOTS[next(iter(roots))]
            if len(names)!=len(files):
                raise Corrupt
            parts={}
            for i,entry in enumerate(files,1):
                name=entry.orig_filename.replace("\\","/")
                path=PurePosixPath(name)
                member=(loc.get("member","")+"/"+str(i)).lstrip("/")
                at={"member":member}
                if (path.is_absolute() or ".." in path.parts or ":" in name or "\0" in name or
                    stat.S_ISLNK(entry.external_attr>>16) or len(name)>512):
                    self.note("unsafe_member",at)
                    self.items.append(dict(member=member,format="unknown",size=entry.file_size,status="unsafe"))
                    self.issues.add("unsafe_member")
                    continue
                if entry.is_dir():
                    continue
                if entry.flag_bits & 1:
                    self.note("encrypted_member",at)
                    raise Encrypted
                if (entry.file_size>8*MIB or self.used+entry.file_size>32*MIB or
                        entry.file_size>100*max(1,entry.compress_size)):
                    raise Limit
                if entry.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):
                    self.issues.add("unsupported_compression")
                    continue
                with archive.open(entry) as source:
                    value=source.read(entry.file_size+1)
                if len(value)!=entry.file_size:
                    raise Corrupt
                self.used+=len(value)
                if office:
                    parts[name]=(at,value)
                    continue
                lower=path.name.lower()
                if lower==".env" or lower.startswith(".env.") or lower.endswith((".key",".pem",".pfx")) or lower in ("id_rsa","id_ed25519","credentials.json"):
                    self.note("sensitive_filename",at)
                if any(p.startswith(".") for p in path.parts) or entry.external_attr&2:
                    self.note("hidden_member",at)
                if re.search(r"\.(?:pdf|docx?|jpg|txt)\.\w+$|[\u202a-\u202e]|[ .]$",lower):
                    self.note("suspicious_filename",at)
                self.inspect(value,lower.split(".")[-1],member,depth+1)
            if office:
                from office import inspect_office
                inspect_office(self,parts,item["format"],depth)

    def result(self):
        top=self.items[0]
        status=top["status"]
        if status=="complete" and self.issues:
            status="partial"
        top["status"]=status
        return dict(status=status,format=top["format"],items=self.items,notes=self.notes,
                    parts=self.parts,issues=sorted(self.issues),versions=self.versions,times=self.times,ocr=self.ocr)
