"""Local coordinator. No document path enters a worker, activity row or report."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import contextlib
import hashlib
import os
from pathlib import Path
import re
import sqlite3
import stat
import struct
import sys
import threading
import time
import uuid
import win32file
import win32job
import win32security
import pywintypes

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"engine"))
from container_win import Process, FILE_MODULES, checked
from pipeline import DEFAULT, Pipeline
from dispatch import detect
from wire import response, validate_analysis
from host import initialize, history, retention, trim
from model import VERSION, CATEGORIES
from publish import locked
from clean_types import Refuse

MIB=1024*1024
MAX_SOURCE=16*MIB
DEFAULT_DB=Path(os.environ["LOCALAPPDATA"])/"AIRLOCK"/"events.sqlite"
STATES={"complete","partial","unsupported","corrupt","encrypted","limit","cancelled","parser_failure"}


class Stop(Exception):
    pass


class Budget(Exception):
    pass


def checkpoint(cancel:threading.Event,deadline:float):
    if cancel.is_set():
        raise Stop
    if time.perf_counter()>deadline:
        raise Budget


class Child:
    """A process tree with a kill-on-close Job handle. Attach before writing data."""
    def __init__(self,role:str):
        if role not in ("parse","build","verify","preview"):
            raise ValueError
        self.role=role
        self.job=win32job.CreateJobObject(None,"AIRLOCK."+uuid.uuid4().hex)
        info=win32job.QueryInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation)
        base=info["BasicLimitInformation"]
        base["LimitFlags"]=(win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE |
            win32job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS | win32job.JOB_OBJECT_LIMIT_JOB_MEMORY |
            win32job.JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION)
        base["ActiveProcessLimit"]=1
        base["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_PROCESS_TIME
        base["PerProcessUserTimeLimit"]=200_000_000
        info["JobMemoryLimit"]=640*MIB
        win32job.SetInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation,info)
        # The parsing roles have no UI contract or clipboard access.
        ui=win32job.JOB_OBJECT_UILIMIT_HANDLES | win32job.JOB_OBJECT_UILIMIT_READCLIPBOARD | win32job.JOB_OBJECT_UILIMIT_WRITECLIPBOARD
        win32job.SetInformationJobObject(self.job,win32job.JobObjectBasicUIRestrictions,{"UIRestrictionsClass":ui})
        try:
            folder = checked("parsers", HERE, FILE_MODULES)
            self.proc = Process(folder, [str(folder/"python.exe"), "-I", "-B", "-S",
                                        str(folder/"worker.py"), role], job=int(self.job), role=role)
        except BaseException:
            self.job.Close()
            raise

    def exchange(self,data:bytes) -> dict:
        nonce=os.urandom(16)
        sha=hashlib.sha256(data).hexdigest()
        data=nonce+data
        self.proc.stdin.write(struct.pack("<I",len(data))+data)
        self.proc.stdin.flush()
        n,=struct.unpack("<I",self.proc.stdout.read(4))
        if not 0<n<=6*MIB:
            raise Budget
        body = self.proc.stdout.read(n)
        if len(body) != n:
            raise ValueError("truncated worker reply")
        return response(body,self.role,nonce,sha)

    def run(self,data:bytes,cancel:threading.Event,deadline:float) -> dict:
        with ThreadPoolExecutor(max_workers=1) as pool:
            result=pool.submit(self.exchange,data)
            try:
                while not result.done():
                    checkpoint(cancel,deadline)
                    try:
                        return result.result(.04)
                    except TimeoutError:
                        continue
                return result.result()
            except Exception:
                self.close()
                raise

    def close(self):
        if self.job is not None:
            self.job.Close()
            self.job=None
            try:
                self.proc.wait(timeout=4)
            finally:
                self.proc.close()


def ensure_store(database:Path):
    if not database.parent.exists():
        sa=pywintypes.SECURITY_ATTRIBUTES()
        sa.SECURITY_DESCRIPTOR=win32security.ConvertStringSecurityDescriptorToSecurityDescriptor(
            "D:P(A;OICI;FA;;;OW)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)",1)
        win32file.CreateDirectory(str(database.parent),sa)
    for p in (database.parent,database):
        if p.exists() and p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError


def record(database:Path,report:dict,started=False):
    ensure_store(database)
    with contextlib.closing(sqlite3.connect(database,timeout=.4)) as db,db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        initialize(db)
        uid=report["scan_id"]
        if started:
            trim(db,retention(db)-1)
            db.execute("""INSERT INTO events
                (id,timestamp,origin,action,category,detector,decision,latency_ms,enforcement,health)
                VALUES(?,?,'local://file','inspect','none','xray','inspect',0,'started','pending')""",
                (uid,datetime.now(timezone.utc).isoformat(timespec="milliseconds")))
            return
        # Only fixed vocabulary is persisted. Clearing history must not recreate a deleted event.
        labels={f["category"] for f in report["findings"] if f["category"] in CATEGORIES}
        sources={f["detector"] for f in report["findings"] if f["detector"] in ("airlock","gitleaks","presidio")}
        if report["metadata"]:
            labels.add("metadata_or_structure")
        if any(n["category"] in {"gps","device_serial","hidden_text","hidden_sheet","very_hidden_sheet",
                                  "speaker_notes","hidden_slide","exif","tracked_change"} for n in report["metadata"]):
            labels.add("hidden_metadata")
        sources.add("xray")
        updated=db.execute("""UPDATE events SET category=?,detector=?,decision=?,latency_ms=?,enforcement=?,health=?
                              WHERE id=? AND action='inspect'""",
            (",".join(sorted(labels)) or "none",",".join(sorted(sources)),report["risk"],
             report["duration_ms"],report["status"],"ok" if report["status"]=="complete" else "incomplete",uid))
        if updated.rowcount:
            db.execute("INSERT INTO checks VALUES (?,?)",(uid,report["integrity"]))
        return bool(updated.rowcount)


def snapshot(path:Path,cancel:threading.Event,deadline:float,retain=True,*,protected:tuple[Path,...]=()):
    try:
        with locked(path, source=True) as source:
            if protected:
                resolved = path.resolve()
                if any(resolved == internal.resolve() or (internal.exists() and path.samefile(internal))
                       for internal in protected):
                    raise OSError("protected_source")
            info = win32file.GetFileInformationByHandle(source)
            size = (info[5] << 32) | info[6]
            sha = hashlib.sha256()
            chunks = []
            remaining = size
            while remaining:
                checkpoint(cancel, deadline)
                _, chunk = win32file.ReadFile(source, min(MIB, remaining))
                if not chunk:
                    raise OSError("source_changed")
                sha.update(chunk)
                remaining -= len(chunk)
                if retain and size <= MAX_SOURCE:
                    chunks.append(chunk)
            final = win32file.GetFileInformationByHandle(source)
            if final[3:] != info[3:]:
                raise OSError("source_changed")
            file_id = (info[8] << 32) | info[9]
            return (size, sha.hexdigest(), info[4], file_id, info[3].isoformat()), b"".join(chunks)
    except (Refuse, pywintypes.error) as exc:
        raise OSError("source_unavailable") from exc


class Inspector:
    def __init__(self,database:Path=DEFAULT_DB,policy:Path=DEFAULT):
        self.db=database
        self.policy=policy
        self.detector=None
        self.lock=threading.Lock()

    def close(self):
        if self.detector:
            self.detector.close()
            self.detector=None

    def scanner(self) -> Pipeline:
        if self.detector is None:
            self.detector = Pipeline(self.policy)
        return self.detector

    def inspect(self,path:Path,cancel=None,progress=None,timeout=60.0) -> dict:
        if not self.lock.acquire(False):
            raise RuntimeError("one inspection at a time")
        try:
            return self._inspect(path,cancel or threading.Event(),progress or (lambda *_:None),timeout)
        finally:
            self.lock.release()

    def _inspect(self,path,cancel,progress,timeout):
        started=time.perf_counter()
        deadline=started+timeout
        uid=str(uuid.uuid4())
        report=dict(scan_id=uid,version=VERSION,status="parser_failure",format="unknown",size=None,
                    sha256=None,integrity="unverified",engines=[],metadata=[],findings=[],items=[],
                    issues=[],times={},ocr=[],versions={},activity="unavailable")
        source=None
        try:
            progress(5,"Reading and hashing")
            protected=tuple(Path(str(self.db)+suffix) for suffix in ("","-shm","-wal","-journal"))
            source,data=snapshot(path,cancel,deadline,protected=protected)
            report.update(size=source[0],sha256=source[1],identity=source[2:])
            record(self.db,report,True)
            report["activity"]="started"
            if source[0]>MAX_SOURCE:
                raise Budget
            ext=path.name.lower().rsplit(".",1)[-1]
            ext=ext if re.fullmatch("[a-z0-9]{1,12}",ext) else ""
            self.analyze(data,ext,cancel,deadline,progress,report)
        except Stop:
            report["status"]="cancelled"
        except Budget:
            report["status"]="limit"
        except Exception:
            report["status"]="parser_failure"
            report["issues"].append("input_or_worker_unavailable" if source is None else "worker_or_store_failure")
        if source and report["status"]!="cancelled":
            try:
                progress(90,"Rechecking original")
                after,_=snapshot(path,cancel,time.perf_counter()+10,False)
                report["after_sha256"]=after[1]
                report["integrity"]="verified" if after==source else "changed"
            except Stop:
                report["status"]="cancelled"
            except (OSError,Budget):
                report["integrity"]="unverified"
            if report["integrity"]!="verified" and report["status"]=="complete":
                report["status"]="partial"
        report["duration_ms"]=round((time.perf_counter()-started)*1000,2)
        report["risk"]=("sensitive" if report["findings"] or any(n["sensitivity"]=="high" for n in report["metadata"])
                        else "unknown" if report["status"]!="complete" else "review" if report["metadata"] else "no_matches")
        for f in report["findings"]+report["metadata"]:
            f.update(scan_id=uid,format=report["format"],sha256=report["sha256"],completeness=report["status"])
            f.setdefault("duration_ms",report["times"]["parse"])
        if report["activity"]=="started":
            try:
                report["activity"]="finished" if record(self.db,report) else "removed"
            except (sqlite3.Error,OSError):
                report["activity"]="unavailable"
        progress(100,report["status"])
        return report

    def analyze(self,data:bytes,ext:str,cancel,deadline,progress,report:dict):
        progress(20,"Isolated file analysis")
        t=time.perf_counter()
        with contextlib.closing(Child("parse")) as worker:
            parsed=worker.run(ext.encode()+b"\n"+data,cancel,min(deadline,t+30))
        if parsed["items"][0]["size"] != len(data):
            raise ValueError
        del data
        if parsed["status"] not in STATES:
            raise ValueError
        report.update({k:parsed[k] for k in ("format","status","items","issues","times","versions","ocr")})
        report["times"]["parse"]=round((time.perf_counter()-t)*1000,2)
        for n in parsed["notes"]:
            detector=("tesseract" if n["category"]=="possible_obscured_text" else "xray")
            report["metadata"].append(n | dict(detector=detector,version=report["versions"].get(detector,VERSION),
                rule=n["category"],masked="[hidden]",remedy="Review structure and metadata before sharing"))
        parts=parsed.pop("parts")
        if parts:
            progress(65,"Checking extracted content locally")
            checkpoint(cancel,deadline)
            t=time.perf_counter()
            try:
                found=detect(self.scanner(), parts, lambda: checkpoint(cancel, deadline))
                validate_analysis(found, "detect")
            except Exception:
                self.close()
                raise
            report["times"]["detection"]=round((time.perf_counter()-t)*1000,2)
            report.update({k:found[k] for k in ("findings","engines","chunks")})
            report["issues"].extend(found["issues"])
            if report["issues"] and report["status"]=="complete":
                report["status"]="partial"
        checkpoint(cancel,deadline)
