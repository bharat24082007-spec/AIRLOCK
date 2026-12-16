"""End-to-end benchmark using only a private generated directory. Print aggregates and case IDs."""
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
from collections import Counter,defaultdict
release = Path(sys.base_prefix).parent
root = release if release.parent.name == "releases" else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "xray"))
from controller import Inspector,history


def stats(values):
    ordered=sorted(values)
    return dict(n=len(ordered),**{f"p{p}":ordered[math.ceil(len(ordered)*p/100)-1] for p in (50,95,99)})


def measure(root:Path):
    rows=json.loads((root/"cases.json").read_text())
    counters=defaultdict(Counter)
    durations=defaultdict(list)
    misses=defaultdict(list)
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/"events.sqlite"
        inspector=Inspector(db)
        try:
            for i,row in enumerate(rows):
                path=root/row["file"]
                if path.resolve().parent!=root.resolve():
                    raise ValueError
                initial=hashlib.sha256(path.read_bytes()).hexdigest()
                result=inspector.inspect(path)
                group=row["group"]
                stat=counters[group]
                stat["files"]+=1
                stat["state_"+result["status"]]+=1
                if result["activity"]!="finished":
                    misses["database"].append(i)
                if initial==result["sha256"]==result.get("after_sha256") and result["integrity"]=="verified":
                    stat["unchanged"]+=1
                else:
                    misses["integrity"].append(i)
                if result["status"]=="parser_failure":
                    misses["parser_failure"].append(i)
                for k,actual in (("feature",{n["category"] for n in result["metadata"]}),
                                 ("expected",{f["category"] for f in result["findings"]}),
                                 ("status",{result["status"]})):
                    if row[k]:
                        stat[k+"_tests"]+=1
                        if row[k] in actual:
                            stat[k+"_matches"]+=1
                        else:
                            misses[k].append(i)
                    elif k=="expected" and group!="guard":
                        stat["benign"]+=1
                        if actual:
                            stat["benign_flagged"]+=1
                            misses["benign"].append(i)
                if "incomplete_detection" in result["issues"]:
                    misses["engine"].append(i)
                durations[group].append(result["duration_ms"])
                for k,v in result["times"].items():
                    durations[k].append(v)
                if i%20==0:
                    print(i,result["status"],file=sys.stderr,flush=True)
        finally:
            inspector.close()
        assert history(db,"history")["total"]==len(rows)
        raw=db.read_bytes()
        assert not any(s in raw for s in (b"NonService",b"LabFake",b"OfficeDemo",b"@example.invalid",b"NoSuchService",b"Disabled_",b"DummyOnly",str(root).encode()))
    return dict(total=len(rows),formats=counters,misses=misses,ms={k:stats(v) for k,v in durations.items()})


if __name__=="__main__":
    print(json.dumps(measure(Path(sys.argv[1])),indent=2,sort_keys=True))
