# Phase 9 diagnosis of Phase 8

The [trace](evidence/phase9/trace.json) indexes the original 1-based rows with overlapping failure tags, one observed stage per annotated span in order, and rule IDs. [Reproduction code](benchmarks/audit9.py) checks health before attribution. All 340 sensitive allows, 12 predictions with no correct overlap, 26 credential-negative blocks, one warning, 22 incomplete multi-value cases and 11 residual outputs are included. See [all residual explanations](VERIFICATION_SAFETY_REPORT.md).

|Earliest observable issue|Spans|Interpretation|
|---|---:|---|
|No matched label or linked candidate|173|Unfamiliar terminology, implicit context or different syntax|
|Label somewhere but no linked candidate|207|An unrecognized relation, argument order, inflection or distant value can break association|
|Clipped overlap|5|Value boundary extraction failed|
|Broad interval already present|30|Containment hides extra material|
|Exact raw interval broadened during overlap merging|2|Correlation lost precision|
|Exact|109|No boundary mismatch|

The first three rows account for all 385 uncovered spans. The label test uses substring matching anywhere. It can count incidental words or miss labels known to another detector. These are reproducible diagnostic strata, not proof of a unique causal stage. No uncovered target was first lost solely in the observed candidate-filter or interpretation branch. The vocabulary and fixed connector rules expect a nearby, often following, value. Blind8 rows 1, 5, 8 and 10 illustrate reversed instructions, coordination, indirect support authentication and a second value with an omitted label. Replacing one marker per phrase cannot model those relationships. Only 29/300 natural positives overlapped.

## Evaluation audit

Replays of [Phase 7](evidence/phase9/p7.json) and [frozen Phase 8](evidence/phase9/freeze.json) matched every historical JSON field except timing. On the same 500 positives Phase 7 had 100 cases with any credential prediction and 96 overlaps. Phase 8 had 154 and 142, a 2.4 point recall cost from scoring location. Phase 8 precision is 142/175, recall 142/500, coverage 141/526, exact 109/526 and all values 135/500. The older 600-case set still gives 295/300 hits under both definitions on the retained detector. Composition and phrasing dominate this discrepancy. Difficulty and translation effects cannot be isolated from these samples.

There was one duplicate masked four-gram shape beyond the first occurrence. Related translations and generic vocabulary recur. Lines 195, 214, 332 and 655 contain email information despite credential-negative labels. Blocking them need not be erroneous under the broader privacy policy. Lines 105, 209, 830 and 931 depend on context or placeholder conventions. No difficult cases were removed or original labels edited. No independent linguistic certification, translation correction or personal-information quality claim. Preserve original counts. [New data limitations](DATASET_CARD.md).

## Historical reports

# Root causes of missed credentials

## Phase 7 replay and Phase 8 failure analysis

The [600-case result](evidence/phase8/held7.json) reproduces the original digest and counts. We traced detections before correlation and compared gold intervals with final unions. ID shorthand below uses the family and one-based template in [held7](benchmarks/held7.py). Each template has five substitutions unless specified.

|Rank|Cases without a credential finding|Count|Earliest failure|
|---|---|---:|---|
|1|languages 1, 4, 7, 8, 9, 10|30|Missing label, connector or association in the source language|
|2|conversation 5, 7, 10|15|No candidate across altered word order or intervening words|
|2|log 4, 5, 7|15|Missing field or value association in mixed syntax|
|4|settings 6, 10|10|Structured scalar or composite key missed|
|5|application 9|5|Method receiver and credential setter relationship missed|
|6|log 2/4 and 3/4|2|Non-ASCII start outside the supported header alphabet|

The 77 case misses omit 77 ranges. Five more have no overlap in otherwise detected multi 7 cases, where the second disclosure is missed. Five have clipped matches at punctuation in log 2/5, 3/5, multi 5/5, settings 4/5 and multi 8/5. These 82 absent and five partial matches account for all **87 uncovered values**. Another 15 covered ranges were too wide, five each for settings 2, application 3 and multi 10. Whole assignment capture, URI and email union, and quote consumption damage edit fidelity. Thus 350 − 87 − 15 = 248 exact.

