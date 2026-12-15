# VAULT · AIRLOCK 0.10.0-dev

**Experimental Windows checkpoint for synthetic data.** Secure Composer lets you review and remove values you choose before copying or saving text. The full automatic detection and Windows resource isolation gates still block production deployment.

|Capability|Status and scope|
|---|---|
|Automatic best-effort detection|Existing local AIRLOCK rules, Gitleaks and Presidio. Misses and false interruptions remain.|
|User-designated matching|Exact case-sensitive code-point matches, including repeats and reported overlaps.|
|User-selected redaction|Full masks at explicitly selected ranges. Exact preview and comparison.|
|Verified selected removals|Independent replay and literal or NFC-equivalent absence for selected values, with a complete detector rescan.|
|Local file inspection|X-Ray for supported files.|
|Verified file transformations|PURIFY for supported plans. Output and original verification retain their separate contracts.|
|Local preparation and manual sharing|One approved copy, save request or private receipt per review.|
|Controlled browser enforcement|Qualified clipboard and loopback GATEKEEPER scenarios. Earlier guest evidence remains bounded.|
|Unsupported or experimental|Authenticated upload, website draft isolation while typing in page editors, arbitrary encodings, universal credential detection and full Windows resource containment.|

Open **Secure Composer** from the AIRLOCK popup. Use **Protected file selection** separately for GATEKEEPER or launch File X-Ray for file inspection and PURIFY. [Composer guide](SECURE_COMPOSER.md) · [Privacy](LOCAL_DRAFT_PRIVACY.md) · [Boundaries](COMPOSER_ENFORCEMENT_BOUNDARIES.md) · [Benchmarks](COMPOSER_BENCHMARK_REPORT.md)

## Acceptance

|Gate|Result|
|---|---|
|A · Functional composer|Passed in the controlled Chromium suite.|
|B · Designated values|Passed for the declared exact matching and selected-edit scope.|
|C · Local boundary|Passed for the loopback receiver and exact reopened export.|
|D · Verification utility|Passed for supported selected edits. All 11 historical failures are still refused.|
|E · Existing regression|Passed in controlled runs and documented retries.|
|F · Automatic detection|Failed. Phase 9 results remain the full-scope evidence.|
|F · Windows resource security|Incomplete. Access probes passed and resource/state gaps persist.|
|G · Publication|The closing commit and tag are verified independently after push.|

See the [run record](evidence/phase10/README.md), [audit](evidence/phase10/audit.txt) and [publication procedure](GITHUB_WORKFLOW.md).

## Phase 11 priorities

Confirm independent human exact-span annotations and run a frozen evaluation with paired counterfactuals. Study how people handle remaining findings, overlap refusals, output expiry and pre-share decisions. Measure selected-edit utility separately from automatic detection. Test aggregate resources and state lifecycle in a disposable Windows environment with restricted networking. Extend browser enforcement only after dedicated application qualification.
