"""Synthetic microbenchmarks with a private temporary database, no network."""
import math
import platform
import statistics
import sys
import tempfile
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import host
from detect import scan


def measure(label, func, count):
    for _ in range(5):
        func()
    timings = []
    for _ in range(count):
        start = time.perf_counter_ns()
        func()
        timings.append((time.perf_counter_ns() - start) / 1e6)
    timings.sort()
    print(f"{label}: n={count}, median={statistics.median(timings):.3f} ms, "
          f"p95={timings[math.ceil(.95*count)-1]:.3f} ms, max={max(timings):.3f} ms")


if __name__ == "__main__":
    print("CPython", platform.python_version(), "on", platform.platform())
    sample = "Message to fixture@example.invalid, send Monday."
    measure("scan benign 128 B", lambda: scan("a" * 128), 500)
    measure("scan and redact email", lambda: scan(sample), 500)
    measure("scan benign 16 KiB", lambda: scan("x" * 16384), 100)
    measure("many candidates 16 KiB", lambda: scan("a@b.test " * 1820), 50)
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "events.sqlite"
        origin = "https://chatgpt.com"

        def transaction():
            req = dict(origin=origin, id=str(uuid.uuid4()), op="scan", text=sample)
            if host.handle(req, origin, target)["status"] != "block":
                raise RuntimeError("Expected block")

        measure("host.handle incl SQLite commit, warm process", transaction, 100)
