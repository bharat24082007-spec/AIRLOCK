"""Lab only. Measure the real launcher and framed IPC separately from inference."""
from contextlib import closing
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from adapters import Worker
from container_win import Process, installation
from pipeline import Pipeline


# No findings or decisions. A disposable child acknowledges synthetic request IDs only.
ACK = """
import json, sys
for line in sys.stdin.buffer:
    print(json.dumps({"ID": json.loads(line)["ID"]}), flush=True)
"""


def main() -> None:
    root = installation("nlp")
    report = {}
    with closing(Pipeline()) as pipeline:
        client: Worker = pipeline.workers[1]
        client.child = Process(root, [str(root / "python.exe"), "-I", "-B", "-S", "-c", ACK])
        for size in (64, 16384):
            times = []
            for i in range(101):
                request = {"ID": os.urandom(16).hex(), "Text": "a" * size}
                start = time.perf_counter_ns()
                reply = client.exchange(request, 2)
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if reply != {"ID": request["ID"]}:
                    raise ValueError("wrong acknowledgement")
                if i:
                    times.append(elapsed)
            times.sort()
            report[size] = {"n": len(times), **{f"p{k}_ms": round(times[k-1], 4) for k in (50, 95, 99)}}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
