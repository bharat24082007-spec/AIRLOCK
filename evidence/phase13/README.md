# PROVING GROUND published evidence

Evaluation date 2026-12-16. Phase 12 baseline source `fe4bbf47faf74d7b0bc3a09725ed2781b1394768`. Phase 13 frozen source `50307972d59efad65254d313c9011ddff44b163f`. The [reproduction guide](../../REPRODUCIBILITY_GUIDE.md) identifies environment and commands. Every aggregate describes a test process, with separate scope for runtime health and production acceptance.

* [Detection](detection.json) contains pre-evaluation source and fixture digests, counts, measures and family-aware descriptive intervals.
* [Core run](core-first.json), [X-Ray replay](xray-first.json), [VAULT replay](vault.json) and [access probes](access-first.txt) are first-attempt results.
* [PURIFY first pass](purify-first.json) and [first independent reopen](reopen-first.json) retain the unsuccessful export at case 188.
* [Exact case retry](purify-retry-188.json), [retained evidence-collector error](reopen-collector-error.json) and [final combined independent reopen](reopen-joined.json) preserve the later outcomes separately.
* [Chrome](receiver-chrome-first.json) and [Edge](receiver-edge-first.json) retain separate first-pass controlled receiver counts and timing distributions.
* [Fresh cross-format first pass](fresh-files-first.json) retains the unanticipated DOCX partial status. [Follow-up](fresh-files-followup.json) includes the thumbnail-free comparison.
* [Qualified Chromium](browser-qualified.json) records clipboard latency, endurance and separate controlled Shield results.
* [Bounded overlap](overlap.json) reports controlled clipboard/desktop and file-receiver/desktop schedules. [Runtime](runtime.json) records actual compatible-generation rollback and reactivation health.
* [Admission](admission.json) records actual Windows file-handle reservation limits in a synthetic scratch directory.
* [X-Ray image](xray.png), [PURIFY preview](purify.png) and [VAULT review](vault.png) are real Tk harness captures containing only synthetic material. The PNGs contain no ancillary image metadata.
* [Desktop qualification text](QUALIFICATION.txt) is the summary shown in LAB and CONTROL. Historic results stay independent of live status.

Raw profiles, opaque IDs, scratch paths, consent and review exports, receipts and database files stay in private attempt folders.

Label-sidecar digests for the legacy regression replays were `6A8BEECAB32EF102F4765DB050BC5AE5CB8B50251838899813ACF5E588A874EB` for X-Ray `cases.json` and `8019AA6DDD26F44D7DECBA07056FCE901137391C3AE1A9492D7BE8C9863D8883` for PURIFY `purify.json`. These hashes refer to generated fixture descriptions, separate from file-byte hashes that may vary across fixture generation.
