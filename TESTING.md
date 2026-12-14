# Verification and reproduction

## Recorded environment

Observed 14 December 2026 on Windows 11 Home Single Language x64 build 26300. Intel Core Ultra 5 225H, 14 logical processors, about 15.5 GiB visible RAM and 304 GiB free on C at inspection. Free RAM was about 0.95 GiB in the initial snapshot. These are workstation measurements under variable load.

* Git 2.56.1.windows.2, CPython 3.15.1, pip 26.2.2, Node 24.22.1, npm 11.19.1. pnpm, Java, dotnet runtime and a .NET Framework compiler were present. Rust, Cargo and Go were absent from PATH.
* Google Chrome 158.0.8127.109 and Microsoft Edge 159.0.4402.55 installed. A Playwright 1255 cache existed. Tests used Playwright 1.66.0 with matching Chrome for Testing 160.0.8195.19, revision 1259.
* Windows Security Center listed Kaspersky and Windows Defender. Defender reported its own antivirus and real-time flags off. No security setting was changed. ExifTool was available. Gitleaks, Semgrep, Bandit, OSV-Scanner, YARA, ClamAV CLI and Tesseract were absent from PATH at inspection. The lab provisioned isolated tools below.

## Phase 1 gate

From a Windows x64 checkout with PowerShell 7, Python 3.11+ and Node 24, run the following as the current user. The [installer](scripts/setup.ps1) prepares local detectors without registering a production host. First-time installation requires a network connection. Reuse the installed dependencies for offline scanning.

```powershell
.\scripts\setup.ps1
python -I -B scripts/airlock.py status
npm.cmd ci --ignore-scripts
npm.cmd run build
.\node_modules\.bin\playwright.cmd install chromium --no-shell
npm.cmd test
npm.cmd run test:browser -- --measure
npm.cmd run bench
npm.cmd audit
& "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\runtime\Scripts\python.exe" -I -B benchmarks/performance.py
git diff --check
```

The [corpus commands](BENCHMARK_METHODOLOGY.md#reproduce) reproduce all engine comparisons. The separate `npm.cmd run probe` public browser check contacts ChatGPT without attempting sign-in, paste or submission. It cannot establish live compatibility. See [manual procedure](INTEGRATION_MATRIX.md#manual-chatgpt-check).

## Evidence and acceptance

| Scope | Observations |
| --- | --- |
| Phase 0 baseline | [Pre-change run](evidence/phase1/before.txt) matched checkpoint `da735b9`. Ten tests passed and all 41 events were unique, with 21 POSTs and no blocked marker. The original [Phase 0 evidence](evidence/browser.txt) remains available. |
| Unit and real-tool integration | [23 tests](evidence/phase1/unit.txt) passed. Coverage includes the upstream CLI, timed-out execution, substituted binary rejection, warm worker reuse, process failure and recovery, incomplete verification, malformed frames, bad origins, caller validation, policy modes, Unicode, masking and storage privacy. |
| Browser | [Recorded measured run](evidence/phase1/browser.txt) started empty, recorded 218 unique events and received 109 HTTP POSTs. No blocked canary appeared in received requests, page logs or the database. A committed mixed event contains AIRLOCK, Gitleaks and Presidio provenance and a verified sanitized receipt. |
| Lifecycle | Extension reload, same-profile browser restart, stale selection, rapid paste, navigation, a real one-millisecond detector timeout, cancellation of a pending cold decision, missing host and locked database all passed. The actual workers run in the browser suite. |
| Accuracy | [Report](ACCURACY_REPORT.md) and [error analysis](FALSE_POSITIVE_ANALYSIS.md). Both aggregate files reproduced byte-for-byte on a second run with a new comparison environment. No incomplete accuracy scans were observed. |
| Performance | [Process measurements](evidence/phase1/performance.json) and [browser timings](PERFORMANCE_REPORT.md). Cold initialization and repeated warm decisions are reported separately. |
| Live website | [Public observation](evidence/phase1/chatgpt.txt) saw a challenge without the composer. Pending verification. |

The browser fixture uses a separate unpacked extension build for an ephemeral loopback origin. A disposable profile receives clipboard-write permission for the test origins. Playwright writes synthetic samples, then presses Ctrl+V. A capture handler, input listener and explicit submission send actual HTTP POSTs to an independent test receiver. The benign insertion and redacted submission provide positive controls. This is evidence for those paths only. The receiver has no scanner endpoint.

The ordinary browser run creates 18 events. The measurement option adds 100 pairs. Set `$env:AIRLOCK_CAPTURE='1'` to replace [the screenshot](evidence/phase1/blocked.png). Tests clean up the test registration, profile and database in a finally block. After a forced interruption, confirm the printed test host's manifest path and unregister only that fixture with `python -I -B scripts/register.py unregister --fixture <id> --port <port>`. Do not delete a personal browser profile.

## Baseline defects and remaining debt

The earlier host started an interpreter for each request, took the SQLite write lock before scanning, used a single rule engine and could not distinguish engine-specific incomplete work. It also accepted duplicate JSON fields. Phase 1 reuses processes, moves scanning before the transaction, rejects duplicate keys, correlates detectors and separates scan verification from edit receipts. No critical regression was observed in the pre-change gate. Earlier extension reload problems and the need for a tab refresh are described in the Phase 0 checkpoint. An inactive script or unavailable audit store can still leave a protection or evidence gap.

## Security checks

An initial clean export found that a second setup run tried to overwrite a read-only Gitleaks license copied from Go's module cache. Setup now compares that file with the pinned source and only copies it when absent. A new staged-file export produced byte-identical extension files, passed setup against the installed tool directory, passed 23 tests and passed the ordinary browser run with 18 distinct events and nine receiver POSTs. This checked an upgrade on the same machine. A fresh Windows VM remains untested.

Use separate audit environments to avoid changing the product runtime. The commands below expect the detector setup. Review findings even if a tool exits nonzero. The four reviewed Bandit warnings are intentionally retained.

```powershell
$root = Join-Path $env:LOCALAPPDATA 'AIRLOCK-Tools-v1'
$uv = "$root\bootstrap\Scripts\uv.exe"
& $uv venv --python 3.12.16 --managed-python "$root\audit"
& $uv pip install --python "$root\audit\Scripts\python.exe" bandit==1.9.4 pip-audit==2.10.1
& "$root\audit\Scripts\bandit.exe" -r engine scripts
& "$root\audit\Scripts\pip-audit.exe" -r requirements.lock --require-hashes --disable-pip --progress-spinner off
& $uv venv --python 3.12.16 --managed-python "$root\semgrep"
& $uv pip install --python "$root\semgrep\Scripts\python.exe" semgrep==1.189.0
& "$root\semgrep\Scripts\semgrep.exe" scan --metrics=off --disable-version-check --config security\semgrep.yml --no-git-ignore --error engine extension scripts native
$env:PATH = "$root\go\bin;$env:PATH"
$env:GOBIN = $root
$env:CGO_ENABLED = '0'
Push-Location native
go mod verify
go vet ./...
go install golang.org/x/vuln/cmd/govulncheck@v1.11.0
& "$root\govulncheck.exe" ./...
& "$root\govulncheck.exe" -mode binary "$root\gitleaks-cli.exe"
Pop-Location
```

The evidence records specific tool versions and advisory data available at the time of execution. Future results can change. See [security review](SECURITY.md).
