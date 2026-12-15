# Phase 9 · frozen evaluation

The [scorer](benchmarks/score9.py), [lab experiments](benchmarks/sentinel9.py), [shadow comparison](benchmarks/shadow9.py), tokenizer and policy were frozen in `f5f88812cf446032752f8da4b39af1cb58262d10` before revealing the [separate-session challenge](DATASET_CARD.md). Phase 8 used `cc254d365945d44c2aee7213bf47e232e93fc5a6`. Default engine policy SHA-256 `3d7369005c0dce89ea7ddd1805f4de78e60eaad500d098854c7c949b1816a9f2`. Same Gitleaks 8.30.1 and Presidio 2.2.366. Frozen model and tokenizer identifiers are in the [card](MODEL_CARD.md). A later probe import correction, trusted paste test and [post hoc control](benchmarks/recheck9.py) leave the scored sources unchanged.

Score all 196 messages, including abstentions. Use Phase 8 code-point overlap, containment, exact and every-value metrics. An overlap hit can coexist with wrong extra spans. Warnings and inability to verify count as abstentions. A blocked message can still lack correct credential evidence. Candidate generation is reconstructed by calling the same pure generator on eligible first-pass findings, before subsequent rejection. An offered output requires the real pipeline to return it. Report exact gold replay and whole-value recurrence separately. Release to a site is never inferred.

Apply the earlier four-gram screen, including Phase 8, and an exact case-folded Phase 8 target check. No fresh groups flagged. The explicit subset combines assignment, config and structural. Resample all 28 groups with replacement 2,000 times with seed 808 and report empirical percentile intervals, excluding undefined draws for that ratio. These intervals measure synthetic group variation only. Models use the development groups in [DATASET_CARD](DATASET_CARD.md). No threshold changes or rescoring to select a winner on the final set. See [commands](TESTING.md).

## Historical reports

# Benchmark design

## Phase 8 frozen challenge

A separate same-model session authored [1,000 synthetic rows](benchmarks/blind8.jsonl) without access to implementation details, legacy cases or scores. This is an internal challenge with no independent human review. It includes counterfactual benign variants, related translations, technical identifiers, ambiguous phrases, code and configurations. Related rows share groups. The 40 groups are more informative than 1,000 nominal trials, and still may share semantics. The original 600 and all earlier suites were retired to regression or development.

Freeze and baseline are `fc346841b63db55a0c14a371cfa3793ae8856b94` and `0c800ae950c3fbba8d67e7b4633fc6952adbe9cb`. Input SHA-256 `d09727a5dac35001e8d28bab4f051a338b82246bea644d8d0ed086caa7a2968b`. Both used default policy SHA-256 `3d7369005c0dce89ea7ddd1805f4de78e60eaad500d098854c7c949b1816a9f2`, Gitleaks 8.30.1 and Presidio 2.2.366, spaCy 3.8.21 with en_core_web_sm 3.8.0. The benchmark supplied the ChatGPT HTTPS origin as local policy data. No network request to that site occurred. Revisions are supplied labels, so verify both Git roots before scoring. Later changes isolate the diagnostic CLI, improve warnings and restrict file candidate state following audit failure. No detector or scoring adjustments followed the final results.

[Scorer](benchmarks/score8.py) removes paired span markers, rejects duplicate texts, and compares value-masked, case-folded NFKC shapes with digit and spacing normalization against corpus, held6, held7, challenge, independent and drafts. Character four-gram Jaccard ≥0.80 quarantines the entire affected group. Zero groups were excluded. This cannot catch all paraphrases. All fresh groups stayed together on the evaluation side. No training, calibration or threshold fitting used these rows.

A credential prediction is a merged finding containing credential evidence. Precision counts cases with positive overlap divided by all predicted cases. Recall divides the same hits by positive cases. Mere overlap can be partial. Coverage requires one merged interval containing the entire gold interval. Exact requires equal endpoints. All-value coverage requires containment of every interval. Decisions include PII actions. A proposed replacement was tested for recurrence of any complete labelled string. The procedure uses neither browser approval nor live delivery.

Resample 40 groups with replacement 2,000 times using seed 808, pool counts per draw, omit undefined ratios and take percentile endpoints. Both JSON exports include group intervals. These describe variation over this synthetic mixture. They cannot measure external validity, annotation reliability, statistical independence of translations or future deployment error. Treat these cases as regression data from now on.

### Reproduction

Use the setup and isolated archive procedure in [TESTING](TESTING.md). Run from the checkpoint containing the scorer. In PowerShell, `$p7` holds the extracted baseline and `$p8` holds the frozen tree.

```powershell
python -I -B benchmarks/score8.py $p8 fc346841b63db55a0c14a371cfa3793ae8856b94 --partition
python -I -B benchmarks/score8.py $p7 0c800ae950c3fbba8d67e7b4633fc6952adbe9cb
python -I -B benchmarks/score8.py $p8 fc346841b63db55a0c14a371cfa3793ae8856b94
```

