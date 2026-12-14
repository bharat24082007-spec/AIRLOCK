"""In-memory ZIP and OOXML writers. No filesystem extraction or relationship I/O."""
import io
import posixpath
import re
import stat
import unicodedata
import zipfile
from lxml import etree
from clean_types import need, check, absent, MAX, TEXT
from clean_text import decode, replace, verify_edit, syntax
from extract import xml, identify, ROOTS

PROPS = {"docProps/core.xml","docProps/custom.xml"}
REMOVE = {"commentRangeStart","commentRangeEnd","commentReference"}
COMMENTS = "word/comments.xml"


def name_key(name: str) -> str:
    need(0 < len(name) <= 240 and "\\" not in name and not re.search(r'[:*?"<>|\x00-\x1f\u202a-\u202e]',name), "unsafe_member")
    for part in name.rstrip("/").split("/"):
        need(part and part[-1] not in " ." and not re.fullmatch(r"(?i)(?:aux|nul|con|prn|com\d|lpt\d)(?:\..*)?",part), "unsafe_member")
    return unicodedata.normalize("NFKC",name.rstrip("/")).casefold()


def unpack(data: bytes, omit=(), depth=0, budget=None) -> dict:
    need(depth <= 3)
    if budget is None:
        budget = [256, 16 << 20]
    result, seen = {}, set()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        rows = z.infolist()
        budget[0] -= len(rows)
        need(budget[0] >= 0 and all(1 <= i <= len(rows) for i in omit), "archive_limit")
        for i,row in enumerate(rows,1):
            name = row.orig_filename
            key = name_key(name)
            mode = row.external_attr >> 16
            need(key not in seen and stat.S_IFMT(mode) in (0,stat.S_IFDIR,stat.S_IFREG)
                 and not row.external_attr & 0x400, "unsafe_member")
            seen.add(key)
            if i in omit:
                continue
            need(not row.flag_bits & 1 and row.compress_type in (0,8), "encrypted_or_compression")
            budget[1] -= row.file_size
            need(0 <= row.file_size <= MAX and budget[1] >= 0 and row.file_size <= 100*max(row.compress_size,1), "archive_limit")
            value = z.read(row)
            need(len(value) == row.file_size and (not row.is_dir() or not value))
            result[name] = (i,value)
    need(result, "empty_archive")
    return result


