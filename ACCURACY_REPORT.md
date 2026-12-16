# Phase 13 · automatic detection release gate failed

On 2026-12-16, the frozen `50307972d59efad65254d313c9011ddff44b163f` deployed pipeline ran 42 model-authored synthetic cases in 21 complete pairs. Each pair uses the same value and shape in credential and ordinary contexts. The challenge has 21 credential messages with 22 labeled values. It is internal and public. An independently annotated generalization set remains pending.

| Endpoint | Outcome | Threshold |
| --- | ---: | ---: |
| Credential range precision | 5/6 (83.3%) | ≥95% |
| Credential value recall | 5/22 (22.7%) | ≥95% |
| Full-span coverage | 5/22 (22.7%) | ≥95% |
| Exact boundaries | 4/22 (18.2%) | Measured |
| Full coverage of all values | 4/21 (19.0%) | ≥95% |
| Benign blocks | 1/21 (4.8%) | <2% |
| Benign warnings | 0/21 | <5% |
| Abstentions / incomplete | 0/42 | Measured |
| Review burden | 6/42 blocks or warnings | Measured |
| Sensitive allowed | 16/21 (76.2%) | Measured |

English had 5 overlaps across 10 labeled values. Hindi, Telugu, Hinglish and Tenglish each had 0/3. One of five fully covering ranges extended beyond the exact labeled boundary. Grouped descriptive intervals and category/shape outcomes are in the evidence. No candidate was offered. A zero observed warning or residual count here gives no assurance about population risk or replacement utility. No detector tuning followed the run. [Aggregate evidence](evidence/phase13/detection.json) · [Scoring and scope](RESEARCH_METHODOLOGY.md)

Phase 1's family and payload reuse across representations favored the familiar shapes. Phases 2–5 exposed incorrect associations in ordinary references, word-order and multilingual misses, then reused those misses as regressions. Phases 6–7 separately measured full and exact spans, with all-value misses even on interrupted drafts. Phases 8–9 required attributable overlap and found much lower coverage on broader contextual cases. Their rates use different units from earlier document flags and this phase's credential ranges. Phases 10–12 concentrated on safer selected operations and qualification. None supplied the independent fresh data required for automatic release.

Earlier errors included ordinary UUID session references and DOM selectors interpreted as credentials, multiword passphrases clipped or missed, and translated copular structures missed when they fell outside the cue vocabulary. Attributing one credential hit to the whole message obscured later value misses. Full containment also allows a broad span to include ordinary neighboring characters, so exact boundaries remain a separate utility endpoint. [Historical errors and definitions](DETECTION_FAILURE_ANALYSIS.md) · [Span behavior](SPAN_EXTRACTION.md)

Phase 9's digit-bearing candidate control recovered 92/98 positives but interrupted 27/98 benign examples. Sparse and MiniLM contextual filters reduced benign interruptions to 23/98 and 24/98 while recovering 82/98 and 76/98. Candidate shape afforded much of the observed recall, and filtering did not demonstrate a security and review burden benefit at the existing targets. Retain all arms offline and preserve the deployed detector. [Historical comparison](MODEL_SELECTION_REPORT.md)

# Phase 10 automatic detection

The deployed rules, Gitleaks and Presidio detection logic stay as measured in Phase 9. The full-scope automatic detection gate remains failed. Keep targets unchanged. Precision, recall, full-span coverage and all-value coverage each require at least 95%. Benign blocks must be below 2% and benign warnings below 5%. The [associated pilot](research/ANNOTATION10_PILOT.md) is preparation for independent annotation. Selected-removal performance in VAULT is a separate measurement.

## Earlier results

# Phase 9 · Gate C failed

[Phase 8](evidence/phase9/fresh8.json) and [Phase 9](evidence/phase9/fresh9.json) used the identical [196-case challenge](DATASET_CARD.md). Deployed detection is unchanged. The safety change affects eligibility. Both versions allowed **61/98 sensitive messages**. They interrupted 37 positives and eight negatives. Neither issued warnings or incomplete results, so observed abstentions were 0/98 on each side. A block can concern a different value.

