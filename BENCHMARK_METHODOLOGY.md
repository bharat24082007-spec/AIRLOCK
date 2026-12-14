# Synthetic benchmark methodology

## Corpus and split

[The generator](benchmarks/corpus.py) creates 2,240 unique texts with case IDs, category labels and half-open Unicode gold spans entirely in memory. It crosses 56 scenario families with five payload variants and eight carrier conditions. Development uses 1,400 cases across five carriers. Evaluation uses 840 cases across three different carriers, including markdown tables, multilingual text with combining marks and emoji, and diagnostic traces. The evaluation split contains 480 positive and 360 negative cases. Payload seed indices differ between splits. Some fixed example values and all families are shared.

Coverage includes synthetic credential shapes, assignments, source code, prose, public keys, invalid checksums, database URIs, Indian identifiers, payment-card test numbers, repeated and overlapping findings, mixed payloads and long text. No credential was obtained from a user, submitted to a service or checked for activity. Test identifiers are invented and may coincide with real formats. Do not submit them externally.

**The 2,240 rows are correlated tests.** There are 56 scenario families, not 2,240 independent examples of natural behavior. Variants reuse grammar, context and labels. No user corpus, challenge set from a separate author, confidence calibration or population confidence interval is implied. No held-out errors were used to retune the detectors after the reported held-out evaluation.

## Scoring

* The unchanged Phase 0 matcher runs separately. The custom, Gitleaks and Presidio lists are captured before correlation. The combined pipeline then enforces policy and reruns all three detectors on proposed edits. The benchmark configuration adds two invented organization ID prefixes to the normal policy.
* The all-case metric is binary detection of any labeled risk. The credential comparison includes credential-bearing cases and all negatives, excluding personal-only positives. The scope metric includes all negatives and positives intersecting each detector's categories. [The explicit scopes](benchmarks/evaluate.py) prevent assigning credential responsibilities to Presidio or personal data to Gitleaks. Phase 0 scopes are approximate at category granularity, particularly for phones and tokens.
* Per-category counts use case-level presence, including secondary overlapping labels. They do not measure token-level span accuracy. The separate sanitizer check requires every gold range to be contained in a correlated range and no full gold value to survive. Exact edit comparison checks the full result against substituting each labeled span with `[REDACTED]`. Declined replacements count as unavailable.
* Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN), accuracy = (TP+TN)/N. Undefined ratios are null. Policy false blocks count BLOCK on a negative. Report WARN separately since it also interrupts a paste. A detector failure is reported as incomplete and causes a nonzero benchmark exit. No failed run may be treated as complete.
* detect-secrets 1.5.0 uses in-memory additive unified diffs, all default plugins and ordinary filtering, with file existence and provider verification disabled. A network audit hook rejects outbound requests. The baseline output stores only case IDs and yes/no values. The first exploratory ad hoc line scanner exposed below-threshold entropy candidates for ordinary words. An initial diff trial ignored nonexistent files. Both were unsuitable. The final comparison includes explicit positive and negative controls.

## Reproduce

First run [the setup](README.md). For the optional baseline use a separate environment. No scanned content is saved to disk. The final two commands update the corresponding aggregate JSON reports.

```powershell
$root = Join-Path $env:LOCALAPPDATA 'AIRLOCK-Tools-v1'
$uv = "$root\bootstrap\Scripts\uv.exe"
& $uv venv --python 3.12.16 --managed-python "$root\comparison"
$py = "$root\comparison\Scripts\python.exe"
& $uv pip install --python $py detect-secrets==1.5.0 unidiff==0.7.5
python -I -B benchmarks/corpus.py
& $py -I -B benchmarks/baseline_ds.py "$root\detect-secrets-1.5.0.json"
python -I -B benchmarks/evaluate.py dev "$root\detect-secrets-1.5.0.json"
python -I -B benchmarks/evaluate.py held "$root\detect-secrets-1.5.0.json"
```

The original comparison used the separate Phase 0 lab interpreter with the same pinned detector and diff package. The JSON files contain deterministic split hashes, policy outcomes and counts. Compare hashes before interpreting changes. The [performance report](PERFORMANCE_REPORT.md) uses a separate timing harness.
