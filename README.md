# AIRLOCK

**0.1.0-dev · Windows x64 · Phase 1**

AIRLOCK stops a supported plain-text paste while a local Python process checks it. When any detector reports a match, the original stays out of the field. The user can cancel or insert a rescanned replacement. A per-user SQLite database records the decision and outcome without the pasted text.

**Local workflow verified on 14 December 2026. ChatGPT verification is pending.** The controlled test used an unpacked Manifest V3 extension in Chrome for Testing. The [browser transcript](evidence/phase1/browser.txt) shows a real block, an empty submission after cancellation and a successful redacted submission. The [integration report](INTEGRATION_MATRIX.md) explains the separate website check. Treat this as a development build for harmless testing.

![Actual warning over the controlled local fixture, with the target field empty](evidence/phase1/blocked.png)

The [detection engine](DETECTION_ENGINE.md) combines AIRLOCK rules, Gitleaks and Presidio with local spaCy analysis. The [accuracy report](ACCURACY_REPORT.md) separates synthetic credential performance from label errors and false blocks. See [latency and resources](PERFORMANCE_REPORT.md), [tool health](TOOL_INTEGRATION.md), [rules](DETECTOR_REGISTRY.md) and [benchmark reproduction](BENCHMARK_METHODOLOGY.md).

## Install the development build

Use a standard Windows account, 64-bit CPython 3.11 or newer with sqlite3, Node.js 24 with npm, and a Chromium browser that permits unpacked extensions. The tested versions are in [TESTING.md](TESTING.md). Use a separate browser profile for evaluation. The native launcher currently needs an ASCII Python executable path with no percent sign.

Use PowerShell 7 in this repository. Close previous AIRLOCK test browsers before rebuilding. First use downloads a pinned compiler, Go modules, a managed Python 3.12 runtime, wheels and an English language model into a dedicated tool environment and developer caches. Allow several GiB of space. Registration is a separate step. The scanner works locally after setup.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
python -I -B scripts/airlock.py status
python -I -B scripts/register.py install --browser chrome
python -I -B scripts/register.py counts
```

1. Open `chrome://extensions/` in the test profile. Enable Developer mode, choose **Load unpacked** and select the generated `dist` folder. Check that the ID is `nbdhakpclohjibjoenceeobmlnocbhap`.
2. Review the site access request. The distribution manifest lists only `https://chatgpt.com/*`. Loading it authorizes that site. Keep the extension out of private sessions. The build has no access to other sites by design.
3. Refresh any already-open ChatGPT tab. Follow the [harmless manual protocol](INTEGRATION_MATRIX.md#manual-chatgpt-check) before relying on a specific editor. Never use a real secret as a test.
4. Use `python -I -B scripts/register.py counts` to read actual totals. A fresh host reports zero. A block means the original was stopped. A `sanitized` outcome means the replacement was inserted. The warning count overlaps these decisions.

For Edge, use `--browser edge` and `edge://extensions/`. This route is unverified. The host is per Windows user, not per browser profile. Registering both browsers uses the same event file. See [privacy and removal](PRIVACY.md) for local storage, registry scope and cleanup.

To update from Phase 0, repeat dependency setup, the build and host installation, reload the extension and refresh the target tab. To stop, remove the extension from the browser, close affected tabs and run `python -I -B scripts/register.py unregister --browser chrome`. Unregister Edge separately if installed. This preserves history.

## Reproduce the local protection test

Run `.\scripts\setup.ps1` first. A production browser registration is unnecessary for the test. Cold analysis can take several seconds. The progress card allows cancellation. WARN and SANITIZE require a choice and never insert the original.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\node_modules\.bin\playwright.cmd install chromium --no-shell
npm.cmd test
npm.cmd run test:browser -- --measure
npm.cmd run bench
```

These tests do not need a production installation, ChatGPT account or real credentials. The browser test writes synthetic clipboard samples in an isolated headless browser. It registers a temporary test host for a random loopback origin, opens an independent test receiver, exercises Ctrl+V and removes the test registration and profile. See [test details and failure history](TESTING.md).

## Scope and source map

| Area | Entry point |
| --- | --- |
| Detection and masking | [Pipeline](engine/pipeline.py) · [Rules](engine/rules.py) · [Policy](engine/model.py) |
| Native protocol, policy and audit trail | [engine/host.py](engine/host.py) |
| Browser event, UI and re-insertion | [extension/content.ts](extension/content.ts) |
| Sender validation and local messaging | [extension/worker.ts](extension/worker.ts) |
| Per-user installation | [scripts/register.py](scripts/register.py) |
| Controlled browser experiment | [tests/browser.mjs](tests/browser.mjs) |
| Decisions and research | [Architecture](ARCHITECTURE.md) · [Research](RESEARCH.md) · [Third-party licenses](THIRD_PARTY_LICENSES.md) |
| Boundaries and operations | [Threat model](THREAT_MODEL.md) · [Limitations](LIMITATIONS.md) · [Security](SECURITY.md) · [Privacy](PRIVACY.md) |
| Engineering | [Roadmap](ROADMAP.md) · [Change log](CHANGELOG.md) · [Contribution rules](AGENTS.md) |

AIRLOCK does not inspect arbitrary network traffic, monitor the Windows clipboard, protect every application, intercept file uploads or verify that a credential is live. An absent extension cannot intercept anything.