Expect 1,000 rows, 40 groups, zero quarantines. Recheck the revision, digest, versions and counts independently. Timings vary.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Synthetic benchmark methodology

## Phase 7

Run `python -I -B benchmarks/held7.py` after setup. The generator labels complete synthetic values, including two values per multi-value draft. Any correlated credential hit qualifies for the case count. A gold span requires one finding to contain the entire labeled value. Exact matches also require matching endpoints. All-value coverage scores a positive case only when every span is covered. Results include family counts, draft IDs and Wilson 95% intervals. Estimates assume independent observations. Repeated templates are a known limitation.

Use the [native and browser acceptance commands](TESTING.md) and [upload benchmark](UPLOAD_BENCHMARK_REPORT.md) for end-to-end receiver testing. Keep generated samples outside Git. Run the original Phase 6 harness from a clean checkout for historical measurements.

## Phase 5

[File reproduction](FILE_BENCHMARK_REPORT.md) uses a separate generated directory and runtime. For [draft scoring](ACCURACY_REPORT.md), the development and historical splits use the comparison commands below with `--out` pointing to a new results directory. Preserve historical JSON. To compare the previous and current engines from the repository root after setup, use the following commands.

```powershell
$prev = Join-Path $env:TEMP ("airlock-previous-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $prev
git archive --format=tar --output="$prev\prior.tar" airlock-phase-4 engine
tar -xf "$prev\prior.tar" -C $prev
python -I -B benchmarks/drafts.py
python -I -B benchmarks/excerpts.py --engine "$prev\engine"
python -I -B benchmarks/excerpts.py
```

Detector sources were [fingerprinted](evidence/phase5/freeze.txt) before scoring. The new generator checks for exact draft overlap with previous sets. One duplicated benign phrase was replaced during uniqueness checking before evaluation. Do not reuse this set as a fresh holdout in later phases.

## Phase 4 draft evaluation

Both earlier missed disclosures informed changes to [contextual rules](engine/contextual.py). The original 154 cases are now regression material. The [frozen engine files](evidence/phase4/freeze.txt) precede the new [draft set](benchmarks/drafts.py). Reuse the Phase 3 scorer in a separate process with new cases. A preflight assertion caught one repeated Hindi transliteration before scoring. It was replaced with a different benign question. No scored item was relabeled. Both historical and current engines received the same final texts, origin and labels. No post-evaluation detector tuning.

There are 20 passwords or codes, six API keys, six tokens, four database strings, four configurations, two mixed disclosures, two emails and one UPI case. The 60 negatives divide equally among technical, support and everyday messages. A credential finding on a credential draft counts as a hit. Benign credential flags count against precision. PII-only drafts are excluded from that ratio. Candidate removal is checked separately. No live credentials or third-party validity checks. This is a small, internally authored challenge with related phrases, not a population estimate. It measures detection using default paste policy. Browser action behavior is measured separately.

After [setup](TESTING.md), run from the repository root in PowerShell 7. Use a separate output directory to preserve historical evidence.

```powershell
$lab=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("airlock4-"+[guid]::NewGuid()))
git archive --format=tar -o "$lab\phase3.tar" airlock-phase-3 engine
tar -xf "$lab\phase3.tar" -C $lab
python -I -B benchmarks/drafts.py --engine "$lab\engine" | Set-Content -Encoding ascii "$lab\drafts-3.json"
python -I -B benchmarks/drafts.py | Set-Content -Encoding ascii "$lab\drafts-4.json"
python -I -B benchmarks/independent.py | Set-Content -Encoding ascii "$lab\regression.json"
foreach ($name in 'drafts-3','drafts-4','regression') {
  Compare-Object (Get-Content "evidence/phase4/$name.json") (Get-Content "$lab\$name.json")
}
# With the comparison environment described below
& "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\comparison\Scripts\python.exe" -I -B benchmarks/baseline_ds.py "$lab\ds.json"
foreach ($split in 'dev','held') {
  python -I -B benchmarks/evaluate.py $split "$lab\ds.json" --out $lab
}
```

The older recipes below describe the named tags. Use the corresponding archive when reproducing them.

## Phase 3 independent evaluation

The previous Phase 2 challenge and both original splits are now development or regression material. The detector files and policy were [hashed](evidence/phase3/freeze.txt) before the new evaluation. The [new generator](benchmarks/independent.py) is separate from both earlier generators. All three tags' engines receive the same texts at https://chatgpt.com with default policy. No remote validity checks. Results are in [the comparison](ACCURACY_REPORT.md). No rule or threshold was changed after seeing these results.

The 154 individually authored pastes have no repeated wrapper expansion. The generator rejects casefolded NFKC/whitespace duplicates. Similar language and format families remain clustered. The positive labels mean that a disclosure of that form should be protected, even for a dummy value. The 55 credential cases comprise 24 password/PIN/code, eight configuration, six API key, eight access token, four connection, two malformed private-key and three mixed texts. Fourteen PII-only cases cover four emails and two each for PAN, UPI, IFSC, bank account and phone. The 85 benign cases comprise 16 references, 12 config examples, 12 documentation snippets, 12 public identifiers, 21 discussions and 12 everyday tasks. Hindi and transliterated examples test narrow phrases. They do not establish general language support.

