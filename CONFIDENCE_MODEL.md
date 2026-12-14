# Interpreting evidence

## Phase 8

Candidate origin records the relationship and source interval. Value classification distinguishes literal, ambiguous, example, placeholder, reference, discussion, public, technical, empty and incomplete evidence. Several classes collapse into one warning basis in the output. A literal score of 0.95 and ambiguous score of 0.4 are rule weights. They have no calibrated probability interpretation. Preserve each detector and rule in the union. Credential evidence takes priority over unrelated overlapping PII, with deterministic confidence and severity ordering. No vote multiplication or independence assumption. Sensitivity, destination profile, engine completeness, candidate verification and policy outcome remain separate. A complete engine response gives no recall guarantee.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### How to interpret confidence

No score here is a probability of validity or a reason to try a credential. [Hit and finding definitions](engine/model.py) retain the source, rule, code-point range, evidence class and heuristic score. Exported basis is structural, contextual or ambiguous. Sensitivity is severity, destination handling is a separate policy input and completeness is a mandatory gate.

| Evidence | Interpretation |
| --- | --- |
| Provider format or checksum | Strong shape evidence. Gitleaks vendor rules normally use 0.91. Verhoeff-valid Aadhaar uses 0.98. Neither proves ownership or validity. |
| Literal assignment or disclosure | A literal password assignment normally uses 0.97, a configuration assignment 0.93, direct wording and selected literal arguments 0.92. The surrounding syntax supports exposure. |
| Generic key keyword and entropy | The adapter's generic Gitleaks signal is reduced to 0.78 after the digest/reference test. A local entropy rule uses 0.81 with a context requirement. Remaining credential signals can still block. |
| Ambiguity | Selected unquoted placeholders use 0.40 and ambiguous expressions 0.48. Reference-shaped phone numbers can warn despite high shape confidence. A literal weak password may therefore require user judgment. |
| Contradictory syntax | Strong reference or slot syntax can remove just the corresponding assignment or generic hit. The raw vendor detector still runs. Other credential evidence survives. |
| Presidio | Scores are recognizer-specific, including context enhancement. The English model supplies linguistic context. The current selection includes payment, phone, regional identifiers, offline email and support-ticket recognition. See [registry](DETECTOR_REGISTRY.md). |

Overlap is a transitive union of half-open ranges. Exact duplicate hits are deduplicated. The highest-priority credential, then confidence, impact and stable labels decide the representative hit. All contributing labels are retained. Scores are never summed or multiplied. Competing strong hits defeat a weak explanation. The group uses the maximum configured severity, while policy chooses the strongest applicable action across groups. Rescan failure can withhold the candidate even when initial confidence was low.

The values are engineering thresholds informed by the [diagnosis](DETECTION_FAILURE_ANALYSIS.md), without statistical calibration. The latest evaluation exposed two misses and a bearer discussion false block. Repeating similar examples does not provide independent confidence. Evaluate future scoring changes on fresh labels.
