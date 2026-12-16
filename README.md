# AIRLOCK

**0.12.0-dev · FORTRESS · Experimental Windows x64 development build**

AIRLOCK brings local file inspection, selected-removal verification, Secure Composer, protected file preparation, activity and runtime diagnostics into one Windows application. Browser protection remains available through the extension. Detection runs locally with Gitleaks, Microsoft Presidio and AIRLOCK contextual rules.

**Use synthetic inputs only. Production deployment remains blocked.** Secure Composer supports a local draft, required confidential values, manual range selection, review of exact masked edits and explicit copy or save. Verified selected removals are scoped to the values and ranges you chose. The automatic detector remains best effort. [Phase 10 capability matrix](VAULT.md)

[AppContainer probes](WINDOWS_SECURITY_ARCHITECTURE.md) denied the tested unauthorized access in seven roles. Shared memory and other isolation gaps remain. Verified copies cover only the selected checks. Read the [security review](SECURITY_REVIEW.md) and [limitations](LIMITATIONS.md).

![Actual PURIFY comparison of a synthetic image and the verified copy](evidence/phase6/purify.png)

## Install and launch

Use a standard Windows x64 account, PowerShell 7, 64-bit CPython 3.13+ with SQLite and Node 24 with npm. From the repository root, allow internet access and several GiB for setup. Inspection runs locally. Close the desktop and AIRLOCK browser test sessions before setup or updates. The first setup script prepares dependencies. The second stages and activates the complete compatible worker generation. [Updates and rollback](ATOMIC_RUNTIME_UPDATES.md)

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
.\scripts\setup-xray.ps1
& "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\xray\Scripts\python.exe" -I -B scripts/stage.py --audit
python -I -B scripts/airlock.py status
.\scripts\control.ps1
```

On upgrade, run both setup commands, rebuild and reload the extension, and reinstall the native registrations. Phase 12 requires a compatible active worker generation. Check every setup and audit result. Open the extension popup and the desktop LIVE page to check the observed clipboard port. [Connection protocol](BROWSER_CONNECTION_PROTOCOL.md)

Choose or drop files in [File X-Ray](FILE_XRAY.md). Select a completed report and choose **PURIFY selected**. Review the changes, approve verification, compare both sides and export to an unused filename. [PURIFY guide](PURIFY.md) covers limits, approvals, OCR suggestions and receipts.

| Status | Capability |
| --- | --- |
| Implemented | Local inspection, masked findings, activity history and original SHA-256 checks |
| Implemented for limited formats | [Image cleaning and pixel removal](IMAGE_SANITIZATION.md), [image-only PDF export](PDF_REDACTION.md), selected text replacements, [Office properties](OFFICE_SANITIZATION.md) and [ZIP rebuilding](ARCHIVE_SANITIZATION.md) |
| Controlled browser tests | Plain-text paste, experimental pre-submission checks and GATEKEEPER attachment release with an independent receiver |
| Earlier live evidence | [Guest ChatGPT paste in Chrome](LIVE_QUALIFICATION.md) on a Phase 4 textarea. No live Send action |
| Unqualified | ChatGPT file upload, authenticated editors, Gemini, Claude, Gmail and live submission interception |
| Implemented | [Local Secure Composer](SECURE_COMPOSER.md) in desktop and extension |
| Controlled browser observation | Version-compatible clipboard port in a disposable Chromium profile |
| Pending | Full worker containment, independent human review, signing and further branded browser connection qualification |

Open **VAULT** in the desktop or **Secure Composer** from the AIRLOCK popup. The desktop also opens X-RAY, PURIFY and GATEKEEPER without browser registration. [Desktop launch and workflows](DESKTOP.md) · [Desktop test results](DESKTOP_TEST_REPORT.md)

Browser use is optional. Follow the [dedicated profile and native host instructions](MANUAL_VERIFICATION.md) and upgrade both components together. The default build targets ChatGPT. Website scripts and autosave can receive a typed draft before the [submission shield](PRE_SUBMISSION_SHIELD.md) acts.

Open **Protected file selection** from the AIRLOCK popup on the configured tab. The experimental workflow checks selected bytes locally and offers an explicit save for manual sharing. Direct site selection, drops and file pastes are outside that coverage. [GATEKEEPER guide](GATEKEEPER.md) · [Enforcement boundaries](UPLOAD_ENFORCEMENT_BOUNDARIES.md) · [254-file benchmark](UPLOAD_BENCHMARK_REPORT.md)

## Evidence and scope

* [FORTRESS gates](FORTRESS.md) · [Security findings](SECURITY_FINDINGS.md) · [Runtime and dependency integrity](RUNTIME_INTEGRITY.md)

* [Sanitization benchmark](SANITIZATION_BENCHMARK.md) · [Fidelity](FIDELITY_REPORT.md) · [Original integrity](ORIGINAL_INTEGRITY_REPORT.md) · [Performance](PERFORMANCE_REPORT.md)
* [Accuracy](ACCURACY_REPORT.md) · [Reproduction](TESTING.md) · [Browser matrix](INTEGRATION_MATRIX.md) · [File inspection benchmark](FILE_BENCHMARK_REPORT.md)
* [Design](SANITIZATION_ARCHITECTURE.md) · [Verification](VERIFICATION_ENGINE.md) · [Privacy](PRIVACY.md) · [Isolation](PARSER_ISOLATION.md) · [Licenses](THIRD_PARTY_LICENSES.md)
* [Changes](CHANGELOG.md) · [Next phase](ROADMAP.md) · [Public checkpoint process](GITHUB_WORKFLOW.md)
