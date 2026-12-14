"""Read OOXML parts, never evaluate a formula, VBA project, DDE target or relationship."""
import posixpath
import re
from extract import Corrupt, xml, ROOTS


def local(tag):
    return tag.rsplit("}",1)[-1]


def attr(node,name):
    return next((v for k,v in node.attrib.items() if local(k)==name),"")


def texts(node):
    return "".join(x.text or "" for x in node.iter() if local(x.tag) in ("t","delText","instrText"))


def inspect_office(scan,parts:dict,fmt:str,depth:int):
    trees={k:xml(data) for k,(_,data) in parts.items() if k.lower().endswith((".xml",".rels"))}
    primary=next(k for k in ROOTS if k in trees)
    if (local(trees[primary].tag) not in ("document","workbook","presentation") or
            local(trees["[Content_Types].xml"].tag)!="Types"):
        raise Corrupt
    shared=[]
    sheets={}
    if "xl/sharedStrings.xml" in trees:
        shared=[texts(x) for x in trees["xl/sharedStrings.xml"] if local(x.tag)=="si"]
    if fmt=="xlsx":
        rels={x.get("Id"):posixpath.normpath(posixpath.join("xl",x.get("Target",""))).lstrip("/")
              for x in trees.get("xl/_rels/workbook.xml.rels",[])}
        for i,node in enumerate(trees[primary].iter(),1):
            if local(node.tag)!="sheet":
                continue
            target=rels.get(attr(node,"id"))
            if target not in trees:
                scan.issues.add("missing_sheet")
                continue
            context=parts[target][0] | {"sheet":len(sheets)+1}
            sheets[target]=context
            if node.get("state") in ("hidden","veryHidden"):
                scan.note("very_hidden_sheet" if node.get("state")=="veryHidden" else "hidden_sheet",context)
            scan.part(node.get("name",""),context | {"field":"sheet-name"})
    for name,(loc,data) in parts.items():
        if name not in trees:
            if "embeddings/" in name or "media/" in name or name.startswith("docProps/thumbnail"):
                scan.note("embedded_media" if "media/" in name else "embedded_object",loc)
                scan.inspect(data,name.rsplit(".",1)[-1].lower(),loc["member"],depth+1)
            else:
                scan.note("macro_project" if name.lower().endswith("vbaproject.bin") else "uninspected_part",loc)
                scan.issues.add("binary_part")
            continue
        tree=trees[name]
        at=sheets.get(name,loc)
        base=name.split("/")[-1].lower()
        kind="document"
        if name.startswith("docProps/"):
            kind="document_properties"
        elif name.endswith(".rels"):
            kind="relationships"
        elif "comment" in base:
            kind="comments"
        elif base.startswith(("header","footer")):
            kind="header" if base.startswith("header") else "footer"
        elif base.startswith("notesslide"):
            kind="speaker_notes"
        elif name.startswith("ppt/slides/"):
            kind="slide"
            if tree.get("show") in ("0","false"):
                scan.note("hidden_slide",at)
        elif name in sheets:
            kind="worksheet"
        at=at | {"field":kind}
        if kind in ("comments","header","footer","speaker_notes","document_properties"):
            scan.note(kind,at)
        if name=="xl/sharedStrings.xml":
            # Unreferenced entries also matter.
            for i,value in enumerate(shared):
                scan.part(value,at | {"field":"shared-string","index":i})
            continue
        for i,node in enumerate(tree.iter(),1):
            tag=local(node.tag)
            where=at | {"index":i}
            if tag=="Relationship":
                target=node.get("Target","")
                if node.get("TargetMode")=="External" or re.match(r"^[a-z]+:|^//",target,re.I):
                    scan.note("external_relationship",where)
                    scan.part(target,where)
            elif tag in ("vanish","webHidden","del","ins","moveFrom","moveTo"):
                scan.note("hidden_text" if tag in ("vanish","webHidden") else "tracked_change",where)
            elif tag=="definedName":
                scan.note("defined_name",where)
                scan.part(node.get("name","")+"\n"+(node.text or ""),where)
            elif tag=="c" and kind=="worksheet":
                ref=node.get("r","")
                if re.fullmatch(r"[A-Z]{1,3}[0-9]{1,7}",ref):
                    where["cell"]=ref
                value=next((x.text for x in node if local(x.tag)=="v"),"") or ""
                if node.get("t")=="s":
                    if not value.isdigit() or int(value)>=len(shared):
                        raise Corrupt
                    value=shared[int(value)]
                formula=next((x.text for x in node if local(x.tag)=="f"),"") or ""
                scan.part("\n".join((value,texts(node),formula)),where)
            elif tag=="p" or (tag=="comment" and fmt=="xlsx"):
                scan.part(texts(node),where)
            elif node.text and tag not in ("t","delText","instrText","v","f") and kind!="worksheet":
                scan.part(node.text,where)
            for key in ("author","initials","descr","title"):
                value=attr(node,key)
                if value:
                    scan.part(value,where | {"field":key})
        if kind in ("comments","speaker_notes","document_properties","document","header","footer","slide"):
            # Covers comment dialects without paragraphs and property text nodes.
            if not any(local(x.tag)=="p" for x in tree.iter()):
                scan.part("\n".join(tree.itertext()),at)
