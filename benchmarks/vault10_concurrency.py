"""Measure warmed native text lanes with a concurrent local file inspection."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import math
import subprocess
import sys
import tempfile
import time
import uuid

import psutil

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/"engine"))
import host

ORIGIN = "https://chatgpt.com"
SAFE = "Ordinary rehearsal minutes for the next meeting."


def wire(root: Path, database: Path):
    entry = "import host,sys;from pathlib import Path;" \
        "host.serve(sys.stdin.buffer,sys.stdout.buffer,sys.argv[1],Path(sys.argv[2]))"
    return subprocess.Popen([sys.executable,"-I","-B","-c","import sys;sys.path.insert(0,sys.argv.pop(1));"+entry,
                             str(root/"engine"),ORIGIN,str(database)],
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)


def call(proc, version: int, **body):
    req = str(uuid.uuid4())
    if version == 2:
        body.update(id=str(uuid.uuid4()),origin=ORIGIN)
    host.write_message(proc.stdin,dict(v=version, request=req, body=body))
    packet = host.read_message(proc.stdout)
    if packet.get("v")!=version or packet.get("request")!=req:
        raise RuntimeError("wrong frame")
    return packet["body"]


def series(items):
    data = sorted(items)
    return [round(data[math.ceil(len(data)*q)-1],3) for q in (.5,.95,.99)]


def main():
    with tempfile.TemporaryDirectory() as td, ThreadPoolExecutor(3) as threads:
        lab = Path(td)
        with wire(REPO,lab/"events.sqlite") as paste, wire(REPO,lab/"events.sqlite") as composer:
            try:
                if call(paste,2,op="scan",text=SAFE)["status"]!="allow" or call(composer,4,op="open")["status"]!="opened":
                    raise RuntimeError("cold readiness")
                if call(composer,4,op="scan",text=SAFE)["status"]!="complete":
                    raise RuntimeError("cold composer scan")

                def measure(proc, version):
                    samples = []
                    for i in range(40):
                        start = time.perf_counter()
                        reply = call(proc,version,op="scan",text=SAFE+(" " if i%2 else ""))
                        if reply["status"]!=("allow" if version==2 else "complete"):
                            raise RuntimeError("incomplete text scan")
                        samples.append((time.perf_counter()-start)*1000)
                    return series(samples)

                separate_paste = measure(paste,2)
                separate_composer = measure(composer,4)
                file_input = lab/"simulation.txt"
                file_input.write_text("Public synthetic rehearsal records\n"*690,encoding="utf8")
                entry = ("from pathlib import Path;import sys;sys.path.insert(0,sys.argv[1]);"
                         "from controller import Inspector;"
                         "i=Inspector(Path(sys.argv[2]));r=i.inspect(Path(sys.argv[3]));"
                         "print(r['status']);i.close()")
                files = threads.submit(subprocess.check_output,
                    [sys.argv[1],"-I","-B","-c",entry,str(REPO/"xray"),str(lab/"file.sqlite"),str(file_input)],
                    timeout=40)
                a = threads.submit(measure,paste,2)
                b = threads.submit(measure,composer,4)
                peak = 0
                overlap_samples = 0
                while not all(f.done() for f in (a,b,files)):
                    if not any(f.done() for f in (a,b,files)):
                        overlap_samples += 1
                    memory = 0
                    for proc in psutil.Process().children(recursive=True):
                        try:
                            memory += proc.memory_info().rss
                        except (psutil.NoSuchProcess,psutil.AccessDenied):
                            continue
                    peak = max(peak,memory)
                    time.sleep(.035)
                result = dict(samples_per_text_lane=40,paste_separate_ms=separate_paste,
                    composer_separate_ms=separate_composer,paste_concurrent_ms=a.result(),
                    composer_concurrent_ms=b.result(), file_result=files.result().decode().strip(),
                    all_three_overlap_samples=overlap_samples,peak_children_mib=round(peak/1048576,2))
                print(json.dumps(result,indent=2))
            finally:
                for p in (paste,composer):
                    p.stdin.close()
                    try:
                        p.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        p.kill()


if __name__=="__main__":
    main()
