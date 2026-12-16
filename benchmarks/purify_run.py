"""Run only on a newly authored purify_cases corpus. Never print input or file paths."""
import json
import os
from pathlib import Path
import sys
import time
from collections import Counter, defaultdict
from math import ceil
release = Path(sys.base_prefix).parent
root = release if release.parent.name == "releases" else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "xray"))
from controller import Inspector
from purify import Operation, choices, output_ext, VERIFIED, Refuse, digest


def series(values):
    return dict(n=len(values),**{str(q):sorted(values)[ceil(len(values)*q/100)-1] for q in (50,95,99)})


def run(root: Path, dest: Path, sample=False, shard="0/1", cases=None):
    rows=json.loads((root/"purify.json").read_text())
    counts=defaultdict(Counter)
    failures=defaultdict(list)
    timings=defaultdict(list)
    selected={0,5,7,11,100,125,140,141,142,143,144,145,185,186,187,206,207,242,246,254}
    index, parts = map(int, shard.split("/"))
    if not 0 <= index < parts <= 4:
        raise ValueError("invalid shard")
    selected = {i for i in range(len(rows)) if (not sample or i in selected) and i % parts == index}
    if cases is not None:
        if not cases or not cases <= selected:
            raise ValueError("invalid case list")
        selected = cases
    dest.mkdir()
    inspector=Inspector(dest/"lab.sqlite")
    total = len(selected)
    start=time.monotonic()
    try:
        for i,row in enumerate(rows):
            if i not in selected:
                continue
            path=root/row["name"]
            assert path.resolve().parent==root.resolve() and path.stem==f"{i:03d}"
            original=digest(path.read_bytes())
            group=row["group"]
            ctr=counts[group]
            ctr["cases"]+=1
            status="unknown"
            category="inspection"
            try:
                report=inspector.inspect(path)
                op=Operation(inspector,path,report)
                p=op.plan.copy()
                marker=row.get("target","")
                if marker:
                    p["targets"]=[marker]
                if group in ("text","cancel") or row.get("replace"):
                    edits=choices(report)
                    if edits:
                        p["edits"]=[edits[0][0]]
                if group=="image":
                    p["boxes"]=[[1,88,0,200,1080] if row["rotate"] else [1,0,20,1080,132]]
                if group=="pdf":
                    p["boxes"]=[[1,0,0,1240,365]]
                if row.get("comments"):
                    p["groups"]=["properties","comments"]
                if group in ("zip","refuse") and p["kind"]=="zip" and not row.get("replace"):
                    p["omit"]=[1]
                if group=="cancel":
                    op.cancel.set()
                    t=time.perf_counter()
                status=op.run(p)
                category=op.reason
                if group=="cancel":
                    timings["cancel_ms"].append(round(1000*(time.perf_counter()-t),2))
                if status==VERIFIED:
                    assert group not in ("refuse","cancel")
                    output=dest/(path.stem+"."+output_ext(p))
                    if not op.export(output):
                        status,category=op.state,"export_"+op.reason
                    else:
                        assert digest(output.read_bytes())==op.receipt["output_sha256"]
                        ctr["exports"]+=1
                        for name,value in op.stats.items():
                            timings[group+"_"+name].append(value)
                        op.save_receipt(output.with_suffix(".receipt.json"))
                        if (i%10==0):
                            op.save_receipt(output.with_suffix(".receipt.txt"))
            except Refuse as e:
                status,category="UNSUPPORTED",str(e)
            except Exception as e:
                category=type(e).__name__
            expected={"refuse":"UNSUPPORTED","cancel":"CANCELLED"}.get(group,VERIFIED)
            if status!=expected or (expected==VERIFIED and not (dest/(path.stem+"."+output_ext(p))).exists()):
                failures[status+"_"+category].append(i)
                print("unexpected",i,status,category,file=sys.stderr,flush=True)
            ctr[status]+=1
            if digest(path.read_bytes())==original:
                ctr["unchanged"]+=1
            else:
                failures["original"].append(i)
            if i%20==0:
                print(i,group,flush=True,file=sys.stderr)
    finally:
        inspector.close()
    raw=(dest/"lab.sqlite").read_bytes()
    assert all(v not in raw for v in [b"PrivateDemo",b"OfflineOnly",str(root).encode()])
    return dict(cases=total,groups=counts,unexpected=failures,latency_ms={k:series(v) for k,v in timings.items()},
                elapsed_seconds=round(time.monotonic()-start,2))


if __name__=="__main__":
    shard = sys.argv[sys.argv.index("--shard")+1] if "--shard" in sys.argv else "0/1"
    cases = ({int(i) for i in sys.argv[sys.argv.index("--cases")+1].split(",")}
             if "--cases" in sys.argv else None)
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2]),"--sample" in sys.argv[3:],shard,cases),indent=2))
