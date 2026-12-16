# FORTRESS · AIRLOCK 0.12.0-dev

This development branch starts from the published Phase 11 development revision `a90fa17df42f16f15d7acfb313ffa383e733d9c6`. Git and GitHub CLI confirmed that `main` and the peeled Phase 10 tag both pointed to `46c4dfe9896ae12213b5da28edeebc02901b2894`. The Phase 11 tag was absent. Edge first-pass failures and several Phase 11 qualification gaps remain open. Preserve the Phase 11 branch and historical reports.

FORTRESS adds a version-bound clipboard port observation, bounded worker-launch admission, whole-generation worker activation, fuller image inventory checks, and handle-bound file snapshots. Production deployment remains blocked. See the [reliability evidence](RELIABILITY_REPORT.md), [security findings](SECURITY_FINDINGS.md), [threat model](THREAT_MODEL.md) and [reproduction commands](TESTING.md).

| Gate | Disposition |
| --- | --- |
| A · Phase 11 | Development branch verified. Completion checkpoint pending. |
| B · Architecture | Trust boundaries and findings reviewed in a separate model session. |
| C · Containment | Seven access probes and the admission regression passed. Shared sections, persistent state and VM qualification remain open. |
| D · Runtime | Managed activation, rollback, reactivation, local audit and detector controls passed. Publisher authentication, pristine host installation and power-loss recovery remain open. |
| E · Reliability | Controlled branded and Chromium receiver tests, desktop IPC, runtime recovery and volatile connection checks completed. Earlier intermittent failures and further concurrency scope remain in the reliability report. |
| F · Privacy and authorization | Synthetic checks have bounded coverage. See the privacy report and residual races. |
| G · Regression | VAULT, X-Ray, PURIFY and the core receiver regressions passed within the recorded scope. Branded outcomes are recorded per attempt. |
| H · Detection and external validation | Automatic detection failed its release gate. Independent human review and validated Phase 13 annotations are pending. |
| I · Publication | FORTRESS is an experimental development branch. Follow the verified development-branch workflow. The Phase 11 and Phase 12 completion checkpoints remain pending. |
