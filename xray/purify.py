"""Controller-owned plan, verification, audit and export state."""
import contextlib
import json
from pathlib import Path
import re
import sqlite3
import threading
import time
import uuid
from datetime import datetime,timezone
from controller import (Child, checkpoint, snapshot, record, ensure_store, Stop, Budget, VERSION,
                        initialize, retention, trim)
from publish import publish, locked
from clean_types import (MAX, VERIFIED, WARN, check, need, validate,
                         plan_kind, digest, Refuse)
from wire import validate_reply


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def choices(report: dict) -> list:
    result=[]
    for f in report["findings"]:
        loc=f["location"]
        member=loc.get("member","0")
        if not member.isdecimal() or set(loc)-{"line","member","field"} or loc.get("field") not in (None,"xml-source"):
            continue
        row=[int(member),f["start"],f["end"]]
        if row not in [a for a,_ in result]:
            result.append((row,f"{f['category']} · line {loc['line']} · {f['rule']} · member {member}"))
    return result


def plan_for(report: dict, path: Path) -> dict:
    fmt=report["format"]
    ext=path.name.lower().rsplit(".",1)[-1]
    if not re.fullmatch("[a-z0-9]{1,12}",ext):
        ext=fmt
    kind=plan_kind(fmt,ext)
    if kind=="text":
        need(report["status"]=="complete","incomplete_source")
    if kind=="office":
        need(ext==fmt,"extension_mismatch")
    return dict(format=fmt,ext=ext,kind=kind,boxes=[],omit=[],edits=[],targets=[],
                groups={"pdf":["flatten"],"image":["metadata"],"office":["properties"]}.get(kind,[]))


def output_ext(p: dict) -> str:
    return {"image":"png","pdf":"pdf","zip":"zip"}.get(p["kind"],p["ext"])


def log_event(database: Path, operation: str, stage: str, ms: float) -> None:
    ensure_store(database)
    with contextlib.closing(sqlite3.connect(database,timeout=.5)) as db,db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        initialize(db)
        trim(db,retention(db)-1)
        decision="exported" if stage=="output_exported" else "review"
        db.execute("""INSERT INTO events
            (id,timestamp,origin,action,category,detector,decision,latency_ms,enforcement,health)
            VALUES(?,?,'local://file','purify','none','purify',?,?,?,?)""",
            (operation+"-"+stage,now(),decision,ms,stage,
             "incomplete" if stage in ("cancelled","failed","partially_verified","unsupported") else "ok"))


