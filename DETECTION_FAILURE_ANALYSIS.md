# Root causes of the Phase 2 errors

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
