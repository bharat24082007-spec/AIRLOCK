"""Fixed length-prefixed private pipes. Started only by the Windows job controller."""
import json
import hashlib
import os
import site
from pathlib import Path
import struct
import sys
import time

site.addsitedir(str(Path(os.environ["LOCALAPPDATA"])/"AIRLOCK-Tools-v1"/"xray"/"Lib"/"site-packages"))
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"engine"),str(HERE.parent)]


def read() -> bytes:
    global identity
    header=sys.stdin.buffer.read(4)
    if not header:
        raise EOFError
    n,=struct.unpack("<I",header)
    if n>17*1024*1024:
        raise ValueError
    data=sys.stdin.buffer.read(n)
    if len(data)!=n:
        raise EOFError
    identity=dict(role=sys.argv[1],id=data[:16].hex(),sha=hashlib.sha256(data[16:]).hexdigest())
    return data[16:]


def send(value):
    encoded=json.dumps(identity | {'result':value},ensure_ascii=False,allow_nan=False).encode("utf8")
    sys.stdout.buffer.write(struct.pack("<I",len(encoded))+encoded)
    sys.stdout.buffer.flush()


def chunks(text:str):
    offset=0
    while offset<len(text):
        end=min(offset+12000,len(text))
        while len(text[offset:end].encode())>16000:
            end-=1000
        if end<len(text):
            cut=text.rfind("\n",offset+1000,end)
            if cut>0:
                end=cut+1
        yield offset,text[offset:end]
        if end==len(text):
            break
        offset=end-256


def detect(service,parts:list) -> dict:
    issues=set()
    findings=[]
    seen=set()
    count=0
    for index,(where,text) in enumerate(parts):
        for offset,fragment in chunks(text):
            count+=1
            if count>400 or len(findings)>=500:
                issues.add("finding_limit")
                break
            if offset:
                issues.add("segmented_text")
            started=time.perf_counter()
            result=service.scan(fragment,"local://file","local://file","inspect")
            if result.health!="ok":
                issues.add("incomplete_detection")
            for f in result.findings:
                for hit in f.provenance:
                    key=(index,offset+hit.start,hit.category,hit.detector,hit.rule)
                    if key in seen:
                        continue
                    seen.add(key)
                    line=text.count("\n",0,offset+hit.start)+1
                    a,b=offset+hit.start,offset+hit.end
                    if hit.rule in {"password-assignment","secret-setting"} and a==0:
                        import re
                        prefix=re.match(r"""[\w'".-]+\s*[:=]\s*""",text[:b])
                        if prefix and prefix.end()<b:
                            a=prefix.end()
                    if hit.rule=="direct-disclosure":
                        for delimiter in ('"', "'", "<"):
                            cut=text.find(delimiter,a,b)
                            if cut>a and ((delimiter=="<" and where.get("field")=="xml-source") or
                                          (delimiter!="<" and text[:a].count(delimiter)%2 and
                                           text[cut+1:b].strip() in ("","}",",","]",";"))):
                                b=cut
                    findings.append(dict(category=hit.category,detector=hit.detector,version=hit.version,
                        rule=hit.rule,start=a,end=b,location=where | {"line":line},confidence=f.export()["basis"],
                        sensitivity=hit.severity,masked="[hidden]",remedy="Review and remove before sharing",
                        duration_ms=round((time.perf_counter()-started)*1000,2)))
                    if len(findings)>=500:
                        issues.add("finding_limit")
                        break
                if len(findings)>=500:
                    break
    return dict(findings=findings,issues=sorted(issues),engines=service.status() if count else [],chunks=count)


def main():
    if sys.argv[1] != 'detect':
        from isolation import lower_integrity
        lower_integrity()
    if sys.argv[1:]==["parse"]:
        data=read()
        from extract import Extraction
        ext,body=data.split(b"\n",1)
        state=Extraction()
        state.inspect(body,ext.decode("ascii"))
        send(state.result())
    elif sys.argv[1] in ("build","verify","preview"):
        from clean_worker import run
        send(run(sys.argv[1],read()))
    elif sys.argv[1:]==["detect"]:
        from pipeline import Pipeline
        scanner=Pipeline()
        try:
            while True:
                send(detect(scanner,json.loads(read())))
        except EOFError:
            pass
        finally:
            scanner.close()


if __name__=="__main__":
    main()
