# Local detection engine

## Phase 8

[AEGIS](AEGIS.md) introduces [candidate extraction](engine/aegis.py) ahead of classification, retaining contextual rules and the Phase 0 benchmark. The synchronous pipeline starts the isolated Gitleaks and English Presidio workers in parallel with trusted local analysis. It checks health for every required part, then interprets evidence, correlates source intervals and applies policy. A failed launch, malformed result, busy service or failed verification cannot authorize insertion. Diagnostic CLI runs in a separate profile on demand. See [worker boundaries](DETECTOR_ISOLATION.md), [measurement](ABLATION_REPORT.md) and [failures](ACCURACY_REPORT.md).

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Local detection engine · 0.4.0-dev

The [submission shield](PRE_SUBMISSION_SHIELD.md) supplies the current supported draft to this same pipeline with action `submit`. The steps below describe paste.

[Contextual interpretation](CONTEXTUAL_INTELLIGENCE.md) applies to each scan, including the verification pass. The [confidence model](CONFIDENCE_MODEL.md) explains overlapping evidence. [Destination policy](POLICY_ENGINE.md) can make an exact origin stricter. An incomplete mandatory scan always prevents an edit.

## Decision path

1. A trusted, authorized paste is stopped before waiting. The extension sends a UUID, normalized text and operation to the worker. The worker supplies the pinned origin. Input is capped at 16,384 UTF-16 units in the browser and 16,384 UTF-8 bytes in Python. A separate `inspect` action is available from local stdin.
2. [The pipeline](engine/pipeline.py) runs the [custom recognizers](engine/rules.py) while two local workers analyze the **same** text concurrently. One embeds Gitleaks, the other runs Presidio Analyzer with a local spaCy model. All three engines are required. The pipeline does not skip external recognizers for apparently harmless text.
3. [Correlation](engine/model.py) validates and sorts hits, removes exact duplicates, merges intersecting half-open ranges transitively and preserves adjacent ranges. Severity represents impact. Confidence is a detector heuristic, never a probability of validity. A credential source wins over a non-credential label. Within each group, the highest confidence, then severity and stable labels break ties. The group uses the winning confidence and maximum configured severity. Every original classification remains in provenance.
4. Policy considers the authorized origin, supported action, health, confidence, severity and approved warning rules. A decision cannot allow unverified content. Only a completed WARN permits explicit Allow once after masked review.
5. For a stopped match, construct a replacement, check literal survival and rerun all three engines. A rejected or incomplete candidate never reaches an insertion button. A successful verification only establishes that the selected checks passed.
6. The host commits minimal metadata before replying. The browser revalidates the original target, operation generation and selection. It sends a separate outcome. A successful rescan and a successful DOM insertion are distinct events in the lifecycle of the same UUID.

## Finding contract

`Finding.export()` emits a random finding ID, category, detector and version, rule ID, confidence from zero to one, severity, evidence type, context class, recommended action, completeness, constant masked preview and source offsets. Each entry in `provenance` includes its own detector, label, offsets, evidence and score. Individual finding IDs are ephemeral. The stored operation UUID identifies the entire paste.

Offsets are Unicode code points, start inclusive and end exclusive, on the normalized input. Python slicing, Go rune counts and Presidio spans use the same convention. They are neither UTF-8 byte indices nor browser UTF-16 cursor positions. Edits are built in Python. The browser inserts the resulting plain text into its separately saved selection. No normalization to NFC or grapheme segmentation is assumed.

## Policy behavior

| Decision | Conditions and enforcement |
| --- | --- |
| ALLOW | Complete scan with no hits. Insert only after a committed allow and a fresh target check. |
| WARN | All hits in the relevant groups qualify for warning due to confidence, impact or named approval. Hold the original, show a review prompt and offer verified redaction, cancellation or a deliberate one-time override. |
| BLOCK | A strong credential, high-confidence sensitive group, or unsuccessful candidate rescan. Original never inserted. |
| SANITIZE | An explicitly configured destination requires replacement for personal information. User confirmation remains necessary. A credential block takes precedence. |
| UNABLE_TO_VERIFY | Unsupported scope, failed or unavailable detector, timeout, busy pipeline or incomplete verification. Do not insert. Transport and input errors also stop the operation. |

Thresholds affect non-credentials and narrowly identified ambiguous assignments. The [context rules](FALSE_POSITIVE_ANALYSIS.md) require all overlapping hits to qualify before reducing a decision to WARN. `presidio_min_score` is an actual Presidio detection cutoff. Raising it can hide matches. `approved_warnings` contains exact rule names and cannot exempt credentials. An authorized-origin match is mandatory, even when an origin is listed under `sanitize_origins`. No configuration here grants browser permissions.

## Sanitization

The default replaces the union of each group with `[REDACTED]`. The `mask` map supports `full`, `placeholder`, `partial` and `remove` per winning category. A placeholder uses the uppercased category in brackets. Partial mode retains only two trailing characters on eligible numeric identifiers of at least eight characters with a single category. All other partial requests use full redaction. A complete standalone unquoted password or secret assignment can be removed as a unit. Unterminated PEM material is treated conservatively through the end of input.

An independent literal check rejects a candidate containing any full matched value. Empty and oversize candidates are rejected. All detectors then inspect the candidate, catching new matches formed by joining adjacent text. No candidate is stored. `checks.verification` records the result and `events.enforcement` records what actually happened. For malformed inputs and unreachable transport there may be no verification row.

## Operational limits

The worker holds eight pending calls at most. The host works serially. Browser replies are correlated by a separate per-message UUID. The browser drops stale responses after another paste, cancellation or navigation. The UI displays a cancellable progress notice after 300 ms. Cancellation invalidates the future edit. An already running scan can drain to its own deadline. There is no persistent source or decision cache. See [tool integration](TOOL_INTEGRATION.md) and [known limitations](LIMITATIONS.md).