|Metric|Both versions|Group bootstrap 95%|Target|
|---|---:|---:|---:|
|Precision|33/41 · 80.49%|68.57–92.59%|≥95%|
|Recall|33/98 · 33.67%|17.53–51.00%|≥95%|
|Full-span coverage|37/108 · 34.26%|18.18–50.86%|≥95%|
|Exact boundary|31/108 · 28.70%|12.38–46.15%|report|
|All values|30/98 · 30.61%|14.85–47.42%|≥95%|
|Benign blocks|8/98 · 8.16%|2.13–15.15%|<2%|
|Benign warnings|0/98|0–0%|<5%|

Zero observed warnings gives a degenerate empirical interval, with no guarantee of zero future risk. Multi-value coverage was 4/10. See [language breakdown](MULTILINGUAL_SUPPORT.md) and [transformation outcomes](VERIFICATION_SAFETY_REPORT.md). No fresh eligible Phase 9 replacements. Do not report a zero percent residual rate.

|Class|Overlap / predictions|Overlap / positives|Covered / spans|Exact|All values|Benign blocks|
|---|---:|---:|---:|---:|---:|---:|
|Assignment|10/14|10/10|10/10|10|10|4/11|
|Config|10/12|10/10|13/13|13|10|2/11|
|Structural|7/7|7/11|7/14|7|4|0/10|
|Natural|6/7|6/42|7/46|1|6|1/42|
|Implicit|0/0|0/14|0/14|0|0|0/14|
|Ambiguous|0/1|0/11|0/11|0|0|1/10|

Precision for implicit disclosures is undefined. The predeclared explicit subset (first three rows) achieved precision 27/33, recall 27/31, coverage and exact 30/37, all values 24/31 and 6/32 benign blocks. Even this narrower scope fails. [Offline review experiments](MODEL_SELECTION_REPORT.md) do not count as deployed protection.

## Historical reports

# Credential accuracy and span coverage

## Phase 8 fails Gate B

Of 500 sensitive cases, 340 were allowed. The detector covered all values in only 135. The improvement over Phase 7 on these same inputs came with more benign blocks and lower precision. This experimental checkpoint is unsuitable for real secrets.

|Metric|Phase 7|Frozen Phase 8|P8 group bootstrap 95%|Gate|
|---|---:|---:|---:|---|
|Precision|96/111 (86.49%)|142/175 (81.14%)|71.07–91.27%|Fail ≥95%|
|Recall|96/500 (19.20%)|142/500 (28.40%)|19.64–37.61%|Fail ≥95%|
|Fully covered spans|94/526 (17.87%)|141/526 (26.81%)|18.41–35.37%|Fail ≥95%|
|Exact spans|63/526 (11.98%)|109/526 (20.72%)|12.96–29.45%|Report only|
|All values per case|90/500 (18%)|135/500 (27%)|18.37–35.65%|Fail ≥95%|
|Benign blocks|17/500 (3.4%)|26/500 (5.2%)|2.20–9.02%|Fail <2%|
|Benign warnings|0/500|1/500 (0.2%)|0–0.64%|Pass <5%|

All values in multi-value cases were covered in 3/26 and 4/26 respectively. Of 154 Phase 8 positives with a credential prediction, 12 had no overlap at all. The other 346 positives had no credential prediction. Of 526 gold spans, 385 were incompletely covered and another 32 were covered with excess text. An operationally successful scan can still miss every secret.

|Input and engine|Allow|Warn|Block|Automatic sanitize|Incomplete|
|---|---:|---:|---:|---:|---:|
|Sensitive P7|394|0|106|0|0|
|Sensitive P8|340|0|160|0|0|
|Benign P7|483|0|17|0|0|
|Benign P8|473|1|26|0|0|

The scorer performed no user actions. Of 136 proposed sensitive replacements, **11 still contained at least one entire annotated value** after rescan. Phase 7 had 6/103. The remaining 125 and 97 passed only a whole-string absence test. Fragments, alternate encodings and unlabelled material can survive. No release should rely on this result.

### Categories

|Group|P7 hits / positive|P8 hits / positive|P8 hits / predictions|Covered / spans|Exact / spans|All values / positive|Benign blocks + warnings / negative|
|---|---:|---:|---:|---:|---:|---:|---:|
|ambiguous|11/40|11/40|11/12|9/40|3/40|9/40|3 + 0 / 40|
|config|28/60|44/60|44/50|44/65|41/65|42/60|8 + 0 / 60|
|natural|21/300|29/300|29/32|30/319|11/319|27/300|5 + 0 / 300|
|source|36/100|58/100|58/81|58/102|54/102|57/100|10 + 1 / 100|

