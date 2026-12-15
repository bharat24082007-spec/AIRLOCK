# VAULT controlled benchmark

Run `python -I -B benchmarks/vault10.py` after the regular Windows setup. The lab supplies synthetic drafts and explicit selections across 16 families and 14 operation variants. Families vary language, Unicode composition, emoji, punctuation, passphrases, repeated values, code, configuration, newline handling and benign digits. A separate fixture builder expands original target positions and expected masks. The candidate generator and verifier receive only the explicit user selections and target set. The benchmark author also wrote the runner. A separate model session reviewed it and reproduced all 224 cases with in-memory scan and audit substitutes. The release evidence uses actual detectors and temporary SQLite.

|Metric|Observed|
|---|---:|
|Scenarios|224|
|Independently matched occurrences|272|
|Exact preview before verification|192|
|Eligible selected edits, unaffected text preserved|96|
|Correct refusals|128|
|Stale, expired or cancelled identity refusals|48|
|Mandatory values remaining in eligible output|0|
|Unauthorized approval and handoff retries allowed|0 of 256|
|Eligible results removing every labeled value|32|
|Eligible results retaining an unselected labeled value|64|

This is deterministic edit qualification. It gives no automatic credential recall estimate. Production utility outside these workflows requires evaluated human selection. Browser copy, saved-byte identity, refused handoff and receiver behavior are in [the browser evidence](AUTOSAVE_RECEIVER_EVIDENCE.md). [Transformation analysis](TRANSFORMATION_UTILITY_REPORT.md)
