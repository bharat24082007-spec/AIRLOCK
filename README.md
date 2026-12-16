# AIRLOCK

**0.16.0-dev · APEX · Experimental Windows x64 checkpoint**

APEX audits the existing workflows and qualifies the per-user Windows prototype for controlled synthetic demonstrations. The local package includes the private runtime and Expo. Public binary distribution and production deployment are blocked. [Installation guide](INSTALLATION_GUIDE.md) · [APEX qualification](APEX.md) · [College project report](PROJECT_REPORT.md)

AIRLOCK is an experimental local-first privacy inspection, targeted sanitization and controlled-sharing toolkit with best-effort automatic DLP detection. The desktop provides file workflows, Secure Composer, activity and runtime diagnostics. Browser protection uses the separate extension. Detection runs locally with Gitleaks, Microsoft Presidio and AIRLOCK contextual rules.

**Use synthetic inputs only. Production deployment remains blocked.** Secure Composer supports a local draft, required confidential values, manual range selection, review of exact masked edits and explicit copy or save. Verified selected removals are scoped to the values and ranges you chose. The automatic detector remains best effort. [Phase 10 capability matrix](VAULT.md)

[AppContainer probes](WINDOWS_SECURITY_ARCHITECTURE.md) denied the tested unauthorized access in seven roles. Shared memory and other isolation gaps remain. Verified copies cover only the selected checks. Read the [security review](SECURITY_REVIEW.md) and [limitations](LIMITATIONS.md).

![APEX Overview with the installed runtime and an empty synthetic activity ledger](evidence/phase16/overview.png)

![APEX Expo PURIFY with the fictional original and the independently verified candidate](evidence/phase16/expo-purify.png)

Open **Expo** from the desktop toolbar for five guided demonstrations using AIRLOCK's real engines and a dedicated synthetic session. Press **Ctrl+K** for workspace commands. [PRISM](PRISM.md) · [Expo Mode](EXPO_MODE.md) · [Dark, light and high-contrast screenshots](SCREENSHOT_REVIEW.md)

## Install and launch

Use the [local package instructions](INSTALLATION_GUIDE.md) for the controlled Windows demonstration. The development setup below builds the source checkout.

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

On upgrade, run both setup commands, rebuild and reload the extension, and reinstall the native registrations. The desktop, native host and active worker generation must match this checkout's version. Check every setup and audit result. Open the extension popup and the desktop LIVE page to check the observed clipboard port. Use LAB for research results and CONTROL for current runtime health. [Connection protocol](BROWSER_CONNECTION_PROTOCOL.md)

Choose or drop files in [File X-Ray](FILE_XRAY.md). Select a completed report and choose **PURIFY selected**. Review the changes, approve verification, compare both sides and export to an unused filename. [PURIFY guide](PURIFY.md) covers limits, approvals, OCR suggestions and receipts.

See the [product qualification matrix](PRODUCT_QUALIFICATION_MATRIX.md) for controlled coverage, unsupported workflows and release blockers.

Open **VAULT** in the desktop or **Secure Composer** from the AIRLOCK popup. The desktop also opens X-RAY, PURIFY and GATEKEEPER without browser registration. [Desktop launch and workflows](DESKTOP.md) · [Desktop test results](DESKTOP_TEST_REPORT.md)

Browser use is optional. Follow the [dedicated profile and native host instructions](MANUAL_VERIFICATION.md) and upgrade both components together. The default build targets ChatGPT. Website scripts and autosave can receive a typed draft before the [submission shield](PRE_SUBMISSION_SHIELD.md) acts.

Open **Protected file selection** from the AIRLOCK popup on the configured tab. The experimental workflow checks selected bytes locally and offers an explicit save for manual sharing. Direct site selection, drops and file pastes are outside that coverage. [GATEKEEPER guide](GATEKEEPER.md) · [Enforcement boundaries](UPLOAD_ENFORCEMENT_BOUNDARIES.md) · [254-file benchmark](UPLOAD_BENCHMARK_REPORT.md)

## Evidence and scope

* [PRISM gates](UI_REGRESSION_REPORT.md) · [PROVING GROUND historical gates](PROVING_GROUND.md) · [Benchmark inventory](BENCHMARK_INVENTORY.md) · [Reproduction](REPRODUCIBILITY_GUIDE.md)
* [FORTRESS historical gates](FORTRESS.md) · [Security findings](SECURITY_FINDINGS.md) · [Runtime and dependency integrity](RUNTIME_INTEGRITY.md)

* [Sanitization benchmark](SANITIZATION_BENCHMARK.md) · [Fidelity](FIDELITY_REPORT.md) · [Original integrity](ORIGINAL_INTEGRITY_REPORT.md) · [Performance](PERFORMANCE_REPORT.md)
* [Accuracy](ACCURACY_REPORT.md) · [Reproduction](TESTING.md) · [Browser matrix](INTEGRATION_MATRIX.md) · [File inspection benchmark](FILE_BENCHMARK_REPORT.md)
* [Design](SANITIZATION_ARCHITECTURE.md) · [Verification](VERIFICATION_ENGINE.md) · [Privacy](PRIVACY.md) · [Isolation](PARSER_ISOLATION.md) · [Licenses](THIRD_PARTY_LICENSES.md)
* [Changes](CHANGELOG.md) · [Next phase](ROADMAP.md) · [Public checkpoint process](GITHUB_WORKFLOW.md)
