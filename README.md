# AIRLOCK

**0.8.0-dev · AEGIS · Incomplete experimental checkpoint for Windows x64**

AIRLOCK checks supported browser pastes and inspects files you choose. File X-Ray and PURIFY support local review and verified copies. GATEKEEPER adds protected selection from the browser extension. Detection runs locally with Gitleaks, Microsoft Presidio and AIRLOCK contextual rules.

**Synthetic testing only. Do not use with real secrets.** On 1,000 fresh synthetic cases AIRLOCK allowed 340 of 500 sensitive inputs. Eleven of 136 proposed sensitive edits left a complete labelled value behind. [Accuracy and residuals](ACCURACY_REPORT.md) · [Acceptance gates](AEGIS.md)

[AppContainer probes](WINDOWS_SECURITY_ARCHITECTURE.md) denied the tested unauthorized access in seven roles. Shared memory and other isolation gaps remain. Verified copies cover only the selected checks. Read the [security review](SECURITY_REVIEW.md) and [limitations](LIMITATIONS.md).

![Actual PURIFY comparison of a synthetic image and the verified copy](evidence/phase6/purify.png)

## Install and launch

Use a standard Windows x64 account, PowerShell 7, 64-bit CPython 3.13+ with SQLite and Node 24 with npm. From the repository root, allow internet access and several GiB for setup. Setup downloads the pinned detector and document runtimes. Inspection runs locally. Stop all AIRLOCK workers before setup or updates. Both setup scripts must complete. They create per-role AppContainer profiles and versioned dependency images. Review [removal and update limits](WINDOWS_SECURITY_ARCHITECTURE.md#lifecycle).

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
.\scripts\setup-xray.ps1
python -I -B scripts/airlock.py status
.\scripts\xray.ps1
```

Choose or drop files in [File X-Ray](FILE_XRAY.md). Select a completed report and choose **PURIFY selected**. Review the changes, approve verification, compare both sides and export to an unused filename. [PURIFY guide](PURIFY.md) covers limits, approvals, OCR suggestions and receipts.

| Status | Capability |
| --- | --- |
| Implemented | Local inspection, masked findings, activity history and original SHA-256 checks |
| Implemented for limited formats | [Image cleaning and pixel removal](IMAGE_SANITIZATION.md), [image-only PDF export](PDF_REDACTION.md), selected text replacements, [Office properties](OFFICE_SANITIZATION.md) and [ZIP rebuilding](ARCHIVE_SANITIZATION.md) |
| Controlled browser tests | Plain-text paste, experimental pre-submission checks and GATEKEEPER attachment release with an independent receiver |
| Earlier live evidence | [Guest ChatGPT paste in Chrome](LIVE_QUALIFICATION.md) on a Phase 4 textarea. No live Send action |
| Unqualified | ChatGPT file upload, authenticated editors, Gemini, Claude, Gmail and live submission interception |
| Planned | Further isolation work and a [local composer](SECURE_COMPOSER_FEASIBILITY.md) |

Browser use is optional. Follow the [dedicated profile and native host instructions](MANUAL_VERIFICATION.md) and upgrade both components together. The default build targets ChatGPT. Website scripts and autosave can receive a typed draft before the [submission shield](PRE_SUBMISSION_SHIELD.md) acts.

Open **Protected file selection** from the AIRLOCK popup on the configured tab. The production workflow checks selected bytes locally and offers an explicit save for manual sharing. Direct site selection, drops and file pastes are outside that coverage. [GATEKEEPER guide](GATEKEEPER.md) · [Enforcement boundaries](UPLOAD_ENFORCEMENT_BOUNDARIES.md) · [254-file benchmark](UPLOAD_BENCHMARK_REPORT.md)

## Evidence and scope

* [Sanitization benchmark](SANITIZATION_BENCHMARK.md) · [Fidelity](FIDELITY_REPORT.md) · [Original integrity](ORIGINAL_INTEGRITY_REPORT.md) · [Performance](PERFORMANCE_REPORT.md)
* [Accuracy](ACCURACY_REPORT.md) · [Reproduction](TESTING.md) · [Browser matrix](INTEGRATION_MATRIX.md) · [File inspection benchmark](FILE_BENCHMARK_REPORT.md)
* [Design](SANITIZATION_ARCHITECTURE.md) · [Verification](VERIFICATION_ENGINE.md) · [Privacy](PRIVACY.md) · [Isolation](PARSER_ISOLATION.md) · [Licenses](THIRD_PARTY_LICENSES.md)
* [Changes](CHANGELOG.md) · [Next phase](ROADMAP.md) · [Public checkpoint process](GITHUB_WORKFLOW.md)
