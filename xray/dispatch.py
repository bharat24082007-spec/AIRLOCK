"""Trusted routing of bounded extracted strings into the same pipeline as clipboard text."""
import time

DETECTOR_STAGES = {"worker_admission", "worker_startup", "detector_exchange", "detector_response"}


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


def detect(service,parts:list,check) -> dict:
    issues=set()
    findings=[]
    seen=set()
    count=0
    for index,(where,text) in enumerate(parts):
        for offset,fragment in chunks(text):
            check()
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
                issues.update(row["failure_stage"] for row in service.status()
                              if row.get("failure_stage") in DETECTOR_STAGES)
            for f in result.findings:
                for hit in f.provenance:
                    if hit.evidence == "incomplete":
                        issues.add("incomplete_detection")
                    key=(index,offset+hit.start,hit.category,hit.detector,hit.rule)
                    if key in seen:
                        continue
                    seen.add(key)
                    line=text.count("\n",0,offset+hit.start)+1
                    a,b=offset+hit.start,offset+hit.end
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