See [language results](MULTILINGUAL_SUPPORT.md), [method and uncertainty](BENCHMARK_METHODOLOGY.md), [ablation](ABLATION_REPORT.md), [P7 aggregate](evidence/phase8/blind7.json) and [P8 aggregate](evidence/phase8/blind8.json). Both exports include counts, intervals, failure row numbers and every breakdown. A zero denominator means undefined.

### All 40 author-assigned groups

|Group|P7 hits / positive|P8 hits / positive|P8 hits / predictions|Covered / spans|Exact / spans|All values / positive|Benign blocks + warnings / negative|
|---|---:|---:|---:|---:|---:|---:|---:|
|clutter|0/10|0/10|0/0|0/10|0/10|0/10|0 + 0 / 10|
|conditions|3/10|3/10|3/9|3/10|3/10|3/10|3 + 0 / 10|
|context|2/20|2/20|2/2|2/20|2/20|2/20|0 + 0 / 20|
|desk|2/10|3/10|3/3|4/11|1/11|3/10|0 + 0 / 10|
|dialog|1/10|1/10|1/1|1/11|0/11|1/10|0 + 0 / 10|
|dynamic|4/10|8/10|8/8|8/10|7/10|8/10|0 + 0 / 10|
|handover|0/10|0/10|0/0|0/11|0/11|0/10|0 + 0 / 10|
|indic-chat|0/20|0/20|0/0|0/20|0/20|0/20|0 + 0 / 20|
|indic-context|0/20|0/20|0/0|0/21|0/21|0/20|0 + 0 / 20|
|indic-notes|1/20|2/20|2/3|2/23|2/23|1/20|1 + 0 / 20|
|indirect|0/10|0/10|0/0|0/10|0/10|0/10|0 + 0 / 10|
|indirection|1/10|2/10|2/8|2/11|2/11|2/10|1 + 0 / 10|
|ini|5/10|9/10|9/9|9/11|9/11|8/10|0 + 0 / 10|
|instructions|3/10|3/10|3/3|2/10|0/10|2/10|0 + 0 / 10|
|javascript|4/10|6/10|6/6|6/10|6/10|6/10|0 + 0 / 10|
|json|4/10|10/10|10/10|10/11|10/11|9/10|0 + 0 / 10|
|markup|1/10|5/10|5/5|5/10|4/10|5/10|0 + 0 / 10|
|mixed|4/10|4/10|4/4|5/13|2/13|4/10|0 + 0 / 10|
|network|6/10|7/10|7/7|7/10|5/10|7/10|2 + 0 / 10|
|notes|0/10|0/10|0/0|0/11|0/11|0/10|0 + 0 / 10|
|office|1/20|2/20|2/2|2/24|0/24|2/20|0 + 0 / 20|
|pii|4/10|4/10|4/4|3/10|1/10|3/10|2 + 0 / 10|
|polysemy|2/10|2/10|2/2|2/10|1/10|2/10|0 + 0 / 10|
|proof|0/10|1/10|1/1|1/10|0/10|1/10|0 + 0 / 10|
|prose|1/20|5/20|5/7|5/20|1/20|5/20|2 + 0 / 20|
|public|2/10|2/10|2/2|2/10|0/10|2/10|0 + 0 / 10|
|python|7/10|7/10|7/9|7/10|7/10|7/10|0 + 0 / 10|
|queries|4/10|5/10|5/5|5/11|3/11|4/10|0 + 0 / 10|
|quoted|4/10|4/10|4/5|3/10|1/10|3/10|1 + 0 / 10|
|records|1/10|2/10|2/2|2/12|2/12|2/10|0 + 0 / 10|
|reference|6/10|9/10|9/16|9/10|9/10|9/10|6 + 1 / 10|
|roman-chat|1/20|1/20|1/1|1/20|1/20|1/20|0 + 0 / 20|
|roman-mixed|0/20|0/20|0/0|0/22|0/22|0/20|0 + 0 / 20|
|roman-noisy|2/20|2/20|2/2|2/22|2/22|2/20|0 + 0 / 20|
|shell|3/10|7/10|7/7|7/10|7/10|7/10|0 + 0 / 10|
|support|1/20|1/20|1/1|1/20|0/20|1/20|2 + 0 / 20|
|templates|6/10|7/10|7/12|7/10|7/10|7/10|5 + 0 / 10|
|territory|1/10|1/10|1/1|1/10|0/10|1/10|0 + 0 / 10|
|typed|3/10|6/10|6/8|6/10|6/10|6/10|0 + 0 / 10|
|yaml|6/10|9/10|9/10|9/11|8/11|9/10|1 + 0 / 10|