Labels and expected literal boundaries are inline in the generator. A first validation attempt stopped before scoring because positive and negative family names collided. The negative family was given a distinct dictionary key. No example or sensitivity label was changed. All three reports have the same input and label digest. This is a held exercise by the implementing team, without externally blinded reviewers. Different mixes of discourse, provider shapes and placeholder labels will change scores.

TP means at least one credential finding on a credential-bearing paste. FP means any such finding on a benign paste. This does not prove every secret in a mixed sample was found. Residual checks separately search offered candidates for all labeled literals. BLOCK and WARN use all benign samples as their denominator, independently of the credential flag. Action counts include all positives. Absent keys are zero. Confidence intervals use the Wilson score method at z=1.96 and assume independent cases, an approximation for this sample.

### Reproduce Phase 3 and compare history

From a built checkout after detector setup, use a fresh work directory. Keep existing historical evidence unchanged.

```powershell
$lab=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("airlock3-"+[guid]::NewGuid()))
foreach ($n in 1,2,3) {
  $engine='engine'
  if ($n -lt 3) {
    $dir=New-Item -ItemType Directory "$lab\p$n"
    git archive --format=tar -o "$lab\p$n.tar" "airlock-phase-$n" engine
    tar -xf "$lab\p$n.tar" -C $dir
    $engine="$dir\engine"
  }
  python -I -B benchmarks/independent.py --engine $engine | Set-Content -Encoding ascii "$lab\p$n.json"
  Compare-Object (Get-Content "evidence/phase3/independent-$n.json") (Get-Content "$lab\p$n.json")
}
python -I -B benchmarks/diagnose.py "$lab\p2\engine"
python -I -B benchmarks/diagnose.py engine
python -I -B benchmarks/challenge.py
```

The original split evaluator now defaults to `evidence/phase3`. Use `--out` for a temporary output directory. The following sections describe earlier benchmark designs, not currently held data.

## Phase 2 independent challenge

[challenge.py](benchmarks/challenge.py) imports no Phase 1 corpus code. Its 95 hand-authored base cases cross a chat, email draft and Spanish review wrapper. Ten negative families each contain six different base items. Positive base counts are four API keys, six passwords, five access tokens, four secret configurations, three database strings, two private keys, four email addresses, three phones, two UPI handles and two bank accounts. Total 285. Samples use invented strings, reserved domains, unusable key bodies and deliberately nonfunctional credentials. No private or scraped data. These are offline tests.

Before scoring the challenge, decision logic was changed using known regression failure families and the new cases were written separately. [Frozen file digests](evidence/phase2/freeze.txt) identify the evaluated rule, model, policy, pipeline and generator. Both versions use their default policy on the identical dataset hash. No training, automatic threshold search or post-score tuning. It is an independently authored generator in the same project, without external blind reviewers. The older held results were already public and informed the problem definition.

Reject normalized duplicates after NFKC, case folding and whitespace collapse. All 285 normalized texts are unique. Repeating a payload in three contexts produces intentional near-duplicates. Treat them as one base cluster when interpreting uncertainty. There is no semantic deduplication against old examples. Similar formats across datasets are intentional. The hard-block interval is given per paste and for base negatives with any blocked variant. Other Wilson intervals use nominal independent paste counts and can overstate precision. No probability sample of browsers or languages was collected.

A positive names one intended label and literal. An any-risk score credits any returned category, while per-label scores use all reported labels including overlaps. The credential comparison excludes personal-only positives. BLOCK on benign divided by 180 is the primary false-block metric. WARN, incomplete decisions, total interruptions, unsafe allows and residual literals in offered edits are tracked separately. The JSON omits zero counter keys. A detector hit on a benign public value is still a false positive even with a warning.

### Reproduce on the same checkout

Run after setup. Use a new directory for the archived engine. No checkout change is required.

```powershell
$lab=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("airlock-"+[guid]::NewGuid()))
git archive --format=tar -o "$lab\phase1.tar" airlock-phase-1 engine
tar -xf "$lab\phase1.tar" -C $lab
python -I -B benchmarks/challenge.py --engine "$lab\engine" | Set-Content -Encoding ascii "$lab\before.json"
python -I -B benchmarks/challenge.py | Set-Content -Encoding ascii "$lab\after.json"
Compare-Object (Get-Content evidence/phase2/challenge.json) (Get-Content "$lab\after.json")
```

See [detailed results](ACCURACY_REPORT.md) and [policy failures](FALSE_POSITIVE_ANALYSIS.md). The original evaluator in the Phase 2 tag wrote to `evidence/phase2` by default. Pass `--out` for a separate path. Phase 1 evidence is preserved.

## Phase 1 regression corpus and split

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
