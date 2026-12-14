# AEGIS · 0.8.0-dev

**Incomplete experimental checkpoint. Use only generated data.** The strongest result is a measured reduction in worker access. The most important failure is that 68% of sensitive challenge cases were allowed. Keep the project in foundational testing.

## Processing path

1. The extension stops supported paste synchronously. A v2 Native Messaging operation carries bounded text and origin. The protected file picker uses a separate v3 port, exact batch identities, policy revision, tab and document binding.
2. The controller validates the operation. [Candidate extraction](engine/aegis.py) identifies local relationships in the original text alongside the retained format and contextual rules. [Isolated detectors](DETECTOR_ISOLATION.md) supply vendor findings and English PII evidence. Extraction and classification are separate for AEGIS. Existing detectors can still emit already classified hits.
3. [Correlation](engine/model.py) validates ranges, merges overlaps, retains source rules, ranks evidence and assigns policy actions. Input tags, destination, sensitivity, operation, engine health and classification have separate roles. [Rescan](engine/pipeline.py) tests proposed edits. A candidate can still leak an undetected value.
4. A committed decision precedes editing. Final field identity and content are checked. The file controller owns chosen snapshots and explicit plan approval. It validates transformed bytes separately and requires another user choice. No automatic real-site release is qualified.
5. Health reflects a real startup and probe, initialized detector versions, isolated-worker state, failure counts, model and policy availability, database state and last request outcomes. It provides no assurance about future input. Failure, busy and unsupported states remain visible. Results use synthetic fixtures only in the lab.

## Acceptance record

|Gate|Disposition|Basis|
|---|---|---|
|A · Architecture and regression|Pass in the controlled environment|[Review](ARCHITECTURE_REVIEW.md), [tests and versions](TESTING.md), [ablation](ABLATION_REPORT.md)|
|B · Detection quality|**Failed**|[Fresh results](ACCURACY_REPORT.md). Five mandatory thresholds missed|
|C · Windows isolation|**Incomplete**|[Seven access probes passed](WINDOWS_SECURITY_ARCHITECTURE.md). Shared mappings remain possible and exhaustion coverage is incomplete|
|D · Enforcement|Pass for the tested controls|[Browser](INTEGRATION_MATRIX.md), [sharing](UPLOAD_BENCHMARK_REPORT.md), [file verification](SANITIZATION_BENCHMARK.md). No claim for missed detections or untested paths|
|E · Publication|Requires separate post-push verification|[Audit](SECURITY_REVIEW.md) and [ref procedure](GITHUB_WORKFLOW.md). Compare actual branch, tag object and peeled commit after publication|

See [next work](ROADMAP.md). No expansion to additional sites, models or live transfers in this checkpoint.