Raw evidence did not support blaming policy or later deduplication for those 77 misses. Correlation can amplify boundary errors. There was no reason to relabel a disclosed value as benign because its characters look unusual. Numeric variation in explanations 2, 4 and 7 defeated discussion handling for 15 false blocks. Phone heuristics on identifiers 6 and 10 added 10 blocks. Another 40 benign items triggered phone warnings. Some business references are genuinely indistinguishable from phone numbers without context.

### Fresh failures

See [the new comparison](ACCURACY_REPORT.md). The biggest remaining gap is natural language with only 29/300 overlaps. The regression vocabulary and nearby field relationships failed to transfer. Twelve positive cases had a credential finding in the wrong place, and 22/26 multi-value cases lacked full coverage. The [failure ledger](evidence/phase8/blind8.json) indexes rows without repeating values. It records 11 residual cases. No post-score exception was introduced. A second trained annotator should review boundaries and counterfactual labels before the next evaluation.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Root causes of the Phase 2 errors

[Replay with per-rule evidence](evidence/phase3/diagnose.txt) on the archived engine shows 69 credential hits among 72 credential-bearing pastes, with 42 false positives on 180 benign pastes. Precision was 69 / 111 = 62.16%. A finding counts even when policy warns. The 42 errors represent 14 base snippets, each in three contexts.

| Rank by false flags | Evidence and input | Count | Diagnosis |
| --- | --- | ---: | --- |
| 1 | AIRLOCK password-assignment on password documentation | 18 | Fifteen unquoted examples already scored 0.40 and warned. Three quoted examples scored 0.97 and blocked. A quote does not prove a deployed secret. The benchmark calls these benign, but an actual weak password could be identical. |
| 2 | AIRLOCK password-assignment on comparisons or property reads | 9 | 0.48 expression hits. A comparison operator could be captured as the value. In three equality cases candidate verification then failed, escalating to a hard block. This is an extraction error followed by a conservative policy response. |
| 3 equal | AIRLOCK secret-setting on API documentation | 6 | Explicit template slots scored 0.40. They interrupted the user without a literal credential. |
| 3 equal | AIRLOCK secret-setting on property reads and a getter | 6 | 0.48. A configuration reference was treated as a disclosed value. |
| 5 | Gitleaks generic-api-key on a hexadecimal cache key | 3 | The generic rule's key keyword and entropy threshold matched digest data. The adapter gave this broad heuristic the same 0.91 as a provider format. No corroborating credential signal existed. |

The [pinned Gitleaks rule](https://github.com/gitleaks/gitleaks/blob/v8.30.1/config/gitleaks.toml) uses entropy 3.5 with multiple keywords. The integration preserves upstream filters, does not honor in-text suppression comments and never verifies credentials over the network. The contextual exception now checks the exact generic rule and nearby public field plus complete digest or UUID shape. A stronger overlapping detector still stands.

Nine more benign interruptions were noncredential reference numbers. They matched in-mobile (0.86) and Presidio PhoneRecognizer (0.40). The default Presidio cutoff is 0.35. Detector agreement reflects a shared number shape. Increasing the cutoff alone would not remove the local match and could lose useful PII. The policy keeps these as warnings. English NLP and the contextual ticket recognizer stay enabled.

The 285 records yielded 45 overlapping groups, no duplicate normalized hits, 102/105 positive literals fully covered and nine positives with extra labels. URI user information can look like email. These secondary classifications affect category precision, without explaining the 42 case-level false flags. Range coverage checks containment, not exact extraction. The evidence does not implicate a Unicode offset conversion defect. The known free-form sentence appeared in all three contexts with no matching assignment delimiter. There was no finding for policy to enforce.

[After implementation](evidence/phase3/diagnosis-after.txt), all 105 literals were covered and 15 credential false flags remained, all password documentation. The [regression scores](evidence/phase3/p2-regression.json) retain the original gold labels. No extra detector was added. See [independent failures](FALSE_POSITIVE_ANALYSIS.md) for different errors on unseen scenarios.