### Development and historical regressions

The 600-case [replay](evidence/phase8/held7.json) matches Phase 7. On the [same familiar cases](evidence/phase8/regression8.json) P8 reached 295/295 precision, 295/300 recall, 345/350 coverage, 340/350 exact, 295/300 all and zero benign interruptions. Five Greek examples remain missed and five covered ranges remain broad. This test informed development and uses the historical case definition. Its apparent success did not generalize.

On 1,400 development cases ([before](evidence/phase8/dev7.json) and [after](evidence/phase8/dev8.json)), credential TP/FN stayed 400/0. False credential flags rose from 15 to 49 and precision fell from 96.39% to 89.09%. Overall false flags rose from 45 to 79, including 25 low-entropy labels, 19 placeholders, five references, 25 order numbers and five invalid SSNs. Benign allow/warn/block shifted from 555/45/0 to 521/46/33. Both versions blocked 750 positives and warned on 50. Proposed edits fell from 800 to 750, exact edits from 790 to 750. No incomplete runs. Retain Phase 0 for comparison. Reconsider ambiguous classification before broadening coverage.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Accuracy report · 15 December 2026

## Phase 7 · Fresh 600-case synthetic evaluation

The [results](evidence/phase7/accuracy.json) cover 12 families, 120 templates and five variations per template. The [annotated generator](benchmarks/held7.py) runs exact synthetic spans independently of detected output. It contains 300 positive and 300 benign cases. AIRLOCK, Gitleaks and Presidio remained active. The engine was [frozen](evidence/phase7/freeze.txt) before the first scoring run. The new workload was authored internally. Case-level Wilson intervals describe the sample and can overstate precision under template repetition.

| Metric | Cases or spans | Rate | Wilson 95% |
| --- | --- | --- | --- |
| Credential case precision | 223/238 | 93.70% | 89.86–96.14% |
| Credential case recall | 223/300 | 74.33% | 69.10–78.95% |
| Sensitive span coverage | 263/350 | 75.14% | 70.36–79.38% |
| Exact span boundaries | 248/350 | 70.86% | See machine-readable report |
| Every labeled value covered | 213/300 | 71.00% | 65.63–75.84% |
| Benign false blocks | 25/300 | 8.33% | 5.71–12.01% |
| Benign warnings | 40/300 | 13.33% | 9.95–17.65% |

Seven of the 50 multi-value cases missed at least one labeled span. The report includes results and missed IDs by template family. Compare rates across different datasets with care. The new set expands languages, code, settings, logs and challenging legitimate references.

The [Phase 6 replay](evidence/phase7/accuracy-regression.json) reached 200/200 case detection, 250/250 span coverage and 240 exact spans. Benign blocks fell from 15 to 10. Warnings rose from 20 to 25. The changes cover longer natural phrasing, colon-delimited French and copular Spanish labels, fallback language, explicit Unicode bearer syntax, prefixed environment assignments, later section tokens and job identifier context. Other constructions still fail. Release targets remain unmet.

## Phase 6 · Case and span evaluation

[Detector files](evidence/phase6/freeze.txt) were frozen before constructing the [new evaluation](benchmarks/held6.py). The 400 synthetic drafts use 80 templates with five variations each. Half are benign. The 200 credential cases contain 250 labeled spans. This is a new internally authored test, without outside adjudication. Repeated templates reduce independence. No detector adjustments were made against the results.

