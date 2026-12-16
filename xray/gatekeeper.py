"""GATEKEEPER metadata-only decisions over bounded, user-selected snapshots."""
import base64
from dataclasses import dataclass, field
import hashlib
import json
import re
import sqlite3
import threading
import time
from pathlib import Path
from contextlib import closing

from controller import Inspector, ensure_store, VERSION
from host import initialize, retention, trim
from model import SECRET
from purify import Operation, choices, now, output_ext, VERIFIED
from pipeline import DEFAULT
from model import policy_file
from host import distinct

PROTOCOL = 3
MAX_FILE = 4 << 20
MAX_BATCH = 8 << 20
MAX_CHUNK = 96 << 10
MAX_FILES = 6
HEX = re.compile(r"[a-f0-9]{64}")
ID = re.compile(r"[a-f0-9]{32}")
EXT = re.compile(r"[a-z0-9]{0,12}")
KNOWN = {"https://chatgpt.com","https://gemini.google.com","https://claude.ai","https://mail.google.com",
         "https://drive.google.com"}
METADATA = {"gps","device_serial","lens_serial","owner","embedded_thumbnail","hidden_text","hidden_sheet",
            "very_hidden_sheet","hidden_slide","speaker_notes","tracked_change","comments","pdf_attachment",
            "external_relationship","javascript","pdf_action","possible_obscured_text","possible_incremental_update",
            "sensitive_filename","unsafe_member","macro_project","binary_part"}


class Rejected(Exception):
    pass


def require(condition):
    if not condition:
        raise Rejected


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def decision_for(report: dict, mode: str) -> str:
    if report["status"] != "complete":
        return "UNABLE_TO_VERIFY"
    if mode == "deny":
        return "BLOCK"
    found = report["findings"]
    if any(f["category"] in SECRET for f in found) or any(
            n["category"] in METADATA or n["sensitivity"] == "high" for n in report["metadata"]):
        return "SANITIZE_REQUIRED"
    if found or report["metadata"]:
        return "BLOCK" if mode == "strict" else "WARN"
    return "ALLOW"


def audit(db, operation, origin, stage, state, start, *, action="upload"):
    require(action in ("upload", "desktop_share"))
    ensure_store(db)
    with closing(sqlite3.connect(db,timeout=.5)) as store,store:
        store.execute("PRAGMA trusted_schema=OFF")
        store.execute("PRAGMA foreign_keys=ON")
        store.execute("PRAGMA secure_delete=ON")
        store.execute("BEGIN IMMEDIATE")
        initialize(store)
        trim(store,retention(store)-1)
        store.execute("""INSERT INTO events
            (id,timestamp,origin,action,category,detector,decision,latency_ms,enforcement,health)
            VALUES(?,?,?,?,'none','gatekeeper',?,?,?,?)""",
            (operation+"-"+stage,now(),origin,action,state,round((time.monotonic()-start)*1000,2),stage,
             "incomplete" if state in ("UNABLE_TO_VERIFY","failed") else "ok"))


@dataclass
class Transfer:
    size: int
    digest: str
    ext: str
    chunks: bytearray = field(default_factory=bytearray)
    index: int = 0
    report: dict | None = None
    alternative: bytes | None = None
    alt_ext: str = ""
    policy: str = "UNABLE_TO_VERIFY"


