"""Local coordinator. No document path enters a worker, activity row or report."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import struct
import subprocess
import sys
import threading
import time
import uuid
import win32api
import win32file
import win32job
import win32security
import pywintypes

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"engine"))
from wire import response
from adapters import environment
from host import initialize, history, retention, trim
from model import VERSION, CATEGORIES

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
        if role not in ("parse","detect","build","verify","preview"):
            raise ValueError
        self.role=role
        self.job=win32job.CreateJobObject(None,"AIRLOCK."+uuid.uuid4().hex)
        info=win32job.QueryInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation)
        base=info["BasicLimitInformation"]
        base["LimitFlags"]=(win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE |
            win32job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS | win32job.JOB_OBJECT_LIMIT_JOB_MEMORY |
            win32job.JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION)
        base["ActiveProcessLimit"]=1 if role!="detect" else 5
        if role!="detect":
            base["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_PROCESS_TIME
            base["PerProcessUserTimeLimit"]=200_000_000
        info["JobMemoryLimit"]=(640 if role!="detect" else 1536)*MIB
        win32job.SetInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation,info)
        if role!="detect":
            # The parsing roles have no UI contract or clipboard access.
            ui=win32job.JOB_OBJECT_UILIMIT_HANDLES | win32job.JOB_OBJECT_UILIMIT_READCLIPBOARD | win32job.JOB_OBJECT_UILIMIT_WRITECLIPBOARD
            win32job.SetInformationJobObject(self.job,win32job.JobObjectBasicUIRestrictions,{"UIRestrictionsClass":ui})
        self.proc=subprocess.Popen([sys._base_executable,"-I","-B","-S",str(HERE/"worker.py"),role],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            env=environment(),cwd=HERE,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        try:
            handle=win32api.OpenProcess(0x0101,False,self.proc.pid)
            try:
                win32job.AssignProcessToJobObject(self.job,handle)
            finally:
                handle.Close()
        except Exception:
            self.proc.kill()
            self.proc.wait()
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
        return response(self.proc.stdout.read(n),self.role,nonce,sha)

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
            self.proc.wait(timeout=4)
            for stream in (self.proc.stdin,self.proc.stdout):
                with contextlib.suppress(OSError):
                    stream.close()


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


def snapshot(path:Path,cancel:threading.Event,deadline:float,retain=True):
    if (not path.is_absolute() or path.drive.startswith("\\") or ":" in str(path)[2:]
            or win32file.GetDriveType(path.anchor)!=3):
        raise OSError
    for p in (path,*path.parents):
        if p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError
    if not path.is_file():
        raise OSError
    with path.open("rb") as source:
        info=os.fstat(source.fileno())
        sha=hashlib.sha256()
        chunks=[]
        size=0
        while True:
            checkpoint(cancel,deadline)
            chunk=source.read(MIB)
            if not chunk:
                break
            sha.update(chunk)
            size+=len(chunk)
            if retain and size<=MAX_SOURCE:
                chunks.append(chunk)
        if info.st_size!=size:
            raise OSError
    return (size,sha.hexdigest(),info.st_dev,info.st_ino,info.st_mtime_ns),b"".join(chunks)


class Inspector:
    def __init__(self,database:Path=DEFAULT_DB):
        self.db=database
        self.detector=None
        self.lock=threading.Lock()

    def close(self):
        if self.detector:
            self.detector.close()
            self.detector=None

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
            source,data=snapshot(path,cancel,deadline)
            report.update(size=source[0],sha256=source[1],identity=source[2:])
            for suffix in ("","-shm","-wal","-journal"):
                internal=Path(str(self.db)+suffix)
                if path.resolve()==internal.resolve() or (internal.exists() and path.samefile(internal)):
                    raise OSError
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
            if not self.detector:
                self.detector=Child("detect")
            try:
                found=self.detector.run(json.dumps(parts,ensure_ascii=False).encode(),cancel,deadline)
            except Exception:
                self.close()
                raise
            report["times"]["detection"]=round((time.perf_counter()-t)*1000,2)
            report.update({k:found[k] for k in ("findings","engines","chunks")})
            report["issues"].extend(found["issues"])
            if report["issues"] and report["status"]=="complete":
                report["status"]="partial"
        checkpoint(cancel,deadline)
