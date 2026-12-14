"""Isolate startup costs. New processes, normal OS disk cache. Run from repository root."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"engine"))
import host
from pipeline import Pipeline, DEFAULT
from model import policy_file


def elapsed(call):
    t = time.perf_counter()
    result = call()
    return round((time.perf_counter()-t)*1000,3),result


def main():
    results = []
    with tempfile.TemporaryDirectory() as folder:
        for i in range(5):
            launch, _ = elapsed(lambda: subprocess.run(
                [sys.executable, "-I", "-B", "-S", "-c", "pass"], check=True, timeout=10))
            imports, _ = elapsed(lambda: subprocess.run(
                [sys.executable, "-I", "-B", "-S", "-c",
                 "import sys;sys.path.insert(0,sys.argv[1]);import host", str(ROOT/"engine")],
                check=True, timeout=10))
            db, _ = elapsed(lambda: host.history(Path(folder)/f"{i}.sqlite", "history"))
            policy, _ = elapsed(lambda: policy_file(DEFAULT))
            configure, pipe = elapsed(Pipeline)
            try:
                complete, result = elapsed(lambda: pipe.scan("startup check","local","local"))
                if result.action != "ALLOW":
                    raise RuntimeError("Incomplete")
                _, go, nlp = pipe.status()
                results.append(dict(python_exit=launch, python_import_host_exit=imports, empty_sqlite=db,
                    read_validate_config=policy, build_pipeline=configure, first_allow=complete,
                    gitleaks=go["startup_ms"],presidio_total=nlp["startup_ms"],**nlp["stages_ms"]))
            finally:
                pipe.close()
    print(json.dumps(results,indent=2))


if __name__ == "__main__":
    main()
