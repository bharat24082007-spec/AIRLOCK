"""Lab only. Run with the lab Python and path to the pinned Gitleaks binary."""
import importlib.metadata
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

binary = Path(sys.argv[1]).resolve(strict=True)
print("Gitleaks", subprocess.check_output([str(binary), "version"], text=True, timeout=10).strip())
samples = {
    "benign": "Please move the meeting to Monday",
    "synthetic-github-shape": "ghp_" + "a1B2c3D4e5F6g7H8i9"*2,
    "reserved-phone": "+1 202-555-0198",
    "reserved-email": "lab@example.invalid",
    "pattern-ssn": "123-45-6789",
}


def run_gitleaks(text):
    p = subprocess.run([str(binary), "stdin", "--no-banner", "--no-color", "--redact=100",
                        "--report-format=json", "--report-path=-", "--exit-code=23"],
                       input=text.encode(), capture_output=True, timeout=10)
    if p.returncode not in (0, 23):
        raise RuntimeError("Gitleaks execution failed")
    return sorted({hit["RuleID"] for hit in (json.loads(p.stdout) or [])})


def measure(engine, method):
    timings = []
    for label, sample in samples.items():
        start = time.perf_counter_ns()
        hits = method(sample)
        timings.append((time.perf_counter_ns() - start) / 1e6)
        print(engine, label, hits)
    print(engine, "median ms over five inputs", round(statistics.median(timings), 3))


measure("Gitleaks-stdin", run_gitleaks)
start = time.perf_counter_ns()
from presidio_analyzer.predefined_recognizers import PhoneRecognizer, UsSsnRecognizer

# No model bootstrap, remote service, provider verification, or suffix list download.
recognizers = [PhoneRecognizer(supported_regions=["US"]), UsSsnRecognizer()]
print("presidio-analyzer", importlib.metadata.version("presidio-analyzer"),
      "import + init ms", round((time.perf_counter_ns()-start)/1e6, 3))


def recognize(text):
    return sorted({hit.entity_type for rec in recognizers
                   for hit in rec.analyze(text, entities=rec.supported_entities)})


measure("Presidio-phone-ssn", recognize)
