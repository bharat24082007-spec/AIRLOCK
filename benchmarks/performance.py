"""Measure the production pipeline with no stored input or result cache."""
import json
import math
import platform
import sys
from pathlib import Path
import time
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"engine"))
from pipeline import Pipeline
from adapters import cli

safe = "Please review the slide before Monday."
secret = "🧪 fixture@example.invalid " + "ghp_" + "a1B2c3D4e5F6g7H8i9"*2
target = "https://chatgpt.com"
parent = psutil.Process()


def resources():
    rss, cpu = 0, 0
    processes = [parent, *parent.children(recursive=True)]
    for process in processes:
        info = process.memory_info()
        c = process.cpu_times()
        cpu += c.user + c.system
        rss += info.rss
    return cpu, rss


def summarize(samples):
    ordered = sorted(samples)
    return {"n":len(samples), **{f"p{p}_ms":round(ordered[math.ceil(len(ordered)*p/100)-1], 3)
                                for p in (50,95,99)}, "max_ms":round(ordered[-1],3)}


def measure():
    report = {"python":platform.python_version(), "logical_cpus":psutil.cpu_count()}
    cold = []
    for _ in range(3):
        t = time.perf_counter()
        pipe = Pipeline()
        if pipe.scan(safe, target, target).action != "ALLOW":
            raise RuntimeError("Startup failed")
        cold.append(round(1000*(time.perf_counter()-t),3))
        pipe.close()
    report["cold_ms"] = cold
    pipe = Pipeline()
    try:
        if pipe.scan(secret, target, target).verification != "verified":
            raise RuntimeError("Warmup failed")
        peak = 0
        for label, text, expected, n in [("benign", safe, "ALLOW", 150),
                                         ("block_and_verify", secret, "BLOCK", 150),
                                         ("long", "word "*3200, "ALLOW", 20)]:
            start_cpu, initial = resources()
            start = time.perf_counter()
            timings = []
            for _ in range(n):
                t = time.perf_counter()
                result = pipe.scan(text, target, target)
                timings.append((time.perf_counter()-t)*1000)
                if result.action != expected or expected == "BLOCK" and result.verification != "verified":
                    raise RuntimeError("Unexpected outcome")
                cpu, memory = resources()
                peak = max(peak, initial, memory)
            elapsed = time.perf_counter() - start
            report[label] = summarize(timings) | {"cpu_core_percent":round((cpu-start_cpu)/elapsed*100, 2)}
        report["max_sampled_tree_rss_mib"] = round(peak/1048576, 2)
        report["process_peak_working_set_mib"] = [
            round(p.memory_info().peak_wset/1048576, 2) for p in [parent, *parent.children(recursive=True)]]
    finally:
        pipe.close()
    calls = [cli(secret) for _ in range(5)]
    if any(x["status"] != "findings" for x in calls):
        raise RuntimeError("Gitleaks CLI failed")
    report["cli_with_version_check"] = summarize([x["duration_ms"] for x in calls])
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    measure()
