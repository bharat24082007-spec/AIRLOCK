# False-positive analysis

Held-out evaluation produced 27 benign interruptions across three families. See [the counts](evidence/phase1/held.json) and [method](BENCHMARK_METHODOLOGY.md).

| Family | Held-out interruptions | Cause and trade-off |
| --- | ---: | --- |
| Order number | 15 | Ten digits can satisfy an Indian or North American phone shape. A phone can appear in an order note, so suppressing the whole context would create blind spots. Evaluate nearby order labels and separators on fresh negatives. |
| Password examples | 9 | Example text, required-field instructions and masked strings resemble literal assignments. Bare typed null and boolean values and selected environment references were handled during development. A literal unquoted password resembling one of those expressions can be missed. |
| Invalid US identifier | 3 | A regional recognizer and the deterministic rule disagree on a malformed example. The resulting warnings were counted as interruptions. Review structural vetoes against an independent set. |

The binary counts also hide secondary labels. An email-shaped component in a database URI can cause a second classification. A token inside a configuration assignment can trigger both labels. Gitleaks rules without an explicit mapping fall into a broad API-key category. The union retains these labels and therefore penalizes excess classifications. The per-label table in [the accuracy report](ACCURACY_REPORT.md) makes these errors visible.

The combined engine improves recall for this synthetic set but slightly increases benign interruptions versus custom matching. No synthetic success establishes coverage for leaked tokens from unfamiliar providers, transliterated text, partially pasted values or obfuscated credentials. Collect a new, separately authored holdout before evaluating any proposed suppression. Never store user clipboard examples to build that corpus.
