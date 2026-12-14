"""Sample the benchmark's descendant process tree from a separate test interpreter."""
import subprocess
import tempfile
import sys
import psutil
import time
import json

start=time.monotonic()
peak=0
cpu={}
network={"samples":0,"errors":0,"nonempty":0}
next_check=0
script = ["benchmarks/purify_run.py",sys.argv[2],sys.argv[3]] if "--purify" in sys.argv else ["benchmarks/files.py",sys.argv[2]]
with tempfile.TemporaryFile() as out, subprocess.Popen([sys.argv[1],"-I","-B",*script],stdout=out) as proc:
    parent=psutil.Process(proc.pid)
    while proc.poll() is None:
        rss=0
        observe="--connections" in sys.argv[3:] and time.monotonic()>=next_check
        if observe:
            next_check=time.monotonic()+.35
        try:
            for p in [parent,*parent.children(recursive=True)]:
                try:
                    rss+=p.memory_info().rss
                    t=p.cpu_times()
                    cpu[p.pid,p.create_time()]=t.system+t.user
                    if observe:
                        try:
                            network["nonempty"]+=int(bool(p.net_connections(kind="inet")))
                            network["samples"]+=1
                        except (psutil.AccessDenied,psutil.NoSuchProcess):
                            network["errors"]+=1
                except (psutil.NoSuchProcess,psutil.AccessDenied):
                    continue
        except psutil.NoSuchProcess:
            break
        peak=max(peak,rss)
        time.sleep(.08)
    assert proc.wait()==0
    out.seek(0)
    value=json.load(out)
value["sampled"]=dict(peak_rss_mib=round(peak/1048576,2),cpu_seconds=round(sum(cpu.values()),3),
                      wall_seconds=round(time.monotonic()-start,3))
if "--connections" in sys.argv[3:]:
    value["connections"]=network
print(json.dumps(value,indent=2,sort_keys=True))
