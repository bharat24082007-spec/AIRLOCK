"""Measure descendants of this Node test only. Kill only the fixture host on explicit request."""
import json
from pathlib import Path
import re
import sys
import os
import psutil

root, token, command = sys.argv[1:]
if not re.fullmatch(r"[0-9a-f]{16}", token):
    sys.exit(1)
lab = Path(os.environ["LOCALAPPDATA"])/("AIRLOCK-test-"+token)
parent = psutil.Process(int(root))
nodes = parent.children(recursive=True)
summaries = {}
for proc in nodes:
    try:
        if proc == psutil.Process() or proc.pid == os.getpid():
            continue
        args = proc.cmdline()
        if ((command!="stop-files" and str(lab/"host.py") in args) or
                (command=="stop-files" and str(lab/"xray"/"gateway_host.py") in args)) and proc.name().lower()=="python.exe":
            if command in ("stop","stop-files"):
                proc.kill()
                proc.wait(4)
                print(proc.pid)
                sys.exit(0)
            kind = "host"
        elif proc.name().lower() == "bridge.exe" or any(Path(a).name=="pii.py" for a in args):
            kind = "detector"
        elif proc.name().lower() in {"chrome.exe","msedge.exe"}:
            kind = "browser"
        else:
            continue
        mem = proc.memory_info()
        times = proc.cpu_times()
        summaries[proc.pid] = [kind, round(mem.rss/1048576,2), round(times.system+times.user,4)]
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        continue
if command in ("stop","stop-files"):
    sys.exit(2)
print(json.dumps(summaries))