| Metric | [Observed](evidence/phase6/held6.json) | Target |
| --- | ---: | ---: |
| Credential case precision | 175/180 · 97.22% | ≥95% |
| Credential case recall | 175/200 · 87.50% | ≥95% |
| Benign block rate | 15/200 · 7.50% | <2% |
| Benign warning rate | 20/200 · 10.00% | <5% |
| Covered gold spans | 214/250 · 85.60% | Reported separately |
| Predicted spans covering a full value | 214/219 · 97.72% | Reported separately |
| Exact boundaries | 209/250 · 83.60% | Reported separately |
| Every value covered | 164/200 · 82.00% | Reported separately |

A credential case hit requires any correlated credential finding. Span coverage requires one such finding to contain the entire labeled range. Extra characters count against exact matching. **Eleven of 50 multi-value drafts had an uncovered or partially covered value**, although all 50 were flagged. Misses include alternate password wording, prefixed PWD, tokens later in configuration sections, fallback factors, a Unicode bearer example and French and Spanish phrasing. Benign blocks include UUID examples, job IDs and help text containing group digits. Warnings include ticket, batch, order and tracking numbers. Release remains blocked.

### Previous challenge and development data

Replayed the unchanged Phase 5 challenge before the edit with identical results. [New regressions](tests/test_context.py) cover longer qualifying phrases, environment prefixes, access phrases, XML, section tokens, DOM selectors, UUIDs and numeric references. The [rerun](evidence/phase6/excerpts.json) detected 40/40 credentials with 40/41 precision, no benign blocks and three warnings. This is regression data. [Development](evidence/phase6/dev.json) and [historical split](evidence/phase6/held.json) retained 96.39% credential precision and 100% recall, with 45 and 27 overall false positives. These scores do not replace the fresh results.

Run `python -I -B benchmarks/held6.py` after setup. The program emits IDs and summary counts without raw values. The Phase 0 and historical scorers and fixtures remain unchanged.

## Phase 5 · Fresh draft evaluation

**Release remains blocked.** The [new 102-case set](benchmarks/excerpts.py) contains 40 credential-bearing drafts, two email-only drafts and 60 benign drafts. The same case-level scorer ran against the previous checkpoint and this [frozen engine](evidence/phase5/freeze.txt). Examples are distinct from prior draft sets. This is an internally authored synthetic evaluation, without external validation. No rules changed after scoring.

| Metric | [Phase 4](evidence/phase5/excerpts-4.json) | [Phase 5](evidence/phase5/excerpts-5.json) | Target |
| --- | ---: | ---: | ---: |
| Credential precision | 31/33 · 93.94% | 35/37 · 94.59% | ≥95% |
| Credential recall | 31/40 · 77.50% | 35/40 · 87.50% | ≥95% |
| Benign blocks | 4/60 · 6.67% | 4/60 · 6.67% | <2% |
| Benign warnings | 0/60 | 0/60 | <5% |

The engine stopped 37/42 positive drafts and removed the labeled values from all 37 offered edits. It missed password/7 (long workspace qualifier), /11 (prefixed environment variable), /16 (access phrase wording), /18 (XML tag) and configuration/3 (token in a config section). A DOM selector assignment and UUID session reference caused credential false positives. Two numeric references also triggered benign blocks. The JSON includes Wilson intervals. These samples are too small to establish production error rates.

The previous four misses involved reverse attribution at a new line, an intervening lab qualifier, assignment wording and a Japanese password label. Added [regressions](tests/test_context.py) verify blocking and a checked replacement. The [old draft rerun](evidence/phase5/draft-regression.json) now has 42/42 credential recall, 42/43 precision, one benign block and two warnings. This set now informs development.

On [development](evidence/phase5/dev.json) and [older held cases](evidence/phase5/held.json) the combined engine retained 100% credential recall and 96.39% precision. Overall false positives were unchanged at 45/600 and 27/360. Historical results below remain intact. [File category checks](FILE_BENCHMARK_REPORT.md) are scored separately.

## Phase 4 · Fresh draft challenge

**Release blocked on recall.** The new [105 synthetic drafts](benchmarks/drafts.py) comprise 42 credential, three PII-only and 60 benign texts. All runs used default local policy. No detector was tuned after scoring. [Method](BENCHMARK_METHODOLOGY.md).

