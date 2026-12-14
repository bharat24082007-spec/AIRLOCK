# Verification and reproduction

## Recorded environment

Observed 14 December 2026 on Windows 11 Home Single Language x64 build 26300. Intel Core Ultra 5 225H, 14 logical processors, about 15.5 GiB visible RAM and 304 GiB free on C at inspection. Free RAM was about 0.95 GiB in the initial snapshot. These are workstation measurements under variable load.

* Git 2.56.1.windows.2, CPython 3.15.1, pip 26.2.2, Node 24.22.1, npm 11.19.1. pnpm, Java, dotnet runtime and a .NET Framework compiler were present. Rust, Cargo and Go were absent from PATH.
* Google Chrome 158.0.8127.109 and Microsoft Edge 159.0.4402.55 installed. A Playwright 1255 cache existed. Tests used Playwright 1.66.0 with matching Chrome for Testing 160.0.8195.19, revision 1259.
* Windows Security Center listed Kaspersky and Windows Defender. Defender reported its own antivirus and real-time flags off. No security setting was changed. ExifTool was available. Gitleaks, Semgrep, Bandit, OSV-Scanner, YARA, ClamAV CLI and Tesseract were absent from PATH at inspection. The lab provisioned isolated tools below.

## Reproduce the acceptance gate

