"""Run the deployed pipeline on the public internal challenge and print aggregates only."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "research")]
from model import SECRET, VERSION
from pipeline import DEFAULT, Pipeline
from proving_cases import cases

SITE = "https://chatgpt.com"
METRICS = {
    "precision": ("matched", "predictions"),
    "recall": ("matched", "values"),
    "full_span": ("full", "values"),
    "exact_span": ("exact", "values"),
    "all_values": ("all_full", "sensitive"),
    "benign_false_block": ("benign_BLOCK", "benign"),
    "benign_warning": ("benign_WARN", "benign"),
    "abstention": ("abstain", "cases"),
    "review_burden": ("review", "cases"),
    "sensitive_allowed": ("sensitive_ALLOW", "sensitive"),
}


def matches(predictions, expected, accepts):
    """Count at most one prediction per value and one value per prediction."""
    assigned = {}

    def assign(gold, visited):
        for candidate in predictions:
            if candidate in visited or not accepts(candidate, gold):
                continue
            visited.add(candidate)
            if candidate not in assigned or assign(assigned[candidate], visited):
                assigned[candidate] = gold
                return True
        return False

    return sum(assign(gold, set()) for gold in expected)


def rates(counts):
    return {key: counts[a] / counts[b] if counts[b] else None for key, (a, b) in METRICS.items()}


def intervals(groups):
    rng = random.Random(1300)
    samples = defaultdict(list)
    for _ in range(2000):
        totals = Counter()
        for group in rng.choices(groups, k=len(groups)):
            totals.update(group)
        for name, rate in rates(totals).items():
            if rate is not None:
                samples[name].append(rate)
    return {name: (sorted(rows)[int(len(rows) * .025)], sorted(rows)[int(len(rows) * .975)])
            for name, rows in samples.items()}


def run():
    records = list(cases())
    buckets = {key: defaultdict(Counter) for key in ("family", "language", "category", "shape")}
    total = Counter()
    detector = Pipeline()
    try:
        for family, language, category, shape, source, expected in records:
            result = detector.scan(source, SITE, SITE)
            predictions = tuple((f.start, f.end) for f in result.findings if f.category in SECRET)
            counts = Counter(cases=1, predictions=len(predictions), values=len(expected))
            cohort = "sensitive" if expected else "benign"
            counts[cohort] += 1
            counts[f"{cohort}_{result.action}"] += 1
            counts["abstain"] += result.action == "UNABLE_TO_VERIFY"
            counts["review"] += result.action in ("WARN", "BLOCK")
            counts["incomplete"] += result.health != "ok"
            counts["matched"] = matches(predictions, expected, lambda p, g: max(p[0], g[0]) < min(p[1], g[1]))
            counts["full"] = matches(predictions, expected, lambda p, g: p[0] <= g[0] and p[1] >= g[1])
            counts["exact"] = matches(predictions, expected, lambda p, g: p == g)
            counts["all_full"] = bool(expected) and counts["full"] == len(expected)
            counts["offered_replacement"] = result.replacement is not None
            counts["offered_with_residual"] = result.replacement is not None and any(
                source[start:end] in result.replacement for start, end in expected)
            for dimension, key in zip(buckets, (family, language, category, shape)):
                buckets[dimension][key].update(counts)
            total.update(counts)
        versions = {item["detector"]: item["version"] for item in detector.status()}
    finally:
        detector.close()
    frozen = ("benchmarks/proving_detection.py", "research/proving_cases.py", "engine/policy.json",
              "requirements.lock", "files.lock")
    return {
        "scope": "Public model-authored internal challenge. Independent evaluation pending.",
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "version": VERSION, "detectors": versions,
        "sha256": {path: sha256((ROOT / path).read_bytes()).hexdigest() for path in frozen},
        "counts": total, "rates": rates(total), "family_count": len(buckets["family"]),
        "family_resample_interval_descriptive_only": intervals(list(buckets["family"].values())),
        "breakdown": {name: {k: {"counts": c, "rates": rates(c)} for k, c in group.items()}
                      for name, group in buckets.items() if name != "family"},
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