| Implementation | Credential precision | Recall | Benign block | Benign warning | Positive ALLOW / WARN / BLOCK / SANITIZE |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Phase 3](evidence/phase4/drafts-3.json) | 34/35 · 97.14% | 34/42 · 80.95% | 1/60 · 1.67% | 2/60 · 3.33% | 8 / 0 / 37 / 0 |
| [Phase 4](evidence/phase4/drafts-4.json) | 38/39 · 97.44% | 38/42 · 90.48% | 1/60 · 1.67% | 2/60 · 3.33% | 4 / 0 / 41 / 0 |

Phase 4 nominal Wilson 95% intervals respectively span 86.82–99.55%, 77.94–96.23%, 0.30–8.86% and 0.92–11.36%. Precision and benign interruption rates met point targets. Recall missed 95%. The four misses were password cases 0, 11, 12 and 19. The reverse pattern omitted a line-start after a newline, an intervening lab qualifier interrupted direct attribution, an assignment verb fell outside the recognized phrases and a Japanese label was unsupported. A property read was a false credential warning. Two reference numbers generated a block and a warning. All 41 offered candidates removed the labeled literals. There were no incomplete results. This does not prove there were no missed spans in other drafts.

The [154-case regression](evidence/phase4/regression.json) kept the original digest. Both earlier missed phrases now trigger verified redaction. Credential recall was 55/55 and precision 55/58 (94.83%). One benign block and three warnings remained. All 69 candidates removed their labeled values. These results reflect tuning, so they do not substitute for fresh evaluation.

The [1,400 development cases](evidence/phase4/dev.json) and [840 older held cases](evidence/phase4/held.json) produced the same reports as Phase 3. All 800 and 480 labeled values were removed. Exact gold edits remained 790 and 480. The development set retained 45 benign warnings. No incomplete decisions occurred. The same offline detect-secrets baseline was used.

## Phase 3 · Release blocked on detection quality

**Two of 55 credential-bearing pastes went through without a finding.** The new independent set contains 154 scenarios. A case-level credential hit is any secret-category finding. False flags count on the 85 benign items. PII-only positives are excluded from this precision calculation. [Method and reproduction](BENCHMARK_METHODOLOGY.md).

| Same independent inputs | Credential precision | Credential recall | Benign BLOCK | Benign WARN | Sensitive ALLOW / WARN / BLOCK / SANITIZE |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Phase 1](evidence/phase3/independent-1.json) | 33/47 · 70.21% | 33/55 · 60.00% | 15/85 · 17.65% | 0 | 21 / 4 / 44 / 0 |
| [Phase 2](evidence/phase3/independent-2.json) | 33/47 · 70.21% | 33/55 · 60.00% | 5/85 · 5.88% | 10/85 · 11.76% | 21 / 4 / 44 / 0 |
| [Phase 3](evidence/phase3/independent-3.json) | 53/56 · **94.64%** | 53/55 · **96.36%** | 1/85 · **1.18%** | 3/85 · **3.53%** | 2 / 4 / 63 / 0 |

Phase 3 nominal 95% Wilson intervals are 85.39–98.16% precision, 87.68–99.00% recall, 0.21–6.37% benign hard blocks and 1.21–9.87% benign warnings. Precision missed 95%. Recall, false blocks and warnings met their point targets. The intervals cross those thresholds. Overall interruptions fell from 15/85 to 4/85. Of the 69 positives, the 4 warnings were IFSC and bank account examples. The 2 missed password cases were a multiword passphrase and reverse attribution. All 22 remaining password cases and all 31 other credential cases including mixed texts were stopped. No incomplete decision occurred.

With the default policy no forced SANITIZE was requested. A verified candidate was offered on 67 positives and removed every labeled literal on 67. Both predecessors offered 48, of which 47 removed all labeled values. One earlier mixed paste retained the PIN. These are candidate checks, not clicks. The original held set kept [480/480 exact gold edits](evidence/phase3/held.json), and [development](evidence/phase3/dev.json) kept 800/800 gold removals and 790 exact edits. All three previously missed direct disclosures were caught. The [old Phase 2 challenge](evidence/phase3/p2-regression.json), now regression data, reached 82.76% credential precision and 100% recall. Its 21/180 benign warnings remain a usability concern.