def pack(parts: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
        for name,data in parts.items():
            info = zipfile.ZipInfo(name)
            z.writestr(info,data)
    return buf.getvalue()


def graph(parts: dict, fmt: str) -> None:
    need("[Content_Types].xml" in parts and "_rels/.rels" in parts)
    roots = [k for k in ROOTS if k in parts]
    need(len(roots) == 1 and ROOTS[roots[0]] == fmt)
    types = xml(parts["[Content_Types].xml"])
    need(types.tag.endswith("}Types"))
    overrides = {r.get("PartName","").lstrip("/"):r.get("ContentType") for r in types if r.tag.endswith("}Override")}
    defaults = {r.get("Extension"):r.get("ContentType") for r in types if r.tag.endswith("}Default")}
    need(set(overrides) <= set(parts) and roots[0] in overrides)
    main = False
    for name,data in parts.items():
        if name.endswith("/") or name == "[Content_Types].xml":
            continue
        need(overrides.get(name) or defaults.get(name.rsplit(".",1)[-1]))
        need(not re.search(r"(?i)signature|vbaproject|embeddings/|activex|externallinks/|\.bin$",name), "active_or_signed_package")
        if name.endswith(".xml"):
            xml(data)
        if name.endswith(".rels"):
            base = posixpath.dirname(posixpath.dirname(name))
            ids = set()
            for r in xml(data):
                target = r.get("Target","")
                need(r.get("TargetMode","Internal") == "Internal" and not re.search(r"[:\\%?#]",target), "external_relationship")
                to = posixpath.normpath(posixpath.join(base,target)).lstrip("/")
                need(to in parts and r.get("Id") and r.get("Id") not in ids)
                ids.add(r.get("Id"))
                if name == "_rels/.rels" and r.get("Type","").endswith("/officeDocument"):
                    need(to == roots[0])
                    main = True
    need(main)


def office(data: bytes, p: dict) -> bytes:
    parts = {name:value for name,(_,value) in unpack(data).items()}
    graph(parts,p["format"])
    need(PROPS & parts.keys(), "no_properties")
    for name in PROPS & parts.keys():
        root = xml(parts[name])
        need(root.tag.endswith(("}coreProperties","}Properties")))
        from xml.etree.ElementTree import Element, tostring
        parts[name] = tostring(Element(root.tag),encoding="utf-8",xml_declaration=True)
    thumbnails={k for k in parts if k.startswith("docProps/thumbnail.")}
    if thumbnails:
        for name in thumbnails:
            del parts[name]
        for name in ("_rels/.rels","[Content_Types].xml"):
            root=etree.fromstring(parts[name],etree.XMLParser(resolve_entities=False,load_dtd=False,no_network=True))
            for node in list(root):
                if (node.get("Target") or node.get("PartName") or "").lstrip("/") in thumbnails:
                    root.remove(node)
            parts[name]=etree.tostring(root,encoding="UTF-8",xml_declaration=True)
    if "comments" in p["groups"]:
        need(COMMENTS in parts and not any("comment" in k.lower() and k != COMMENTS for k in parts))
        del parts[COMMENTS]
        for name in list(parts):
            if not name.endswith((".xml",".rels")):
                continue
            root = etree.fromstring(parts[name],etree.XMLParser(resolve_entities=False,load_dtd=False,no_network=True))
            changed = False
            for node in list(root.iter()):
                if not isinstance(node.tag,str):
                    continue
                tag = etree.QName(node).localname
                if ((name=="word/document.xml" and tag in REMOVE) or
                    (name=="word/_rels/document.xml.rels" and node.get("Type","").endswith("/comments")) or
                    (name=="[Content_Types].xml" and node.get("PartName")=="/"+COMMENTS)):
                    node.getparent().remove(node)
                    changed = True
            if changed:
                parts[name] = etree.tostring(root,encoding="UTF-8",xml_declaration=True)
    graph(parts,p["format"])
    return pack(parts)


def visible(data: bytes, ignore: bool, thumbnails=()) -> list:
    rows=[]
    for node in xml(data).iter():
        tag=node.tag.rsplit("}",1)[-1]
        if (node.get('Target') or node.get('PartName') or '').lstrip('/') in thumbnails:
            continue
        if ignore and (tag in REMOVE or node.get("PartName")=="/"+COMMENTS or node.get("Type","").endswith("/comments")):
            continue
        rows.append((node.tag,sorted(node.attrib.items()),node.text))
    return rows


def verify_office(src: bytes, out: bytes, p: dict) -> None:
    old,new = [{k:v for k,(_,v) in unpack(blob).items()} for blob in (src,out)]
    graph(new,p["format"])
    remove = "comments" in p["groups"]
    thumbnails={k for k in old if k.startswith('docProps/thumbnail.')}
    check(set(new) == set(old)-thumbnails-({COMMENTS} if remove else set()))
    for name,value in new.items():
        if name in PROPS:
            root=xml(value)
            check(root.tag==xml(old[name]).tag and not len(root) and not root.attrib and not root.text)
        elif name in ("[Content_Types].xml","_rels/.rels") or remove and name in ("word/document.xml","word/_rels/document.xml.rels"):
            check(visible(old[name],remove,thumbnails)==visible(value,False))
        else:
            check(old[name]==value)
    check(pack(new)==out)
    for name in PROPS & new.keys():
        from xml.etree.ElementTree import Element, tostring
        check(new[name]==tostring(Element(xml(old[name]).tag),encoding="utf-8",xml_declaration=True))
    absent(p["targets"],"\n".join(v.decode("utf8","replace") for v in new.values()))


def inventory(parts: dict, depth=0, budget=None) -> list:
    if budget is None:
        budget = [256-len(parts),(16<<20)-sum(len(v) for v in parts.values())]
    text=[]
    for name,value in parts.items():
        text.append(name)
        if name.endswith("/"):
            continue
        fmt=identify(value)
        if fmt=="zip":
            nested = unpack(value,depth=depth+1,budget=budget)
            text.extend(inventory({k:v for k,(_,v) in nested.items()},depth+1,budget))
        else:
            ext = name.lower().split(".")[-1] if "." in name.split("/")[-1] else "txt"
            need(fmt in ("text","xml") and ext in TEXT, "unverifiable_member")
            body=decode(value)[0]
            syntax(body,ext)
            text.append(body)
    return text


def rebuild(src: bytes, p: dict) -> bytes:
    parts={}
    rows=unpack(src,p["omit"])
    need(all(any(i==e[0] for i,_ in rows.values()) for e in p["edits"]))
    for name,(index,value) in rows.items():
        edits=[e for e in p["edits"] if e[0]==index]
        parts[name] = replace(value,name.lower().split(".")[-1],edits) if edits else value
    inventory(parts)
    return pack(parts)


def verify_zip(src: bytes, out: bytes, p: dict) -> None:
    rows=unpack(src,p["omit"])
    actual={k:v for k,(_,v) in unpack(out).items()}
    check(list(rows)==list(actual) and pack(actual)==out)
    targets=list(p["targets"])
    for name,(i,value) in rows.items():
        edits=[e for e in p["edits"] if e[0]==i]
        if edits:
            targets.extend(verify_edit(value,actual[name],name.lower().split(".")[-1],edits))
        else:
            check(value==actual[name])
    absent(targets,"\n".join(inventory(actual)))
