# AIRLOCK

**0.4.0-dev · Windows x64 · Phase 4 · 14 December 2026**

AIRLOCK checks supported plain-text pastes locally using Gitleaks, Microsoft Presidio and AIRLOCK's contextual rules. A new [submission shield](PRE_SUBMISSION_SHIELD.md) checks the current draft on selected Send gestures. It requires a second deliberate action after approval. Website scripts and autosave may already have read the draft.

**Development only.** [Controlled tests passed](COMPATIBILITY_REPORT.md). [Live ChatGPT guest paste](LIVE_QUALIFICATION.md) passed in Chrome for the tested textarea. No live Send gesture was attempted. Authenticated, rich and other real editors are pending. The fresh evaluation missed four of 42 credential-bearing drafts. [Detection quality blocks release](ACCURACY_REPORT.md).

Use a dedicated browser profile and harmless samples. Check [coverage](PROTECTION_COVERAGE.md) first. Open **Activity & settings → Qualification assistant** to test the linked editor and export a content-free record. The [application matrix](INTEGRATION_MATRIX.md) lists supported, experimental and unsupported operations.

![Controlled paste intervention](evidence/phase4/disclosure.png)

## Try it locally

Use PowerShell 7, 64-bit Python 3.13+ with SQLite and Node 24. First setup downloads pinned tools and models into a dedicated directory and build caches. Allow several GiB. A local browser test requires no production registration. It writes synthetic text to the system clipboard, so finish any copy/paste work first.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
python -I -B scripts/airlock.py status
.\node_modules\.bin\playwright.cmd install chromium --no-shell
npm.cmd test
npm.cmd run test:browser
```

For manual use, follow the [Chrome and Edge installation, site selection and removal guide](MANUAL_VERIFICATION.md). The default build targets ChatGPT. The installer preserves prior policy and history. Upgrade the extension and host together. A fresh store has zero pastes, including after diagnostics. Leave the extension out of your everyday profile.

## Evidence and boundaries

* [Reliability and failures](RELIABILITY_REPORT.md) · [Supported fields](BROWSER_PROTECTION.md) · [Activity and race handling](EVENT_LIFECYCLE.md) · [Browser compatibility](INTEGRATION_MATRIX.md)
* [Detection policy](DETECTION_ENGINE.md) · [Independent accuracy comparison](FALSE_POSITIVE_ANALYSIS.md) · [All accuracy results](ACCURACY_REPORT.md) · [Reproduction](BENCHMARK_METHODOLOGY.md) · [Latency and resources](PERFORMANCE_REPORT.md)
* [Architecture](ARCHITECTURE.md) · [Native protocol](NATIVE_PROTOCOL.md) · [Detector registry](DETECTOR_REGISTRY.md) · [Tool integration](TOOL_INTEGRATION.md) · [Research](RESEARCH.md)
* [Security audit](SECURITY.md) · [Privacy](PRIVACY.md) · [Threats](THREAT_MODEL.md) · [Limitations](LIMITATIONS.md) · [Tests](TESTING.md) · [Phase 5](ROADMAP.md) · [Changes](CHANGELOG.md) · [Licenses](THIRD_PARTY_LICENSES.md)

![Activity monitor populated by a disposable test host](evidence/phase4/activity.png)
