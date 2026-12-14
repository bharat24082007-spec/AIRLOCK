"""Aggregate-only evaluation. A case is one paste, not an independent user."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"engine")]
from corpus import cases
from detect import matches
from model import SECRET, CATEGORIES
from pipeline import Pipeline

SCOPES = {
    "phase0": SECRET - {"configuration"} | {"phone", "email", "personal_id", "pan"},
    "gitleaks": SECRET,
    "presidio": {"aadhaar", "pan", "phone", "email", "personal_id", "payment_card", "organization"},
    "airlock": CATEGORIES - {"payment_card"},
    "combined": CATEGORIES,
    "detect-secrets": SECRET,
}


def ratio(num, denom):
    return round(num/denom, 5) if denom else None


def results(counts):
    tp, fp, tn, fn = [counts[k] for k in ("tp", "fp", "tn", "fn")]
    return dict(tp=tp, fp=fp, tn=tn, fn=fn, precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                f1=ratio(2*tp, 2*tp+fp+fn), accuracy=ratio(tp+tn, tp+fp+tn+fn),
                false_positive_rate=ratio(fp, fp+tn))


def score(counter, expected, detected):
    counter[("tn", "fp", "fn", "tp")[2*bool(expected)+bool(detected)]] += 1


def evaluate(split, ds):
    counters = defaultdict(Counter)
    errors, policy, masking, family, gains = Counter(), Counter(), Counter(), Counter(), Counter()
    service = Pipeline(HERE/"policy.json")
    corpus_hash = hashlib.sha256()
    count = 0
    try:
        for case in cases():
            if case.split != split:
                continue
            count += 1
            text = case.text
            corpus_hash.update(json.dumps([case.name, text, case.gold]).encode())
            labels = {g[0] for g in case.gold}
            parts = service.detect(text)
            result = service.decide(text, parts, "https://chatgpt.com", "https://chatgpt.com")
            phase0 = {"pan" if r == "in-pan" else c for c, r, _ in matches(text)}
            predicted = {"phase0": phase0, **{key: {h.category for h in rows or []}
                                             for key, rows in parts.items()}}
            predicted["combined"] = {h.category for f in result.findings for h in f.provenance}
            predicted["detect-secrets"] = {"configuration"} if ds[case.name] else set()
            for name, scope in SCOPES.items():
                detected = predicted[name]
                if parts.get(name, []) is None:
                    errors[name] += 1
                if name != "detect-secrets":
                    score(counters["all/"+name], labels, detected)
                    for category in sorted(scope):
                        score(counters["category/"+name+"/"+category], category in labels, category in detected)
                if not labels or labels & scope:
                    score(counters["scope/"+name], labels & scope, detected & scope)
                if name != "presidio" and (not labels or labels & SECRET):
                    score(counters["credentials/"+name], labels & SECRET, detected & SECRET)
            policy[("positive/" if labels else "negative/") + result.action] += 1
            if result.action == "UNABLE_TO_VERIFY":
                errors["combined"] += 1
            if bool(labels) != bool(predicted["combined"]):
                family[("fn/" if labels else "fp/")+case.family] += 1
            if labels and predicted["combined"] and not predicted["airlock"]:
                gains["combined_only_vs_custom"] += 1
            if not labels and predicted["combined"] and not predicted["airlock"]:
                gains["additional_fp_vs_custom"] += 1
            if labels & SECRET and ds[case.name] and not predicted["combined"] & SECRET:
                gains["detect_secrets_unique_credential_cases"] += 1
            if labels:
                masking["positives"] += 1
                if result.replacement is None:
                    masking["unavailable"] += 1
                else:
                    masking["offered"] += 1
                    covered = all(any(f.start <= a and f.end >= b for f in result.findings)
                                  and text[a:b] not in result.replacement for _, a, b in case.gold)
                    if covered:
                        masking["all_gold_removed"] += 1
                    else:
                        family["incomplete-mask/"+case.family] += 1
                    start = 0
                    expected = ""
                    for _, a, b in case.gold:
                        expected += text[start:a] + "[REDACTED]"
                        start = b
                    if expected + text[start:] == result.replacement:
                        masking["exact_gold_edit"] += 1
            if count % 250 == 0:
                print(split, count, "cases", flush=True)
    finally:
        service.close()
    return {"split":split, "cases":count, "sha256":corpus_hash.hexdigest(),
            "scores":{k:results(c) for k,c in sorted(counters.items())}, "masking":masking,
            "policy":policy, "incomplete":errors, "errors_by_family":family, "gains":gains}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=["dev", "held"])
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--out", type=Path, default=HERE.parent/"evidence"/"phase2")
    args = parser.parse_args()
    report = evaluate(args.split, json.loads(args.baseline.read_text()))
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out/(args.split+".json")
    out.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="scores"}, indent=2))
    if report["incomplete"]:
        sys.exit(1)
