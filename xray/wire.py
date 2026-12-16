"""Validate worker frames before using any parse result or candidate data."""
import base64
import json
import re
from clean_types import CHECKS, MAX, check, count, digest, Refuse
from dispatch import DETECTOR_STAGES

REASONS = set("unsupported_structure unsafe_member single_frame_only color_profile signature pixel_limit invalid_selection output_limit no_properties active_or_signed_package external_relationship simple_mapping_only overlap_or_multiline archive_limit encrypted_or_compression empty_archive unverifiable_member verification_failed".split())
FORMATS = set("text xml pdf zip docx xlsx pptx legacy unsupported jpeg png tiff webp unknown".split())
STATES = set("complete partial corrupt unsupported limit parser_failure encrypted".split())
ISSUES = STATES | set("""encoding low_ocr no_ocr_text invalid_gps_directory thumbnail_unread older_revisions_unread
attachment_unread pdf_warnings render_discrepancy unreadable_page missing_sheet binary_part unsafe_member
unsupported_compression finding_limit segmented_text incomplete_detection""".split()) | DETECTOR_STAGES
NOTES = set("""camera_make camera_model software timestamp artist description comment device_serial lens_serial
lens_model owner copyright gps xmp iptc author creation_time title text_metadata exif embedded_thumbnail
possible_incremental_update pdf_properties form annotation embedded_image pdf_attachment form_field bookmark
javascript link pdf_action possible_obscured_text very_hidden_sheet hidden_sheet embedded_media embedded_object
macro_project uninspected_part hidden_slide comments header footer speaker_notes document_properties
external_relationship hidden_text tracked_change defined_name extension_mismatch unsafe_member encrypted_member
sensitive_filename hidden_member suspicious_filename""".split())
FIELDS = NOTES | set("""xml-source xml-content xml-attribute sheet-name document relationships slide worksheet
shared-string initials descr pdf-info page-text Title Contents T V DV Subject Alt URI F""".split())


def location(data: dict) -> None:
    check(type(data) is dict)
    for k, v in data.items():
        if k == "field":
            check(v in FIELDS)
        elif k == "member":
            check(re.fullmatch(r"[0-9/]{1,24}", v))
        elif k == "cell":
            check(re.fullmatch(r"[A-Z]{1,3}[0-9]{1,7}", v))
        else:
            check(k in {"sheet","index","frame","page","object","ocr_confidence"})
            check(type(v) is int and 0 <= v <= (100 if k == "ocr_confidence" else 2**31-1))


def unique(pairs: list) -> dict:
    check(len(dict(pairs)) == len(pairs))
    return dict(pairs)


def response(raw: bytes, role: str, nonce: bytes, sha: str) -> dict:
    packet=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:check(False))
    check(type(packet) is dict and set(packet)=={"id","role","sha","result"})
    check(packet["id"]==nonce.hex() and packet["role"]==role and packet["sha"]==sha)
    r=packet["result"]
    check(type(r) is dict)
    if role in {"parse","detect"}:
        validate_analysis(r,role)
    return r


def label(s: str) -> bool:
    return type(s) is str and bool(re.fullmatch(r"[\w .:/+()@-]{1,160}",s))


