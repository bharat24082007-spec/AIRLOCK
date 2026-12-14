# AIRLOCK

**0.3.0-dev · Windows x64 · Phase 3 · 14 December 2026**

AIRLOCK holds a supported plain-text paste while three local detectors inspect it. The extension can insert a clean result, stop a sensitive paste or offer a verified redaction. Warnings permit an explicit one-time override after review. The popup checks the current listener and scanner. **Activity & settings** shows real local decisions and receipts.

**Release blocked on detection quality and live application verification.** On the independent test, 53/55 credential-bearing pastes were detected. Two natural-language disclosures passed. [See measured errors](ACCURACY_REPORT.md) before trying the build. The [context engine](CONTEXTUAL_INTELLIGENCE.md), [confidence model](CONFIDENCE_MODEL.md), [destination policy](POLICY_ENGINE.md) and [native review](NATIVE_SECURITY.md) explain the decisions. See [reproduced baseline](BASELINE_REPORT.md) and [protocol evidence](PROTOCOL_TEST_REPORT.md).

**Development build.** The [controlled browser tests](RELIABILITY_REPORT.md) include Chrome for Testing and narrower installed Chrome and Edge checks. [Live application verification](INTEGRATION_MATRIX.md) is outstanding for all four candidates. Direct typing, file uploads, rich formatting and sending are outside coverage. Use synthetic data in a separate profile. Do not rely on AIRLOCK to prevent disclosure.

![Warning during a controlled browser paste](evidence/phase3/disclosure.png)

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
* [Security audit](SECURITY.md) · [Privacy](PRIVACY.md) · [Threats](THREAT_MODEL.md) · [Limitations](LIMITATIONS.md) · [Tests](TESTING.md) · [Phase 4](ROADMAP.md) · [Changes](CHANGELOG.md) · [Licenses](THIRD_PARTY_LICENSES.md)

![Activity monitor populated by a disposable test host](evidence/phase3/activity.png)