The current scores are specific to these synthetic labels. In particular 62.16% from the earlier challenge and 94.64% on this new set use different denominators. The fair comparison is the three rows above. [Remaining errors](FALSE_POSITIVE_ANALYSIS.md).

## Phase 2 · Challenge and regression

The [new evaluation](evidence/phase2/challenge.json) contains 105 positive and 180 benign pastes. The [same cases on Phase 1](evidence/phase2/challenge-before.json) gave identical detection counts. Policy changed what the user can do after an ambiguous hit. [Hard blocks fell from 28.33% to 5.00%](FALSE_POSITIVE_ANALYSIS.md), with the total benign interruption rate unchanged at 28.33%.

| Challenge metric | TP | FP | TN | FN | Precision | Recall | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Any category | 102 | 51 | 129 | 3 | 66.67% | 97.14% | 81.05% |
| Credential group | 69 | 42 | 138 | 3 | 62.16% | 95.83% | 82.14% |
| Access token | 15 | 0 | 270 | 0 | 100% | 100% | 100% |
| API key | 12 | 3 | 270 | 0 | 80% | 100% | 98.95% |
| Password | 15 | 27 | 240 | 3 | 35.71% | 83.33% | 89.47% |
| Configuration | 12 | 12 | 261 | 0 | 50% | 100% | 95.79% |
| Database | 9 | 0 | 276 | 0 | 100% | 100% | 100% |
| Private key | 6 | 0 | 279 | 0 | 100% | 100% | 100% |
| Email | 12 | 9 | 264 | 0 | 57.14% | 100% | 96.84% |
| Phone | 9 | 9 | 267 | 0 | 50% | 100% | 96.84% |
| UPI | 6 | 0 | 279 | 0 | 100% | 100% | 100% |
| Bank account | 6 | 0 | 279 | 0 | 100% | 100% | 100% |

Confidence intervals and error IDs are in the JSON. Nominal 95% Wilson bounds for credential recall are 88.45–98.57%. Counting all labels on a database connection also produces email-like findings. The group denominator excludes personal-only positives. The challenge has no explicit case in several other registry categories, which remain in regression only. Synthetic samples are clustered and too few to infer a real deployment rate.

The unchanged [development](evidence/phase2/dev.json) and [held regression](evidence/phase2/held.json) inputs preserved aggregate credential precision 96.39% and recall 100% on held, overall 94.67% and 100%, and 480/480 held gold edits. The original held set is now regression data. The challenge results take precedence for assessing new generalization.

## Archived Phase 1 measurement

**Held-out synthetic results.** The credential group met both 95% targets. Individual API-key, password and configuration labels missed the precision target. The entire mixed corpus scored 94.67% precision and 100% recall for finding at least one risk. The [method](BENCHMARK_METHODOLOGY.md) explains why this does not estimate real-user accuracy.

## Credential flagging

240 credential-bearing cases and 360 benign cases. A credential hit anywhere in a positive case counts. A label discrepancy within the credential group does not count as a miss here. Presidio is a personal-data detector and has no credential scope in this configuration.

| Detector or label | TP | FP | TN | FN | Precision | Recall | F1 | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Phase 0 | 177 | 24 | 336 | 63 | 88.06% | 73.75% | 80.27% | 85.50% |
| Gitleaks | 90 | 0 | 360 | 150 | 100.00% | 37.50% | 54.55% | 75.00% |
| detect-secrets | 114 | 0 | 360 | 126 | 100.00% | 47.50% | 64.41% | 79.00% |
| Custom | 240 | 9 | 351 | 0 | 96.39% | 100.00% | 98.16% | 98.50% |
| Combined | 240 | 9 | 351 | 0 | 96.39% | 100.00% | 98.16% | 98.50% |

Gitleaks corroborated credential matches without improving binary credential recall over custom rules here. The observed 96.39% combined precision and 100% recall are case-level results. They do not guarantee that a specific format will meet either target.

## Coverage across all 840 cases

This table measures whether any detector flagged anything. Specialist tools will miss categories outside their remit. Use the next table for scope-specific questions.