class Operation:
    def __init__(self,inspector,path: Path,report: dict,progress=lambda s:None, *, source_bytes:bytes|None=None):
        self.source_bytes=source_bytes
        self.inspector,self.path,self.report=inspector,path,report
        self.progress=progress
        self.cancel=threading.Event()
        self.uid=uuid.uuid4().hex
        self.started=now()
        self.clock=time.perf_counter()
        self.state="new"
        self.blob=b""
        self.output=None
        self.verified_sha=None
        self.stats={}
        self.reason=""
        self.receipt={}
        self.plan=plan_for(report,path)
        self.identity=(report["size"],report["sha256"],*report.get("identity",()))
        need(report["integrity"]=="verified" and len(self.identity)==5,"reinspect_source")
        need(report["status"] in ("complete","partial","encrypted") and 0<report["size"]<=MAX,"input_limit")
        need(report["status"]!="encrypted" or self.plan["kind"]=="zip","encrypted")
        self.event("requested")

    def event(self,stage):
        log_event(self.inspector.db,self.uid,stage,round((time.perf_counter()-self.clock)*1000,2))
        self.progress(stage)

    def read(self):
        if self.source_bytes is not None:
            need(len(self.source_bytes)==self.identity[0] and digest(self.source_bytes)==self.identity[1],"original_changed")
            checkpoint(self.cancel,float("inf"))
            return self.source_bytes
        identity,data=snapshot(self.path,self.cancel,time.perf_counter()+10)
        need(identity==self.identity,"original_changed")
        return data

    def job(self,role,body,out=b"",page=1,suggest=False,p=None):
        end=time.perf_counter()+30
        checkpoint(self.cancel,end)
        plan=p or self.plan
        req=dict(size=len(body),plan=plan,page=page,suggest=suggest,operation=self.uid)
        packet=json.dumps(req,ensure_ascii=False).encode()+b"\n"+body+out
        with contextlib.closing(Child(role)) as child:
            r=child.run(packet,self.cancel,end)
        checkpoint(self.cancel,end)
        return validate_reply(r,role,plan,out)

    def preview(self,page=1,after=False):
        p=self.plan.copy()
        data=self.read()
        if after:
            check(self.blob and digest(self.blob)==self.verified_sha)
            data=self.blob
            p["format"]=output_ext(p)
        return self.job("preview",data,page=page,suggest=not after,p=p)

    def verify(self,src,out):
        result=self.job("verify",src,out)
        check(result["sha"]==digest(out))
        return result

    def run(self,approved:dict) -> str:
        check(self.state=="new")
        self.state="running"
        try:
            p=json.loads(json.dumps(approved))
            validate(p)
            check(all(self.plan[k]==p[k] for k in ("kind","ext","format")))
            available=[row for row,_ in choices(self.report)]
            check(all(e in available and e[0] not in p["omit"] for e in p["edits"]))
            self.plan=p
            self.binding=digest(json.dumps(p,sort_keys=True).encode())
            self.event("approved")
            src=self.read()
            self.event("transformation_started")
            start=time.perf_counter()
            candidate=self.job("build",src)
            self.stats["transform_ms"]=round(1000*(time.perf_counter()-start),2)
            checkpoint(self.cancel,float("inf"))
            self.event("candidate_generated")
            self.event("verification_started")
            t=time.perf_counter()
            proof=self.verify(src,candidate)
            after=dict(findings=[],issues=[],metadata=[],engines=[],times={})
            self.inspector.analyze(candidate,output_ext(p),self.cancel,t+60,lambda _,s:self.progress(s),after)
            self.output=after
            self.stats["verify_ms"]=round(1000*(time.perf_counter()-t),2)
            expected="png" if p["kind"]=="image" else p["format"]
            check(after["format"]==expected and after["items"][0]["size"]==len(candidate))
            self.read()
            checkpoint(self.cancel,float("inf"))
            self.event("original_verified")
            self.verified_sha=digest(candidate)
            self.receipt=dict(operation_id=self.uid,started=self.started,checked=now(),airlock=VERSION,
                original_sha256=self.identity[1],output_sha256=self.verified_sha,
                original_bytes=len(src),output_bytes=len(candidate),original_integrity="verified",
                format=output_ext(p),categories=[p["kind"]]+p["groups"],
                selections={k:len(p[k]) for k in ("boxes","omit","edits","groups","targets")},
                checks=proof["checks"],ocr_confidence=proof["confidence"],pages=proof["pages"],
                input_completeness=self.report["status"],output_completeness=after["status"],
                remaining_findings=len(after["findings"]),remaining_structure=len(after["metadata"]),
                warnings=WARN[p["kind"]],limitations="Selected removals only. Human review required. OCR can miss text.",
                engines=after["versions"]|{d["detector"]:d["version"] for d in after["engines"]}|{"purify":VERSION},
                timings=self.stats,exported=False)
            if after["status"]!="complete" or any(score<65 for score in proof["confidence"]):
                self.reason=','.join(after['issues']) or 'uncertain_ocr'
                self.state="PARTIALLY_VERIFIED"
                self.event("partially_verified")
            else:
                self.event("verification_passed")
                self.blob=candidate
                self.state=VERIFIED
        except Exception as e:
            self.fail(e)
        self.receipt["result"]=self.state
        return self.state

    def fail(self,e):
        self.blob=b""
        self.state="CANCELLED" if isinstance(e,Stop) else "UNSUPPORTED" if isinstance(e,Refuse) else "FAILED"
        self.reason=str(e) if isinstance(e,Refuse) else "budget" if isinstance(e,Budget) else self.state.lower()
        self.receipt.update(result=self.state,exported=False)
        try:
            self.event(self.state.lower())
        except Exception:
            self.reason="activity_unavailable"

    def export(self,destination:Path,authorize=lambda:None) -> bool:
        check(self.source_bytes is None)
        check(self.state==VERIFIED and not self.receipt["exported"])
        self.state="publishing"
        try:
            authorize()
            check(digest(self.blob)==self.verified_sha and digest(json.dumps(self.plan,sort_keys=True).encode())==self.binding)
            self.event("export_requested")
            with locked(self.path,source=True):
                src=self.read()
                def recheck(actual):
                    check(digest(actual)==self.verified_sha)
                    self.verify(src,actual)
                    self.read()
                    checkpoint(self.cancel,float("inf"))
                    authorize()
                publish(destination,self.blob,output_ext(self.plan),recheck)
            self.state=VERIFIED
            self.receipt.update(exported=True,published=now(),disk_reverified=True)
        except Exception as e:
            self.fail(e)
            return False
        try:
            self.event("output_exported")
        except Exception:
            self.reason="published_activity_unavailable"
        return True

    def save_receipt(self,path:Path,authorize=lambda:None):
        check(self.receipt.get("exported") and self.state==VERIFIED)
        ext=path.suffix.lower()
        need(ext in (".json",".txt"))
        text=json.dumps(self.receipt,indent=2) if ext==".json" else "\n".join(
            f"{k.replace('_',' ').title()}    {v}" for k,v in self.receipt.items())
        publish(path,text.encode(),ext[1:],lambda _:authorize())