Run from the repository root in PowerShell as the current user. A compatible Windows profile must permit unpacked extensions, per-user Native Messaging and the test browser sandbox. First-time dependency downloads require network access. Use only synthetic samples. The fixture accepts HTTP requests on an ephemeral loopback port and random path and provides no scanner API.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\node_modules\.bin\playwright.cmd install chromium --no-shell
npm.cmd test
npm.cmd run test:browser -- --measure
npm.cmd run bench
npm.cmd audit
```

The browser test is independent of the installed product. It creates a unique HKCU test registration and a private temporary profile under LocalAppData. It grants clipboard write to a test origin in that profile, uses the browser clipboard API and presses Ctrl+V. The content script ignores synthetic paste events. The receiver observes page paste handlers, input notifications and explicit submissions over real HTTP. A benign edit provides a positive control. The test fails if either blocked canary appears in requests, captured page logs or the event database. It also checks that no page paste handler posted a payload for protected fields.

The normal run omits `--measure` for 11 events. Measurement adds 15 allow/block pairs. The screenshot is optional. Set `$env:AIRLOCK_CAPTURE = '1'` before running to replace [the fixture screenshot](evidence/blocked.png). Do not capture real drafts. Tests use cleanup in `finally`. After a forced process termination, look for the printed `org.airlock.paste.test_<id>` key and matching `%LOCALAPPDATA%\AIRLOCK-test-<id>` directory. Verify the manifest path before unregistering only that test host with `python -I -B scripts/register.py unregister --fixture <id> --port <port>`. Close the test process before removing that specific disposable directory.

For the separate public site observation run `npm.cmd run probe`. It loads the current build in a new browser profile, observes the public page and prints title, origin and composer visibility. It does not paste. A challenge, missing editor or timeout leaves the live integration pending. Use [the manual check](INTEGRATION_MATRIX.md#manual-chatgpt-check) to verify editing.

## Results

| Check | Observed result | Evidence |
| --- | --- | --- |
| TypeScript build and Python tests | Build succeeded. 10 tests passed, including detector subcases, false positives, transport framing, wrong caller, unauthorized origin, conflicting receipts, replay, failure injection and database content checks. | [Unit log](evidence/unit.txt) |
| Local interception | Fresh database, trusted paste, empty field, possible email warning and one committed block. Cancel produced an empty HTTP submission. Sanitized insertion produced a redacted submission. | [Browser log](evidence/browser.txt) · [Screenshot](evidence/blocked.png) |
| Browser resilience | Literal editable text, stale field, scanner byte refusal, oversized input, password exclusion, extension reload, browser restart, wrong port, database lock and missing host behaved as asserted. | [Test implementation](tests/browser.mjs) |
| Receiver and privacy | Measured run had 21 POSTs, zero blocked canary occurrences, 41 event IDs and 41 rows. Host absence and database lock created no rows. Browser page logs and SQLite canary checks passed. | [Browser log](evidence/browser.txt) |
| External site | Browser saw “Just a moment…” without a composer. | [Public observation](evidence/chatgpt.txt) |
| Dependency and code review tools | npm audit reported zero vulnerabilities. Bandit found no issues in engine and installer. pip-audit reported no known vulnerabilities in the pinned lab requirements and warned about missing hashes. | [Audit output](evidence/audit.txt) |

The scanner exception unit test injects a Python exception to exercise the error path. The browser tests use the actual engine throughout. The scanner refusal uses a real UTF-8 byte overflow. The communication test removes the test registration. None of these tests proves coverage of arbitrary network or clipboard access, all browser logs, OS crash dumps or editor internals.

## Performance

All measurements below are from the recorded run. Values are milliseconds. Python microbenchmarks discard five warm-up calls and use the nearest-rank p95. The warm host benchmark creates requests, runs the handler and commits each transaction without starting a new interpreter. The 16 KiB candidate stress input is 16,380 ASCII bytes.

| Operation | n | Median | p95 | Max |
| --- | ---: | ---: | ---: | ---: |
| Benign 128 bytes | 500 | 0.011 | 0.012 | 0.031 |
| Email detection and sanitization | 500 | 0.013 | 0.018 | 0.075 |
| Benign 16 KiB | 100 | 1.100 | 2.379 | 2.970 |
| Many email candidates | 50 | 2.193 | 3.429 | 3.834 |
| Warm host including SQLite commit | 100 | 2.543 | 4.375 | 6.252 |
| Ctrl+V to observed safe input | 15 | 196 | — | 287 |
| Ctrl+V to visible warning | 15 | 222 | — | 341 |

See [microbenchmarks](evidence/bench.txt) and [browser samples](evidence/browser.txt). End-to-end timings begin immediately before the keyboard action after preparing the clipboard. They include Playwright observation overhead and native process startup. They exclude user choice and the final outcome receipt. The first warning took 346 ms, outside the repeated series. These small samples do not establish a service-level guarantee.

## Failures encountered

* The first build used the deprecated TypeScript `module: none` option and stopped with TS5107. The current configuration uses ESNext output for scripts without imports or exports.
* An initial extension restart attempt timed out after 10 seconds waiting for a service worker event. The next attempt failed after 6.5 seconds waiting for a warning. Chrome's Extensions page showed the command-line-loaded extension was off after reload and asked for Developer mode. The fixture now uses the normal unpacked extension workflow in its disposable profile, verifies a fresh worker global and reloads the document. This failure demonstrates the unprotected inactive-extension case.
* An initial pip-audit invocation lacked the requirement file required for `--disable-pip`. The recorded scan used the complete pinned file.
* The public website check encountered an access challenge on both observations. No live paste result is claimed.

## Optional engine lab

The lab is separate from the product. Use a fresh user-writable directory. Reuse the existing installation by skipping environment creation if this workstation already has the lab. The commands below specify the versions used. First use downloads Python, packages and a checksum-verified GitHub release.

```powershell
$lab = Join-Path $env:LOCALAPPDATA 'AIRLOCK-Phase0-lab'
New-Item -ItemType Directory -Force -Path $lab | Out-Null
python -m venv "$lab\bootstrap"
& "$lab\bootstrap\Scripts\python.exe" -m pip install uv==0.13.15
& "$lab\bootstrap\Scripts\uv.exe" venv --python 3.12.16 --managed-python "$lab\analyzer"
& "$lab\bootstrap\Scripts\uv.exe" pip install --python "$lab\analyzer\Scripts\python.exe" -r research\lab-requirements.txt
python -I -B research\fetch_gitleaks.py $lab
& "$lab\analyzer\Scripts\python.exe" -I -B research\compare.py "$lab\gitleaks.exe"
& "$lab\analyzer\Scripts\bandit.exe" -r engine scripts
& "$lab\analyzer\Scripts\pip-audit.exe" -r research\lab-requirements.txt --no-deps --disable-pip --progress-spinner off
```

The [comparison](evidence/engines.txt) exercises Gitleaks stdin and two Presidio recognizers. It reports only labels, detector names and timing. [Research](RESEARCH.md) documents why these packages are excluded from real-time scans.