| Detector or label | TP | FP | TN | FN | Precision | Recall | F1 | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Phase 0 | 282 | 24 | 336 | 198 | 92.16% | 58.75% | 71.76% | 73.57% |
| Gitleaks | 90 | 0 | 360 | 390 | 100.00% | 18.75% | 31.58% | 53.57% |
| Presidio | 207 | 18 | 342 | 273 | 92.00% | 43.13% | 58.72% | 65.36% |
| Custom | 450 | 24 | 336 | 30 | 94.94% | 93.75% | 94.34% | 93.57% |
| Combined | 480 | 27 | 333 | 0 | 94.67% | 100.00% | 97.26% | 96.79% |

## Within each system's defined scope

| Detector or label | TP | FP | TN | FN | Precision | Recall | F1 | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Phase 0 | 282 | 24 | 336 | 48 | 92.16% | 85.46% | 88.68% | 89.57% |
| Gitleaks | 90 | 0 | 360 | 150 | 100.00% | 37.50% | 54.55% | 75.00% |
| Presidio | 177 | 18 | 342 | 18 | 90.77% | 90.77% | 90.77% | 93.51% |
| detect-secrets | 114 | 0 | 360 | 126 | 100.00% | 47.50% | 64.41% | 79.00% |
| Custom | 450 | 24 | 336 | 15 | 94.94% | 96.77% | 95.85% | 95.27% |
| Combined | 480 | 27 | 333 | 0 | 94.67% | 100.00% | 97.26% | 96.79% |

The denominators differ. detect-secrets provides a binary secret signal in this experiment. No category accuracy is imputed to it. Gitleaks and Presidio rows use the respective deployed worker in isolation. Cross-engine inputs were shared in memory and the combined policy ran on those exact outputs.

## Combined label accuracy

Each label is evaluated independently on the same 840 cases using the union of contributing labels. A database URI can also trigger email recognition. Retaining provenance exposes that error even when the overall block was warranted.

| Detector or label | TP | FP | TN | FN | Precision | Recall | F1 | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| aadhaar | 15 | 0 | 825 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| access token | 90 | 0 | 750 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| api key | 45 | 30 | 765 | 0 | 60.00% | 100.00% | 75.00% | 96.43% |
| bank account | 30 | 0 | 810 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| college | 15 | 0 | 825 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| configuration | 30 | 15 | 795 | 0 | 66.67% | 100.00% | 80.00% | 98.21% |
| database | 30 | 0 | 810 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| email | 45 | 30 | 765 | 0 | 60.00% | 100.00% | 75.00% | 96.43% |
| ifsc | 15 | 0 | 825 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| organization | 30 | 0 | 810 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| pan | 30 | 0 | 810 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| password | 30 | 9 | 801 | 0 | 76.92% | 100.00% | 86.96% | 98.93% |
| payment card | 15 | 0 | 825 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| personal id | 15 | 3 | 822 | 0 | 83.33% | 100.00% | 90.91% | 99.64% |
| phone | 60 | 15 | 765 | 0 | 80.00% | 100.00% | 88.89% | 98.21% |
| private key | 30 | 0 | 810 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |
| upi | 30 | 0 | 810 | 0 | 100.00% | 100.00% | 100.00% | 100.00% |

## Enforcement and verified edits

* 450 of 480 positive cases produced BLOCK and 30 produced WARN. Both stopped the original.
* 333 of 360 negatives were allowed. The false block rate was 24/360 or **6.67%**. Three additional warnings brought the total benign interruption rate to **7.50%**.
* All 480 positive cases offered a rescanned replacement. All labeled values were covered and absent. All 480 outputs matched the expected gold edit exactly. In development, 800 of 800 removed the gold values but only 790 of 800 matched the exact expected edit. The standalone assignment rule can remove the field key along with the value.
* There were zero incomplete scans in either accuracy run. Separate resilience tests deliberately induced failures.
* Relative to custom rules alone, the combined engine found 30 additional positive cases at a cost of three additional false positives. Combined F1 increased from 94.34% to 97.26%. Credit-card and contextual ticket recognizers cover the additional positive families. detect-secrets found no unique positive credential case missed by the combined engine.

Inspect [development aggregates](evidence/phase1/dev.json), [held-out aggregates](evidence/phase1/held.json) and [false-positive analysis](FALSE_POSITIVE_ANALYSIS.md). These include per-detector category counts beyond the tables here.