class Session:
    def __init__(self, root: Path, origin: str, controlled: bool):
        self.db = root/"events.sqlite"
        self.origin = origin
        self.fixture = controlled
        self.rules = root/"upload-policy.json"
        self.inspector = Inspector(self.db)
        self.start = time.monotonic()
        self.cancel = threading.Event()
        self.operation = ""
        self.files: dict[str, Transfer] = {}
        self.seen_transfers: set[str] = set()
        self.policy_id = self.policy_stamp()[0]
        self.granted = False
        self.consumed = False
        self.events = 0

    def policy_stamp(self):
        mode = "standard"
        raw = b"{}"
        if self.rules.exists():
            with self.rules.open("rb") as stream:
                raw = stream.read(4097)
            require(len(raw)<=4096)
            value = json.loads(raw, object_pairs_hook=distinct)
            require(type(value) is dict and all(k in KNOWN and v in ("standard","strict","deny") for k,v in value.items()))
            mode = value.get(self.origin,mode)
        config = policy_file(DEFAULT)
        if self.inspector.detector is not None:
            require(config == self.inspector.detector.cfg)
        effective = json.dumps(config, sort_keys=True, separators=(",", ":")).encode()
        return sha(VERSION.encode()+bytes.fromhex(sha(raw))+effective),mode

    def event(self, stage, state):
        self.events += 1
        audit(self.db,self.operation+"-"+str(self.events),self.origin,stage,state,self.start)

    def close(self):
        try:
            if self.operation and not self.cancel.is_set():
                self.event("connection_closed","review" if self.granted else "cancelled")
        finally:
            self.cancel.set()
            self.inspector.close()

    def handle(self, req):
        require(type(req) is dict and type(req.get("op")) is str)
        name = req["op"]
        fields = {"open": "", "begin":"file size sha ext", "chunk":"file seq length data",
                  "inspect":"file","remove":"file","sanitize":"file edits boxes omit comments",
                  "read":"file seq","approve":"selection policy action", "consume":"", "released":"", "cancel":""}
        require(name in fields and set(req)=={"op","operation"}|set(fields[name].split()))
        op = req["operation"]
        require(type(op) is str and ID.fullmatch(op))
        if name=="open":
            require(not self.operation)
            self.operation=op
            self.event("selection_initiated","ready")
            return {"policy":self.policy_id,"origin":self.origin,"version":VERSION}
        require(op==self.operation and time.monotonic()-self.start<300 and not self.cancel.is_set())
        require(not self.granted or name in ("consume","released","cancel"))
        if name=="cancel":
            self.event("cancelled","cancelled")
            self.cancel.set()
            return {}
        if name=="approve":
            return self.approve(req)
        if name=="consume":
            require(self.granted and self.fixture and not self.consumed and self.policy_stamp()[0]==self.policy_id)
            self.consumed=True
            return {}
        if name=="released":
            require(self.granted and self.consumed and self.fixture)
            self.event("released_to_page","released")
            self.cancel.set()
            return {}
        key=req["file"]
        require(type(key) is str and ID.fullmatch(key))
        if name=="begin":
            require(key not in self.seen_transfers and len(self.files)<MAX_FILES and len(self.seen_transfers)<48)
            size=req["size"]
            require(type(size) is int and 0<size<=MAX_FILE and size+sum(f.size for f in self.files.values())<=MAX_BATCH)
            require(type(req["sha"]) is str and HEX.fullmatch(req["sha"]) and type(req["ext"]) is str and EXT.fullmatch(req["ext"]))
            self.seen_transfers.add(key)
            self.files[key]=Transfer(size,req["sha"],req["ext"])
            return {}
        require(key in self.files)
        item=self.files[key]
        if name=="remove":
            del self.files[key]
            return {}
        if name=="chunk":
            require(item.report is None and type(req["seq"]) is int and req["seq"]==item.index)
            n=req["length"]
            require(type(n) is int and n==min(MAX_CHUNK,item.size-len(item.chunks)) and n>0)
            require(type(req["data"]) is str and len(req["data"])==4*((n+2)//3))
            payload=base64.b64decode(req["data"],validate=True)
            require(len(payload)==n and base64.b64encode(payload).decode()==req["data"])
            item.chunks.extend(payload)
            item.index+=1
            return {"bytes":len(item.chunks)}
        if name=="inspect":
            require(item.report is None and len(item.chunks)==item.size and sha(item.chunks)==item.digest)
            require(self.policy_stamp()[0]==self.policy_id)
            self.event("inspection_started","review")
            item.report=self.inspect(bytes(item.chunks),item.ext)
            policy_started=time.perf_counter()
            item.policy=self.decision(item.report)
            item.report['times']['policy']=round(1000*(time.perf_counter()-policy_started),3)
            if item.policy not in ("ALLOW","WARN"):
                self.event("original_held",item.policy)
            self.event("inspection_completed",item.policy)
            return self.public(item.report,item.policy,item.digest)
        require(item.report is not None)
        if name=="sanitize":
            return self.sanitize(item,req)
        require(name=="read" and item.alternative is not None and type(req["seq"]) is int)
        index=req["seq"]*MAX_CHUNK
        require(0<=index<len(item.alternative))
        return {"data":base64.b64encode(item.alternative[index:index+MAX_CHUNK]).decode()}

    def inspect(self,data,ext):
        report=dict(findings=[],metadata=[],issues=[],engines=[],times={},status="parser_failure",format="unknown")
        try:
            self.inspector.analyze(data,ext,self.cancel,time.perf_counter()+55,lambda *_:None,report)
        except Exception:
            report.update(status="parser_failure",issues=["inspection_failed"])
        return report

    def decision(self,report):
        stamp,mode=self.policy_stamp()
        if stamp!=self.policy_id:
            return "UNABLE_TO_VERIFY"
        return decision_for(report,mode)

    def public(self,r,result,digest):
        return dict(format=r["format"],status=r["status"],policy=result,sha=digest,
            issues=r["issues"],engines=[{k:d[k] for k in ("detector","version","result")} for d in r["engines"]],
            findings=[{k:f[k] for k in ("category","detector","rule","sensitivity","confidence")} for f in r["findings"][:80]],
            metadata=[item["category"] for item in r["metadata"][:100]],
            choices=[label for _,label in choices(r)[:128]],
            members=[i["member"] for i in r.get("items",[]) if i["member"] and i["member"].isdecimal()],
            timings=r["times"])

    def sanitize(self,item,req):
        item.alternative=None
        self.event("sanitization_requested","review")
        try:
            require(type(req["edits"]) is list and len(req["edits"])<=128 and type(req["comments"]) is bool)
            selected=choices(item.report)[:128]
            require(all(type(k) is int and 0<=k<len(selected) for k in req["edits"]))
            report=item.report | {"integrity":"verified","size":item.size,"sha256":item.digest,"identity":(0,0,0)}
            transform=Operation(self.inspector,Path("selected."+item.ext),report,source_bytes=bytes(item.chunks))
            plan=transform.plan | {"edits":[selected[k][0] for k in req["edits"]],"omit":req["omit"],"boxes":req["boxes"]}
            if req["comments"]:
                plan["groups"]=[*plan["groups"],"comments"]
            result=transform.run(plan)
            require(result==VERIFIED and transform.output is not None)
            blob=transform.blob
            require(self.decision(self.review_verified_copy(transform))=="ALLOW")
            require(0<len(blob)<=MAX_FILE and len(blob)+sum(len(f.alternative or b"") for f in self.files.values())<=MAX_BATCH)
            reply={"verified":True,"size":len(blob),"ext":output_ext(plan),"sha":sha(blob),
                   "report":self.public(transform.output,"ALLOW",sha(blob))}
            self.event("verification_passed","ALLOW")
            require(not self.cancel.is_set() and time.monotonic()-self.start<300 and self.policy_stamp()[0]==self.policy_id)
            item.alt_ext=reply["ext"]
            item.alternative=blob
            return reply
        except Exception:
            self.event("verification_failed","UNABLE_TO_VERIFY")
            return {"verified":False}

    @staticmethod
    def review_verified_copy(operation):
        """Only exclude expected artifacts proved by the independent transformation verifier."""
        report=operation.output.copy()
        kind=operation.plan["kind"]
        if kind=="text":
            approved_ranges=set()
            delta=0
            for _, a, b in sorted(operation.plan["edits"]):
                start=a+delta
                end=start+len("AIRLOCK_REMOVED")
                approved_ranges.add((start,end))
                delta += len("AIRLOCK_REMOVED") - (b-a)
            report["findings"]=[finding for finding in report["findings"] if
                (finding.get("start"),finding.get("end")) not in approved_ranges or
                set(finding["location"])-{"line","field"} or
                finding["location"].get("field") not in (None,"xml-source")]
        elif kind in ("pdf","office"):
            expected="embedded_image" if kind=="pdf" else "document_properties"
            report["metadata"]=[note for note in report["metadata"] if note["category"]!=expected]
        return report

    def approve(self,req):
        require(req["policy"]==self.policy_id==self.policy_stamp()[0])
        require(req["action"]==("attach" if self.fixture else "local_export"))
        rows=req["selection"]
        require(type(rows) is list and 0<len(rows)<=MAX_FILES and (self.fixture or len(rows)==1))
        seen=set()
        total=0
        override=False
        for row in rows:
            require(type(row) is dict and set(row)=={"file","sha","output","override"})
            key=row["file"]
            require(type(key) is str and key in self.files and key not in seen)
            seen.add(key)
            item=self.files[key]
            require(type(row["output"]) is bool and type(row["override"]) is bool and item.report is not None)
            if row["output"]:
                require(item.alternative is not None and row["sha"]==sha(item.alternative) and not row["override"])
                total+=len(item.alternative)
            else:
                require(item.policy=="ALLOW" and not row["override"] or item.policy=="WARN" and row["override"])
                require(row["sha"]==item.digest==sha(item.chunks) and len(item.chunks)==item.size)
                total+=item.size
                override |= row["override"]
        require(total<=MAX_BATCH)
        self.event("approved_override" if override else "approved","review")
        require(not self.cancel.is_set() and time.monotonic()-self.start<300 and self.policy_stamp()[0]==self.policy_id)
        self.granted=True
        return {"approved":True}
