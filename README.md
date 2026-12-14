# AIRLOCK

**0.7.0-dev · Windows x64 · Local data loss prevention**

AIRLOCK checks supported browser pastes and inspects files you choose. File X-Ray and PURIFY support local review and verified copies. GATEKEEPER adds protected selection from the browser extension. Detection runs locally with Gitleaks, Microsoft Presidio and AIRLOCK contextual rules.

**Development build.** Evaluate with synthetic data on a test account. A verified copy has passed checks for the selected changes only. Detection still misses sensitive values. Workers have network and filesystem access. Read the [security review](SECURITY.md) and [limitations](LIMITATIONS.md) before use.

![Actual PURIFY comparison of a synthetic image and the verified copy](evidence/phase6/purify.png)

## Install and launch

Use a standard Windows x64 account, PowerShell 7, 64-bit CPython 3.13+ with SQLite and Node 24 with npm. From the repository root, allow internet access and several GiB for setup. Setup downloads the pinned detector and document runtimes. Inspection runs locally.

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
| Unqualified | Authenticated editors, Gemini, Claude, Gmail and live submission interception |
| Planned | Real-site attachment adapters, stronger isolation and a [local composer](SECURE_COMPOSER_FEASIBILITY.md) |

Browser use is optional. Follow the [dedicated profile and native host instructions](MANUAL_VERIFICATION.md) and upgrade both components together. The default build targets ChatGPT. Website scripts and autosave can receive a typed draft before the [submission shield](PRE_SUBMISSION_SHIELD.md) acts.

Open **Protected file selection** from the AIRLOCK popup on the configured tab. The production workflow checks selected bytes locally and offers an explicit save for manual sharing. Direct site selection, drops and file pastes are outside that coverage. [GATEKEEPER guide](GATEKEEPER.md) · [Enforcement boundaries](UPLOAD_ENFORCEMENT_BOUNDARIES.md) · [254-file benchmark](UPLOAD_BENCHMARK_REPORT.md)

## Evidence and scope

* [Sanitization benchmark](SANITIZATION_BENCHMARK.md) · [Fidelity](FIDELITY_REPORT.md) · [Original integrity](ORIGINAL_INTEGRITY_REPORT.md) · [Performance](PERFORMANCE_REPORT.md)
* [Accuracy](ACCURACY_REPORT.md) · [Reproduction](TESTING.md) · [Browser matrix](INTEGRATION_MATRIX.md) · [File inspection benchmark](FILE_BENCHMARK_REPORT.md)
* [Design](SANITIZATION_ARCHITECTURE.md) · [Verification](VERIFICATION_ENGINE.md) · [Privacy](PRIVACY.md) · [Isolation](PARSER_ISOLATION.md) · [Licenses](THIRD_PARTY_LICENSES.md)
* [Changes](CHANGELOG.md) · [Phase 8](ROADMAP.md) · [Public checkpoint process](GITHUB_WORKFLOW.md)
