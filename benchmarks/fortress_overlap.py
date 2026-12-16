"""Measure a bounded overlap of the real desktop and a controlled browser harness."""
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parents[1]
MIB = 1 << 20


def capture(children: list[subprocess.Popen], totals: dict[tuple, float]) -> tuple[float, float]:
    resident = private = 0
    for child in children:
        try:
            owner = psutil.Process(child.pid)
            family = [owner, *owner.children(recursive=True)]
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        for node in family:
            try:
                identity = node.pid, node.create_time()
                memory = node.memory_info()
                cpu = node.cpu_times()
                resident += memory.rss
                private += memory.private
                totals[identity] = max(totals.get(identity, 0), cpu.user + cpu.system)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    return resident, private


def stop(child: subprocess.Popen) -> None:
    if child.poll() is None:
        try:
            descendants = psutil.Process(child.pid).children(recursive=True)
        except psutil.NoSuchProcess:
            descendants = []
        for node in reversed(descendants):
            try:
                node.kill()
            except psutil.NoSuchProcess:
                continue
        child.kill()
        child.wait(timeout=5)


def overlap(python: Path, output: Path, mode: str) -> dict:
    output.mkdir(exist_ok=False)
    browser = (["node", "tests/browser.mjs", "--measure"] if mode == "clipboard"
               else ["node", "tests/installed.mjs", "--chromium-uploads"])
    desktop = [str(python), "-I", "-B", "tests/desktop_e2e.py"]
    started = time.monotonic()
    totals: dict[tuple, float] = {}
    finished = {}
    peak_rss = peak_private = 0
    concurrent = 0
    with ExitStack() as stack:
        jobs = {}
        for name, argv in (("browser", browser), ("desktop", desktop)):
            report = stack.enter_context((output / (name + ".txt")).open("xb"))
            child = subprocess.Popen(argv, cwd=ROOT, stdout=report, stderr=subprocess.STDOUT)
            stack.callback(stop, child)
            jobs[name] = child
        while len(finished) < len(jobs):
            now = time.monotonic()
            if now - started > 180:
                raise TimeoutError("overlap schedule exceeded 180 seconds")
            for name, child in jobs.items():
                code = child.poll()
                if code is not None:
                    finished.setdefault(name, {"exit": code, "elapsed_s": round(now - started, 2)})
            if not finished:
                concurrent += 1
            rss, private = capture(list(jobs.values()), totals)
            peak_rss = max(peak_rss, rss)
            peak_private = max(peak_private, private)
            time.sleep(.2)
    return {"mode": mode, "results": finished, "concurrent_samples": concurrent,
            "peak_tree_working_set_mib": round(peak_rss / MIB, 1),
            "peak_tree_private_mib": round(peak_private / MIB, 1),
            "observed_tree_cpu_s": round(sum(totals.values()), 2)}


if __name__ == "__main__":
    python, output = (Path(value).resolve() for value in sys.argv[1:3])
    mode = sys.argv[3]
    if mode not in ("clipboard", "files") or not output.is_relative_to(ROOT / ".local"):
        sys.exit("Use a new .local output directory and clipboard or files mode.")
    result = overlap(python, output, mode)
    print(json.dumps(result))
    sys.exit(any(row["exit"] for row in result["results"].values()))
