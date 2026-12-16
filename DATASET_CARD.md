# Phase 13 public challenge and independent evaluation plan

The [public challenge](research/proving_cases.py) is 21 model-authored same-value counterfactual pairs (42 texts, 22 labeled credential spans). It groups variants by pair and uses digit-free, mixed, digit-heavy, multiword, Unicode, placeholder, long, short and multiple-value cases across English, Hindi, Telugu, Hinglish and Tenglish. Each synthetic type is equally represented across sensitive and ordinary contexts within its pair. Language, length and scenario differences across pair families remain confounded. English has nine pairs and each other track has three. Credential presence and exact spans were authored with the fixtures. The invalid private-key illustration is deliberately unusable.

The scorer, scenario source, policy and lock digests are embedded in [the result](evidence/phase13/detection.json). The entire set is public practice or internal challenge material. A post-score string check compared it against the 1,196 Phase 8 and 9 texts. It found zero exact normalized matches and zero near matches at word-bigram Jaccard ≥0.55 with at least four shared bigrams after NFKC, case folding and label-marker removal. This check covers that limited comparison. A custodian still needs to assess semantic overlap, translations and earlier sets for a new held-out evaluation. [Methodology](RESEARCH_METHODOLOGY.md)

## Historical documentation

# Phase 10 annotation pilot

[56 synthetic examples](research/ANNOTATION10_PILOT.md), 14 related groups, seven language varieties, 28 positives and 28 credential negatives. Each digit-presence × outcome × cue cell has seven examples. Groups include the same candidate under sensitive and benign context. Code-point boundaries include accents, emoji and a newline. The separate author and initial annotator were one model session with no detector or historical dataset access. Independent second annotation and human review are pending. No model tuning or scoring was done. The pilot is a review packet, with two credential categories and limited sample size.

## Phase 9 dataset

# SENTINEL dataset card

[blind9.jsonl](benchmarks/blind9.jsonl) is a synthetic challenge authored by a separate model session with no access to code, past scores or rows. The author delivered a sealed digest before evaluation. This is internal validation. Human and native-speaker adjudication remain pending. No personal documents, credential collections or private messages.

* SHA-256 `72c0ceb78fd3fa105085f0f36d9d08eede9c45f31d69b4dcb29a6ec9f7017aed`. UTF-8 JSON Lines with string id, group, lang, kind and marked. Remove « » before computing half-open Unicode code-point intervals. Multiple intervals permitted.
* 196 unique messages, 28 related scenario groups of seven, 98 positives and 98 credential negatives, 108 marked values, ten multi-value positives. Each language has 14 positives and 14 negatives. Related scenarios need not be literal translations.
* Families include explicit assignments, configuration, structural material, conversational and indirect disclosures, discussions, examples and ambiguous contrasts. The author marked complete credential material, including paired access identifiers in s149, s152 and s153. URL spans cover passwords only. Partial hints such as s072 are negative for complete credentials. Placeholders such as s135 and s158 are negative. Alternative definitions would require separately versioned labels.
* The independent model reviewer saw no clear boundary errors. Digit imbalance is severe. 105/108 targets and 95/98 positive messages contain digits against 48/98 negative messages. A post-freeze shape control alone attained 92/98 overlap hits but alerted on 27/98 negatives. This limits semantic conclusions. See [controls](evidence/phase9/recheck.json).
* No group crossed the frozen near-match threshold against retired material. Exact target comparisons against Phase 8 were case-folded. Similar meanings, shared vocabulary and translation leakage remain possible. Keep full-denominator results even if a future duplicate audit flags cases.

## Training and validation

[Phase 8](benchmarks/blind8.jsonl) remains byte-identical. Earlier sets are regression only. `sentinel9.split` reserves 12 whole groups (320 messages) and removes two more from training (indic-chat and prose, 80 messages), leaving 26 groups and 600 messages. Initial 680-row work shared three undigitized targets across four validation occurrences. The reviewer identified that leakage. We discarded those fitted weights and retrained. No fresh examples were used. These historical partitions are development diagnostics, as previous failure analysis already exposed them.

The retrospective data contains multilingual prose, assignments, technical settings, multi-value messages, source, public identifiers and difficult counterexamples. It lacks reliable human judgments and broad representation of everyday writing. There is no transformer fine-tuning corpus or license to train on personal inputs. Keep all published challenges retired.