def validate_analysis(r: dict, role: str) -> None:
    check(type(r.get("issues")) is list and len(r["issues"]) <= len(ISSUES) and set(r["issues"]) <= ISSUES)
    if role=="parse":
        check(set(r)=={"status","format","items","notes","parts","issues","versions","times","ocr"})
        check(r["status"] in STATES and r["format"] in FORMATS and (r["status"]!="complete" or not r["issues"]))
        check(type(r["items"]) is list and 0 < len(r["items"]) <= 257)
        first=r["items"][0]
        check(first["member"]=="" and first["format"]==r["format"] and first["status"]==r["status"])
        for item in r["items"]:
            check(set(item) <= {"format","status","size","member","elapsed_ms"})
            elapsed = item.get("elapsed_ms", 0)
            check(type(elapsed) in (int, float) and 0 <= elapsed <= 120000)
            check(item["format"] in FORMATS and item["status"] in STATES|{"unsafe"})
            check(type(item["size"]) is int and 0<=item["size"]<=16<<20)
            check(re.fullmatch(r"[\d/]{0,24}",item["member"]) is not None)
        check(type(r["parts"]) is list and len(r["parts"])<=300 and len(r["notes"])<=400)
        check(sum(len(t.encode()) for loc,t in r["parts"] if type(loc) is dict)<=524288)
        check(all(type(loc) is dict and type(t) is str for loc,t in r["parts"]))
        for loc, _ in r["parts"]:
            location(loc)
        check(all(k in {"metadata","ocr"} and type(v) in (float,int) and 0<=v<120000 for k,v in r["times"].items()))
        allowed={"pikepdf":"10.18.4","pdfium":"5.15.2","tesseract":"tesseract 5.5.4","pillow":"13.0.0"}
        check(all(k in allowed and v==allowed[k] for k,v in r["versions"].items()))
        if r["status"]=="complete":
            check(all(item["status"]=="complete" for item in r["items"]))
            if r["format"]=="pdf":
                check({"pikepdf","pdfium","tesseract"} <= r["versions"].keys() and r["ocr"])
            if r["format"] in {"jpeg","png","webp","tiff"}:
                check({"pillow","tesseract"} <= r["versions"].keys() and r["ocr"])
        check(type(r["ocr"]) is list and len(r["ocr"]) <= 400)
        for s in r["ocr"]:
            check(set(s) == {"location","ms","characters"} and type(s["ms"]) in (int,float) and 0<=s["ms"]<=120000)
            location(s["location"])
            check(type(s["location"]) is dict and 0<=s["location"]["ocr_confidence"]<=100 and type(s["characters"]) is int)
        for n in r["notes"]:
            check(set(n)=={"category","location","confidence","sensitivity"} and n["category"] in NOTES)
            check(n["sensitivity"] in {"review", "high"})
            location(n["location"])
            check(type(n["location"]) is dict and n["confidence"] in {"structural","heuristic"})
    else:
        from model import CATEGORIES, VERSION
        check(set(r)=={"findings","issues","engines","chunks"} and type(r["chunks"]) is int and 1<=r["chunks"]<=401)
        check(type(r["findings"]) is list and len(r["findings"])<=500)
        check({e["detector"] for e in r["engines"]}=={"airlock","gitleaks","presidio"})
        versions={"airlock":VERSION,"gitleaks":"8.30.1","presidio":"2.2.366"}
        check(len(r["engines"])==3)
        for engine in r["engines"]:
            if not r["issues"]:
                check(engine["version"]==versions[engine["detector"]] and engine["available"] is True and
                      engine["initialized"] is True and engine["result"] in {"clean","findings"})
        for f in r["findings"]:
            check(f["category"] in CATEGORIES and f["masked"]=="[hidden]" and f["detector"] in {"airlock","gitleaks","presidio"})
            check(label(f["rule"]) and type(f["location"]) is dict and type(f["start"]) is int and type(f["end"]) is int)
            check(0<=f["start"]<f["end"]<=524288)


def validate_reply(r: dict, role: str, plan: dict, out: bytes=b""):
    if set(r)=={"error"} and r["error"] in REASONS:
        if r["error"]=="verification_failed":
            check(False)
        raise Refuse(r["error"])
    if role=="preview":
        if plan["kind"] not in ("image","pdf"):
            check(set(r)=={"excerpt"} and type(r["excerpt"]) is str and len(r["excerpt"])<=12000)
            return r
        check(set(r)=={"rgb","size","preview","pages","boxes"})
        w,h=r["preview"]
        x,y=r["size"]
        check(all(type(v) is int and v>0 for v in (w,h,x,y,r["pages"])) and x*y<=12000000 and w<=1100 and h<=1200 and r["pages"]<=12)
        check(len(r["boxes"])<=100)
        for page,l,t,a,b in r["boxes"]:
            check(all(type(v) is int for v in (page,l,t,a,b)) and 1<=page<=r["pages"] and 0<=l<a<=x and 0<=t<b<=y)
        pixels=base64.b64decode(r["rgb"],validate=True)
        check(len(pixels)==3*w*h)
        return r|{"rgb":pixels}
    check(type(r["count"]) is int and r["count"]==count(plan))
    if role=="build":
        check(set(r)=={"blob","sha","count"})
        blob=base64.b64decode(r["blob"],validate=True)
        check(0<len(blob)<=MAX and digest(blob)==r["sha"])
        return blob
    check(role=="verify" and set(r)=={"checks","sha","count","pages","confidence"})
    check(r["sha"]==digest(out) and r["checks"]==CHECKS[plan["kind"]])
    n=r["pages"]
    check(type(n) is int and len(r["confidence"])==n and all(type(v) is int and 0<=v<=100 for v in r["confidence"]))
    check((1<=n<=12 if plan["kind"]=="pdf" else n==int(plan["kind"]=="image")))
    return r
