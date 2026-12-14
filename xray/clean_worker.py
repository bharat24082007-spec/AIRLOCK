"""Only bytes cross this boundary. Workers never receive publication paths."""
import base64
import json
from clean_types import MAX, CHECKS, need, check, digest, count, validate, Refuse, absent
from extract import identify


def encode(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def run(role: str, data: bytes) -> dict:
    try:
        header,body = data.split(b"\n",1)
        request = json.loads(header)
        n = request["size"]
        src,out = body[:n],body[n:]
        p = request["plan"]
        kind = p["kind"]
        if role == "preview":
            if kind not in ("image","pdf"):
                from extract import Extraction
                scan=Extraction()
                scan.inspect(src,p["ext"])
                return {"excerpt":"\n".join(text[:2000] for _,text in scan.parts[:40])[:12000]}
            from clean_visual import preview
            im,size,total,boxes = preview(src,p["format"],request["page"],request["suggest"])
            return dict(rgb=encode(im.tobytes()),size=size,preview=list(im.size),pages=total,boxes=boxes)
        validate(p)
        if role == "build":
            if kind in ("image","pdf"):
                from clean_visual import transform
                result = transform(src,p)
            elif kind == "text":
                from clean_text import replace
                result = replace(src,p["ext"],p["edits"])
            else:
                from clean_package import office,rebuild
                result = (office if kind=="office" else rebuild)(src,p)
            need(0 < len(result) <= MAX, "output_limit")
            return dict(blob=encode(result),sha=digest(result),count=count(p))
        check(role=="verify" and 0 < len(out) <= MAX)
        readings = {"pages":0,"confidence":[]}
        if kind in ("image","pdf"):
            from verify_visual import verify
            readings = verify(src,out,p)
        elif kind == "text":
            from clean_text import verify_edit,decode
            verify_edit(src,out,p["ext"],p["edits"])
            absent(p["targets"],decode(out)[0])
        else:
            from clean_package import verify_office,verify_zip
            (verify_office if kind=="office" else verify_zip)(src,out,p)
        return dict(checks=CHECKS[kind],sha=digest(out),count=count(p),**readings)
    except Refuse as e:
        return {"error":str(e)}
    except Exception:
        return {"error":"verification_failed" if role=="verify" else "unsupported_structure"}
