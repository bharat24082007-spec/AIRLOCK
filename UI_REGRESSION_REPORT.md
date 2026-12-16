# PRISM functional regression and release gates

The Phase 13 desktop baseline completed its Windows exercise with two inspected files, independent PURIFY and GATEKEEPER reopens, VAULT approval invalidation and handoffs, activity filtering, and controller recovery. The Phase 14 core runner also passed 65 unit checks, trusted clipboard protection, browser connection and VAULT, private desktop IPC, the native desktop workflows, the direct parser/verification/sharing checks, and the Windows X-RAY and PURIFY controls. The VAULT benchmark executed 224 synthetic scenarios. Seven bounded AppContainer access probes passed on the local workstation. A second compatible generation was staged, the preceding generation restored and tested, then the new generation reactivated and tested. Both audits checked the four worker inventories and both local status controls passed.

The Expo harness first stopped in a screenshot assertion after reaching a verified candidate. The next attempt completed the five engine workflows and exposed a keyboard-focus issue in the synthetic Escape test and window initialization. The corrected attempt passed all five steps, independent output reopens, disallowed alias and policy operations, declined confirmations, cancellation, reset, and Escape with focus restoration. Ordinary and temporary Expo ledgers remained independent.

The first generated file run passed all 211 X-RAY cases, all 258 PURIFY outcomes and 242 independent exported-copy checks. All 10 supported DOCX outputs were independently reopened. Case 188 exported a DOCX and receipt on this pass, and the independent corpus check reported no missing exports. The cause of the Phase 13 first-pass failure remains unproven. The original failure and retry stay in the Phase 13 evidence. [Historical evidence](evidence/phase13/README.md)

The first installed-channel receiver attempt overlapped the full file benchmark. Chrome refused an expected eligible approval after earlier controlled releases. Edge reported incomplete inspection for the opening mixed batch. The first attempt remains a failure. The cause of the ineligible approval was not isolated.

The separate serial retry passed in Chrome 158.0.8127.109 and Edge 159.0.4402.55. The controlled receiver verified 50 approved files from each browser, 100 total, across 254 inspections. Each browser recorded 18 protected requests with zero protected marker occurrences. These are loopback receiver results.

The deliberate desktop/Chromium clipboard overlap passed both suites, with zero blocked marker occurrences in 109 receiver posts and clean page-console and SQLite canary checks. The warmed P99 was 44 ms allow and 99 ms block during overlap. [Measurements](UI_PERFORMANCE_REPORT.md)

## Acceptance

| Gate | Recorded scope |
| --- | --- |
| A · Interface | Ten real routes, three themes, collapsed navigation, scalable text and command controls exercised. |
| B · Security | Existing verification, exact identity, stale approval, exclusive publication and cancellation checks exercised. Expo restricts requests to its synthetic session. |
| C · Desktop workflows | The core harness used the actual Windows widgets and controller for the essential local workflows. |
| D · Expo | Five real local demonstrations qualified in a synthetic session. No third-party receiver was used. |
| E · Accessibility | Partial. Toolkit focus return, physical-style Ctrl+K/Escape and contrast checks passed. UI Automation exposed generic panes. Human Narrator, native file-picker keyboard tasks and usability qualification remain pending. |
| F · Regression and performance | Passed within the controlled scopes for core, generated files, serial browser receiver and warmed clipboard overlap. The first receiver attempt remains a failure. |
| G · Visual review | Passed for the reviewed synthetic windows. All ten workspaces have dark and light captures, with a separate fullscreen capture for each Expo step. [Screenshots](SCREENSHOT_REVIEW.md) |
| H · Publication | The exact staged snapshot and reachable history were checked with Gitleaks. Verify the published development ref, annotated tag object and resolved commit independently against the local objects. [Workflow](GITHUB_WORKFLOW.md) |

## Publication audits

Gitleaks 8.30.1 scanned the staged diff, an exact archive of 800 staged paths, the generated extension and all 21 commits reachable from the implementation commit. The staged diff had zero findings. The exact tree and history retained six previously reviewed findings. They cover a synthetic encoder/benchmark value, measurements of synthetic values, test private-key markers and the public extension identity key. The generated extension had one finding for the same unchanged public identity key.

The exact-tree Semgrep run initially selected no targets from the extracted Git archive. The retry scanned 58 targets and reported the existing explicit-click VAULT clipboard call. Bandit reported 11 low-severity findings covering fixed-process spawning/imports, bounded pipe shutdown handling and existing Office XML entry points. The checks kept their rule sets. npm, both hash-locked Python dependency audits, the explicit-lockfile OSV retry and Go vulnerability checks reported zero issues. The first OSV invocation discovered no packages under the ignored audit folder and was retained separately.

Release remains blocked by the existing automatic-detection, independent human accessibility and evaluation, shared-memory and package-state containment, and signing gates. [Qualification matrix](PRODUCT_QUALIFICATION_MATRIX.md)
