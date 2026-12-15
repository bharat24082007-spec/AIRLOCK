# Phase 9 grouped development comparison

[Measurements](evidence/phase9/deep.json) on 160 positive and 160 credential-negative rows, 166 spans and six multi-value cases. Base is the complete three-engine detector with the new text guard. Its credential spans and decisions reproduce Phase 8 on all 1,000 retired cases. Review is simulated and does not approve an edit. Interruptions are negative blocks plus added reviews. All rows had zero WARN.

|Arm|Hits / predicted|Recall hits|Covered|Exact|All|Multi full|Negative interruptions|P50 / P95 / P99 ms|
|---|---:|---:|---:|---:|---:|---:|---:|---|
|Base|35/54|35|35|31|34|0|11|6.85 / 12.18 / 17.35|
|Base plus literal structure|38/56|38|39|35|38|1|12|6.92 / 12.24 / 17.44|
|Digit candidates|130/245|130|136|133|130|6|114|0.02 / 0.04 / 0.06|
|Sparse document filter|108/122|108|113|111|108|5|14|0.12 / 0.21 / 0.32|
|Token labels|84/131|84|83|82|79|2|44|0.16 / 0.27 / 0.40|
|Base plus structure and token|89/147|89|90|88|86|2|55|7.11 / 12.68 / 17.61|
|Base plus token and sparse agreement|76/99|76|78|76|74|2|20|7.11 / 12.68 / 17.61|
|MiniLM document filter|79/94|79|82|81|79|3|15|6.81 / 15.55 / 18.96|
|Base plus token and MiniLM agreement|63/85|63|64|63|61|1|17|14.04 / 25.56 / 31.97|

Standalone timings exclude production detection. Hybrid timings include the shared feature and structural work even when an arm does not consume all results. Cold detector start is included in the sample, reported separately in [performance](PERFORMANCE_REPORT.md). Only 139/166 gold spans are exactly representable as one candidate token on this split. There is no learned reconstruction for missing boundaries. The [selection report](MODEL_SELECTION_REPORT.md) explains the fresh comparisons.

## Historical reports

# Detector contribution and alternatives

## Same 1,000 cases, same overlap and containment rules

|Evidence retained|Hits / predicted|Hits / 500|Covered / 526|Exact / 526|Full / 500|
|---|---:|---:|---:|---:|---:|
|Phase 7 complete|96/111|96|94|63|90|
|Gitleaks alone|4/4|4|4|4|4|
|New structure only|111/141|111|109|105|104|
|Structure + Gitleaks|113/143|113|111|107|106|
|All AIRLOCK rules including contextual|141/174|141|140|108|134|
|AIRLOCK + Gitleaks|142/175|142|141|109|135|
|Complete with Presidio|142/175|142|141|109|135|

[Scorer](benchmarks/score8.py) reinterprets cached first-pass hits from each case with the same correlation policy. Structure selects `aegis-` rules except reverse and attribution. Local also includes legacy, format, entropy and conversation logic. Results measure marginal evidence after merging. The local difference cannot be credited to a single semantic feature. No learned classifier is deployed. Gitleaks contributes one unique case to the full local detector here. This corpus emphasizes arbitrary disclosures and cannot test the breadth of provider formats. Presidio contributes PII evidence and can change policy even where credential counts tie. Keep both and evaluate their intended tasks separately.

## Lab alternatives

After freeze, [bounded experiments](benchmarks/alternatives8.py) on the retired 600 examples produced [these measurements](evidence/phase8/alternatives.json). Narrow prototypes count exact **value strings**, which can overcount repeated values. They do not establish location accuracy. Each predicted case had a matching value and no benign case was flagged on this familiar set.

|Extractor|Cases with exact value / 300|Values / 350|Parse exceptions|P99 ms|
|---|---:|---:|---:|---:|
|Python tokenize assignment|20|20|10|0.0982|
|Python AST assignment|5|5|530|0.1935|
|JSON top-level keys|5|5|595|0.0062|
|TOML top-level keys|10|10|590|0.0157|
|AEGIS extraction|235|255|0|0.0413|

Most snippets are not complete programs or complete configuration files. Keep bounded token relationships and optional JSON/TOML hints. Limit [Python AST](https://docs.python.org/3/library/ast.html) to the lab given depth, language and UTF-8 offset concerns. [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) offers error-tolerant parsing. Grammar-specific binaries, licenses, byte maps and Windows worker tests would be needed. No Tree-sitter speed or recall was measured.

A six-fold family holdout using binary token counts with multinomial naive Bayes had TP 230, FP 165, FN 70, precision 58.23%, recall 76.67%, Brier 0.2429 versus 0.25 for constant 0.5. It provides no boundaries. The [calibration guide](https://scikit-learn.org/stable/modules/calibration.html) explains why a loss alone cannot establish calibrated confidence. No final-set calibration. A separate Windows lab imported [ONNX Runtime](https://onnxruntime.ai/docs/get-started/with-python.html) 1.32.0 in 1,023 ms at +31.71 MiB RSS. This excludes inference and weights. No adequately licensed and independently annotated multilingual token or sequence model was qualified. Model size, tokenizer alignment, native dependencies, model provenance and startup cost remain unmeasured. Keep this experiment outside deployment.
