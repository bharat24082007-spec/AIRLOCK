# Phase 14 PRISM checks

Use the managed file runtime after both setup scripts. Keep the desktop and browser interaction harnesses serial. Each run writes into a new private output directory.

```powershell
$py = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\xray\Scripts\python.exe"
& $py -I -B tests/prism_e2e.py .local/prism14-visual-attempt-1
& $py -I -B tests/desktop_e2e.py .local/prism14-desktop-attempt-1
```

Repeat the inherited core, file, controlled receiver and bounded isolation checks from [PROVING GROUND reproduction](REPRODUCIBILITY_GUIDE.md). Review the two affirmative Expo decisions separately. Keep corrected attempts and measured Windows review findings in the [PRISM result](UI_REGRESSION_REPORT.md).

# Phase 13 PROVING GROUND checks

Start with the [reproduction guide](REPRODUCIBILITY_GUIDE.md) and use a distinct output directory for each first attempt and retry. The consolidated runner executes the current build, controlled browser, desktop, protocol, file and resource scenarios. Keep the frozen detection challenge and all human study material separate from production activity. Read the actual result dictionaries and test scope in addition to exit codes.

# Phase 12 FORTRESS checks

Run the Phase 11 desktop IPC and Windows harness and the core and file workflows below. Use the Phase 12 setup scripts in order, and keep browser and interactive desktop tests serial outside deliberate overlap measurements. Scope all fixtures and profiles to AIRLOCK test resources.

```powershell
$root = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1"
$py = "$root\xray\Scripts\python.exe"
& $py -I -B scripts/stage.py --audit
& $py -I -B tests/desktop_ipc.py
& $py -I -B tests/desktop_e2e.py .local/fortress-desktop
node tests/connection.mjs
python -I -B tests/protocol.py
npm.cmd test
npm.cmd run test:browser
npm.cmd run bench
npm.cmd audit
npm.cmd sbom --sbom-format cyclonedx --package-lock-only
git diff --check
```

Use `tests/isolation.py --access-only` with the authorized same-computer private IPv4 described below. This runs selected access denials and bounded framing and recovery checks. Use an approved disposable environment for high-commit and package-state tests. See the [actual runs](RELIABILITY_REPORT.md).

For intentional overlap, use the file benchmark environment with psutil and a fresh output path under `.local`. Run `benchmarks/fortress_overlap.py` with the managed file Python path, output directory and either `clipboard` or `files`. The latter uses the controlled Chromium upload harness. Keep private profiles out of the schedule. [Concurrency measurements](CONCURRENCY_REPORT.md)

# Phase 11 CONTROL checks

Run the existing acceptance and isolation commands below. Use the fixed managed file runtime for desktop IPC and GUI checks. [Desktop commands and results](DESKTOP_TEST_REPORT.md)

# Phase 10 VAULT checks

Use the standard Windows setup, then run the Phase 9 and core acceptance commands below. Use disposable profiles and synthetic content. UI tests write synthetic data to the system clipboard. Run browser suites serially.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
.\scripts\setup-xray.ps1
npm.cmd test
npm.cmd run test:browser
node tests/vault.mjs
npm.cmd run bench
python -I -B benchmarks/vault10.py
npm.cmd audit
git diff --check
```

The VAULT UI harness starts a loopback receiver, installs a temporary native host, loads the built extension and uses the real scanners. It grants test clipboard-read permission to compare synthetic values. Clipboard writes use an actual user click. It independently reopens the browser-managed download and drives separate failure paths with test-only copy and export rejection. Keep real receiver results separate from injected failure tests. The benchmark runs actual candidate rescans and SQLite writes without a browser. Qualification evidence stays synthetic and paths, IDs and raw runtime files stay private.

To reproduce Phase 9, export the annotated tag with `git archive`, use its original dependency locks and commands, and reproduce file fixtures in a private lab from the locked generators. Reuse only generated synthetic fixtures. Inspect the individual outcome dictionaries, protected request membership, output reopen results and browser console summaries. A zero script exit alone does not establish full scope.

## Earlier reproduction instructions

# Phase 9 reproduction

Use the [installation steps](README.md), the complete Phase 8 clipboard, browser, parser, isolation, installed-channel, Shield, receiver, performance and audit commands below. Run interactive suites serially with disposable profiles. Browser checks replace the system clipboard. No real-site switches. Never run with -O. Keep generated outputs in ignored private lab locations. Use the signed-in user's existing scoped GitHub CLI helper for publication.

## Research and verification

Use Git archive exports of `0c800ae`, `fc34684` and `cc254d3` in separate new directories as p7, freeze and p8. The Phase 7 legacy bridge from the prior lab was already present on this system. Follow the archive instructions below in a dedicated test account if absent. The lab Python is the separate managed 3.12.16 environment from [file reproduction](FILE_BENCHMARK_REPORT.md), including psutil 7.2.2, NumPy 2.5.5 and ONNX Runtime 1.32.0. Use a new lab directory and the original hash-checked synthetic inputs. Keep application runtimes separate.

```powershell
$root = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1"
$py = "$root\xray\Scripts\python.exe"
& $py -I -B scripts/stage.py --audit
& $py -I -B tests/budget9.py
python -I -B benchmarks/score8.py $p7 0c800ae950c3fbba8d67e7b4633fc6952adbe9cb
python -I -B benchmarks/score8.py $freeze fc346841b63db55a0c14a371cfa3793ae8856b94
python -I -B benchmarks/audit9.py $freeze
python -I -B benchmarks/score8.py . phase9
& $bench -I -B benchmarks/sentinel9.py
& $bench -I -B benchmarks/sentinel9.py $lab
python -I -B benchmarks/score9.py $p8
python -I -B benchmarks/score9.py .
& $bench -I -B benchmarks/shadow9.py . $lab
python -I -B benchmarks/recheck9.py .
python -I -B benchmarks/evaluate.py dev "$root\detect-secrets-1.5.0.json" --out "$lab\devResults"
```

For the two encoder commands only, obtain `tokenizer.json` and `onnx/model_quint8_avx2.onnx` from the [pinned publisher tree](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42) as files directly under $lab. Obtain [Tokenizers 0.23.3](https://pypi.org/project/tokenizers/0.23.3/#files) cp310-abi3-win_amd64. Check each with Get-FileHash against [the card](MODEL_CARD.md) before use. Install the verified wheel into a new private $lab\tok directory with `uv pip install --no-index --no-deps --target "$lab\tok" $wheel`. Use only local trusted research paths. No Hub dependency or external model code is needed for these calls. Never run inference on personal inputs. Record candidate digests and abort on mismatch or incomplete scans.

Run [PURIFY](SANITIZATION_BENCHMARK.md) normally or partition its 258 generated cases by index modulo three. In separate empty output directories run `& $py -I -B benchmarks/purify_run.py "$lab\inputs" "$lab\out$i" --shard "$i/3"` for i in 0, 1 and 2. Verify 86 cases per report, every unchanged count and empty unexpected dictionaries. Copy only numbered generated exports and receipts to one fresh directory with duplicate rejection, then run `& $bench -I -B benchmarks/fidelity.py "$lab\inputs" "$lab\joined"`. Require 242 matching receipts and empty failures. Preserve unsuccessful attempts separately. [Recorded outcomes](evidence/phase9/README.md).

## Historical instructions

# Verification and reproduction

## Phase 8 acceptance

Use synthetic content only. These tests change the clipboard and launch disposable browser profiles. Run browser UI suites serially. Hardware environment was Windows 11 Home Single Language x64 build 26300, 14 logical CPUs, approximately 15.5 GiB usable RAM. PowerShell 7.7.0, Node 24.22.1, npm 11.19.1, Playwright 1.66.0, system CPython 3.15.1, managed CPython 3.12.16, uv 0.13.15, Go 1.27.5, Tesseract 5.5.4, Leptonica 1.87.0. See [browser versions](INTEGRATION_MATRIX.md), [detectors](evidence/phase8/statusLast.json) and [locks](THIRD_PARTY_LICENSES.md).

Follow [installation](README.md#install-and-launch) including both setup scripts. Install Playwright Chromium as shown in Phase 5. Use the following after setup. The address must be an authorized private IPv4 assigned to this same computer. The test binds only two ephemeral ports and passes no sensitive content. An omitted address leaves the check incomplete. The commit probe requires four GiB of spare commit.

```powershell
$root = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1"
$py = "$root\xray\Scripts\python.exe"
$addr = Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.AddressState -eq 'Preferred' -and $_.IPAddress -match '^(192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[01])\.)'
} | Select-Object -First 1 -ExpandProperty IPAddress
if (!$addr) { throw 'Missing controlled interface' }
npm.cmd test
node tests/transport.mjs
node tests/adapters.mjs
python -I -B tests/protocol.py
& $py -I -B tests/isolation.py $addr
& $py -I -B tests/xray_checks.py
& $py -I -B tests/xray_ui.py
& $py -I -B tests/purify_checks.py
& $py -I -B tests/purify_ui.py
& $py -I -B benchmarks/upload_fidelity.py
& $py -I -B tests/gateway_checks.py
npm.cmd run test:browser
npm.cmd run test:browser -- --qualify --measure --idle
node tests/installed.mjs --windows-dialog --edge-dialog
node tests/installed.mjs --chromium-shield
node tests/connection.mjs
npm.cmd run bench
python -I -B benchmarks/startup.py
& "$root\runtime\Scripts\python.exe" -I -B benchmarks/performance.py
& "$root\runtime\Scripts\python.exe" -I -B benchmarks/transport8.py
python -I -B benchmarks/held7.py
npm.cmd audit
git diff --check
```

Run the separate [211-file](FILE_BENCHMARK_REPORT.md), [258-case](SANITIZATION_BENCHMARK.md) and [254-inspection](UPLOAD_BENCHMARK_REPORT.md) procedures below their Phase 8 results. Inspect the outcome dictionaries even after exit zero. Run `& $bench -I -B benchmarks/alternatives8.py` using the separate locked lab environment from the file procedures. Use `--out` with a fresh directory when running `benchmarks/evaluate.py dev` with the Phase 0 baseline to preserve historical evidence. The older isolation command without an address is obsolete for Phase 8.

To reproduce the original baseline, export `airlock-phase-7` with `git archive`, expand into a new private lab directory, set `$p7` to its absolute path and run its setup and tests from there first. Its setup creates the legacy bridge. Export `fc346841b63db55a0c14a371cfa3793ae8856b94` likewise into `$p8`. Return to the current checkpoint for setup and [fresh scoring](BENCHMARK_METHODOLOGY.md). The new bridge has a separate name. Never run setup during tests. Use a fresh Windows test account for legacy workers because the old design allows more access.

See [evidence](evidence/phase8/README.md), [audit](SECURITY_REVIEW.md) and [publication](GITHUB_WORKFLOW.md). Earlier version numbers, one-argument isolation commands and historical performance results below describe the corresponding earlier trees.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Verification and reproduction

## Phase 7 acceptance

Use the Phase 6 and Phase 5 setup and test commands below. The file and clipboard hosts have separate registrations. Reinstall both after building. Start from the repository root in PowerShell.

```powershell
$py = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\xray\Scripts\python.exe"
& $py -I -B tests/gateway_checks.py
& $py -I -B tests/isolation.py
& $py -I -B benchmarks/upload_fidelity.py
npm.cmd run test:browser -- --qualify --measure --idle
node tests/installed.mjs --windows-dialog --edge-dialog
python -I -B benchmarks/held7.py
```

The Phase 6 archive replay passed 39 unit, 14 parser and 14 PURIFY checks and preserved all 211 inspection and 258 sanitization outcomes. Canonical JSON for the 400-case score matched after parsing. The initial shell comparison tested raw formatting, which differed. The current build passed 40 unit checks and the [eight file protocol checks](evidence/phase7/transfer.txt). The [211-file current run](evidence/phase7/inspection.json) found no missed benchmark expectations.

The ordinary browser suite passed on rerun after one timeout scenario produced a generic scanner error. Both runs kept the payload out of the field. The retry reproduced the expected timeout receipt. [Initial browser run](evidence/phase7/browser-first.txt) · [Rerun](evidence/phase7/browser.txt)

The installed Chrome and Edge replays each recorded 29 events on both phases with native Paste, approved receiver actions and autosave exposure documented. The archived Chrome replay used the Phase 7 test wait and context-menu retry with the Phase 6 product. [Phase 6 Chrome](evidence/phase7/baseline-installed-chrome.txt) · [Phase 6 Edge](evidence/phase7/baseline-installed-edge.txt) · [Phase 7 Chrome](evidence/phase7/installed-chrome.txt) · [Phase 7 Edge](evidence/phase7/installed-edge.txt) Initial installed test attempts are retained. The recovery notice test now allows up to 15 seconds and the disposable context-menu check retries once. The installed-browser file receiver has independent passing Chrome and Edge runs.

The [upload benchmark](UPLOAD_BENCHMARK_REPORT.md) adds the loopback fixture and separate browser mode. The authorized real-site test has a distinct command and requires current explicit permission before any file selection. A disposable profile does not confer authorization by itself.

## Phase 6 acceptance

Run the Phase 5 setup, build, browser, protocol, detector, parser, audit and Git commands below against the current tree. Use the same file runtime in PowerShell 7. The installed-channel commands use disposable profiles. Avoid unrelated clipboard work. Run the following additional commands from the repository root.

```powershell
$py = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\xray\Scripts\python.exe"
& $py -I -B tests/purify_checks.py
& $py -I -B tests/isolation.py
& $py -I -B benchmarks/upload_fidelity.py
& $py -I -B tests/purify_ui.py
python -I -B benchmarks/excerpts.py
python -I -B benchmarks/held6.py
```

[Baseline](evidence/phase6/baseline.txt) reproduced 38 tests, 14 parser checks, transport, protocol and the latency microbenchmark. [Original 211 files](evidence/phase6/baselineFiles.json) had no missed expectations. Both native menus were pending on the [first baseline](evidence/phase6/baselineInstalled.txt) and passed on the [repeat](evidence/phase6/baselineRetry.txt). The original [guest evidence](LIVE_QUALIFICATION.md) remains historical. Reproduction did not require signing in or sending content.

Current evidence covers [build](evidence/phase6/build.txt), [39 tests](evidence/phase6/unit.txt), [14 parser checks](evidence/phase6/parser.txt), [14 PURIFY checks](evidence/phase6/safety.txt), [isolation](evidence/phase6/isolation.txt), [X-Ray UI](evidence/phase6/xrayUI.txt), [PURIFY UI](evidence/phase6/ui.txt), [adapters](evidence/phase6/adapters.txt), [transport](evidence/phase6/transport.txt), [protocol](evidence/phase6/protocol.txt) and [211-file recheck](evidence/phase6/recheck.json). The UI harness substitutes only affirmative human confirmation and destination dialogs for generated inputs. Native picker and Explorer drop gestures remain manual checks. See the [browser matrix](INTEGRATION_MATRIX.md), [258-file procedure](SANITIZATION_BENCHMARK.md), [accuracy report](ACCURACY_REPORT.md), [security review](SECURITY.md) and [public checkpoint procedure](GITHUB_WORKFLOW.md).

## Phase 5 acceptance

Use a standard Windows x64 account, PowerShell 7, Python 3.13+ and Node 24. The recorded workstation used CPython 3.15.1, Node 24.22.1, npm 11.19.1, uv 0.13.15, managed Python 3.12.16 and Go 1.27.5. Browser checks write synthetic text to the system clipboard and open disposable profiles. Finish unrelated clipboard work first. Use a fresh shell with no site or screenshot overrides. Start at the repository root.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
.\scripts\setup-xray.ps1
python -I -B scripts/airlock.py status
.\node_modules\.bin\playwright.cmd install chromium --no-shell
$py = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\xray\Scripts\python.exe"
npm.cmd test
node tests/transport.mjs
node tests/adapters.mjs
python -I -B tests/protocol.py
& $py -I -B tests/xray_checks.py
& $py -I -B tests/xray_ui.py
npm.cmd run test:browser
npm.cmd run test:browser -- --qualify --measure --idle
node tests/installed.mjs --chromium-shield
node tests/installed.mjs --windows-dialog --edge-dialog
npm.cmd run bench
npm.cmd audit
git diff --check
git diff --cached --check
```

The [before-change run](evidence/phase5/baseline.txt) passed 37 tests and 18 browser events, with [29 events per installed browser](evidence/phase5/baseline-installed.txt). The [new build](evidence/phase5/build.txt), [38 unit tests](evidence/phase5/unit.txt), [14 file tests](evidence/phase5/parser.txt), [UI](evidence/phase5/ui.txt), [transport](evidence/phase5/transport.txt), [protocol](evidence/phase5/protocol.txt), [controlled adapters](evidence/phase5/adapters.txt), [ordinary browser](evidence/phase5/ordinary.txt) and [browser matrix](INTEGRATION_MATRIX.md) are separate runs. Check each channel for PENDING. The qualified browser run includes the base scenarios.

Reproduce the [generated corpus](FILE_BENCHMARK_REPORT.md), [accuracy comparison](BENCHMARK_METHODOLOGY.md) and [privacy review](GITHUB_WORKFLOW.md). Using the audit tools described below, include the new runtime in the scan. Package audits may send dependency coordinates to advisory services.

```powershell
semgrep scan --metrics=off --disable-version-check --config security/semgrep.yml --no-git-ignore --error engine extension scripts native xray
bandit -r engine scripts xray
pip-audit -r requirements.lock --disable-pip --require-hashes
pip-audit -r files.lock --disable-pip --require-hashes
pip-audit -r benchmarks/file-requirements.txt --disable-pip --no-deps
$deps = Join-Path $env:TEMP ("airlock-locks-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $deps
Copy-Item native/go.mod,native/go.sum,package-lock.json $deps
Copy-Item requirements.lock "$deps\requirements.txt"
Copy-Item files.lock "$deps\requirements-files.txt"
Push-Location $deps
osv-scanner scan source --no-resolve -L package-lock.json -L go.mod -L requirements.txt -L requirements-files.txt
Pop-Location
```

See [security findings](SECURITY.md) for the nonzero Bandit and Gitleaks results. Keep generated files outside Git. Do not invoke real website tests without specific authorization.

## Recorded environment

Observed 14 December 2026 on Windows 11 Home Single Language x64 build 26300. Intel Core Ultra 5 225H, 14 logical processors, about 15.5 GiB visible RAM and 304 GiB free on C at inspection. Free RAM was about 0.95 GiB in the initial snapshot. These are workstation measurements under variable load.

* Git 2.56.1.windows.2, CPython 3.15.1, pip 26.2.2, Node 24.22.1, npm 11.19.1. pnpm, Java, dotnet runtime and a .NET Framework compiler were present. Rust, Cargo and Go were absent from PATH.
* Google Chrome 158.0.8127.109 and Microsoft Edge 159.0.4402.55 installed. A Playwright 1255 cache existed. Tests used Playwright 1.66.0 with matching Chrome for Testing 160.0.8195.19, revision 1259.
* Windows Security Center listed Kaspersky and Windows Defender. Defender reported its own antivirus and real-time flags off. No security setting was changed. ExifTool was available. Gitleaks, Semgrep, Bandit, OSV-Scanner, YARA, ClamAV CLI and Tesseract were absent from PATH at inspection. The lab provisioned isolated tools below.

## Phase 4 reproduction

Use 64-bit Python 3.13+ for Windows private directory creation, Node 24, PowerShell 7 and a standard Windows account. During Phase 2 initial free RAM was about 2.15 GiB. The system Python was 3.15.1. Detector setup uses managed 3.12.16, spaCy 3.8.21, en_core_web_sm 3.8.0, Presidio Analyzer 2.2.366, Gitleaks 8.30.1 and Go 1.27.5. See [installer](scripts/setup.ps1), [locks](requirements.lock) and [browser evidence](RELIABILITY_REPORT.md). Local measurements were collected throughout 14 December under variable load.

The browser commands use disposable directories and a random HKCU fixture registration under the current Windows account. They overwrite the OS clipboard with synthetic text. Do not run them concurrently with personal clipboard work. The headed switches open the installed browsers in clean test profiles. The optional public probe navigates four sites without entering data.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
python -I -B scripts/airlock.py status
.\node_modules\.bin\playwright.cmd install chromium --no-shell
npm.cmd test
node tests/transport.mjs
node tests/adapters.mjs
python -I -B tests/protocol.py
npm.cmd run test:browser
npm.cmd run test:browser -- --qualify --measure --idle
npm.cmd run bench
python -I -B benchmarks/startup.py
node tests/connection.mjs
& "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\runtime\Scripts\python.exe" -I -B benchmarks/performance.py
node tests/installed.mjs --chromium-shield
node tests/installed.mjs --windows-dialog --edge-dialog
# Optional public check only
# npm.cmd run probe
npm.cmd audit
git diff --check
git diff --cached --check
```

Use a fresh shell with no AIRLOCK_SITE override for the gate. [Benchmark instructions](BENCHMARK_METHODOLOGY.md) include both original splits, detect-secrets and the additional challenge. Set `$env:AIRLOCK_CAPTURE='1'` only to regenerate the four synthetic UI screenshots in `evidence/phase4`. The ordinary browser test runs the original 18-event sequence. The extended run adds failure, UI, idle and endurance cases. Installed-channel checks print PENDING on blocked capabilities. Read the transcript instead of relying solely on the process exit status. The native folder test uses an English Windows dialog, an exact disposable profile, a matching browser PID and a dedicated extension path. It never operates a personal profile.

The [clean Phase 4 export](evidence/phase4/clean.txt) reproduced the working extension files, setup, transport and pipe checks, 37 unit tests, the 154-case regression and the fresh challenge with identical JSON, then passed the ordinary trusted browser run. See [the acceptance report](COMPATIBILITY_REPORT.md) for the longer controlled runs and their receiver controls. The assistant tests download a temporary content-free report into the disposable profile. Do not run the [live test](LIVE_QUALIFICATION.md) without separate authorization. The developer environment used a fresh profile, an isolated registration and no external Send actions.

The [Phase 3 export](evidence/phase3/clean.txt) checked the build outputs against the working build, repeated the [three-version comparison](BENCHMARK_METHODOLOGY.md) and both regression splits, ran the transport and real pipe suites, 32 tests and the ordinary browser test. See the [reproduced Phase 2 baseline](BASELINE_REPORT.md), [installed tests](evidence/phase3/extended.txt) and [extended browser checks](evidence/phase3/browser.txt) for separate runs.

### Historical baseline reproduction

Export each older tag to its own new directory and use the original tests from the export. The installed detectors and Playwright browser may be reused.

```powershell
$base=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("airlock-baselines-"+[guid]::NewGuid()))
foreach($tag in 'airlock-phase-1','airlock-phase-0') {
  $dir=New-Item -ItemType Directory -Path "$base\$tag"
  git archive --format=tar -o "$dir.tar" $tag
  tar -xf "$dir.tar" -C $dir
  Push-Location $dir
  try {
    npm.cmd ci --ignore-scripts
    npm.cmd run build
    npm.cmd test
    npm.cmd run test:browser -- --measure
    npm.cmd run bench
    npm.cmd audit
    if ($tag -eq 'airlock-phase-1') {
      $root=Join-Path $env:LOCALAPPDATA 'AIRLOCK-Tools-v1'
      & "$root\runtime\Scripts\python.exe" -I -B benchmarks/performance.py
      & "$root\comparison\Scripts\python.exe" -I -B benchmarks/baseline_ds.py "$base\ds.json"
      python -I -B benchmarks/evaluate.py dev "$base\ds.json"
      python -I -B benchmarks/evaluate.py held "$base\ds.json"
    }
  } finally { Pop-Location }
}
```

The [Phase 0 transcript](evidence/phase2/airlock-phase-0.txt) passed ten tests and 41 distinct browser events. [Phase 1](evidence/phase2/airlock-phase-1.txt) passed 23 tests and 218 distinct events, and reproduced the original development and held scores. [Phase 2](evidence/phase2/unit.txt) includes all 23 plus three new cases. [Transport](evidence/phase2/transport.txt), [endurance](evidence/phase2/browser.txt), [restart](evidence/phase2/worker-stop.txt), [cold connection](evidence/phase2/connection.txt) and [site observations](evidence/phase2/sites.txt) are separate evidence. A [clean export](evidence/phase2/clean.txt) checks repeat builds and scores on the same workstation. No clean VM or live editor qualification is implied.

If interrupted, inspect the manifest path for the exact printed test UUID before unregistering with `python -I -B scripts/register.py unregister --fixture <16hex> --port <port> --browser <browser>`. Only remove that matching disposable directory after its browser exits. Do not delete an existing user profile.

## Security checks

For the optional [OSV scan](evidence/phase3/osv.txt) use the [Windows x64 2.7.1 release](https://github.com/google/osv-scanner/releases/tag/v2.7.1). The executable used here had SHA-256 `7121dcf420aefbbf89a7f0050c4d3094e079ff93afd334dfc96f16b02ec85800`. Put it on the audit shell PATH. Advisory queries use package metadata. Run from the repository root.

```powershell
$auditDir=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("airlock-osv-"+[guid]::NewGuid()))
Copy-Item requirements.lock "$auditDir\requirements.txt"
Copy-Item native\go.mod, native\go.sum, package-lock.json $auditDir
Push-Location $auditDir
try {
  osv-scanner.exe scan source --no-resolve -L package-lock.json -L go.mod -L requirements.txt
} finally { Pop-Location }
```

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

Inspect staged changes with the pinned CLI before creating a checkpoint. This pipeline prints only rule, file and line. A finding returns status 1 and requires review.

```powershell
& "$root\gitleaks-cli.exe" git --staged --redact=100 --no-banner --no-color --report-format json --report-path - |
  ConvertFrom-Json | Select-Object RuleID,File,StartLine
```

For a fresh local permission check, register a disposable fixture with an unused random 16-hex identifier and the matching test command, run `node tests/connection.mjs` for the live transport check, and inspect the relevant directory ACL. The connection test removes its own separate registration on exit. An offline example for a temporary host follows.

```powershell
$id=[guid]::NewGuid().ToString('N').Substring(0,16)
$folder=Join-Path $env:LOCALAPPDATA "AIRLOCK-test-$id"
if (Test-Path -LiteralPath $folder) { throw 'Use another fixture ID' }
python -I -B scripts/register.py install --fixture $id --port 49899
try {
  $file=Join-Path $folder events.sqlite
  python -I -B -c "import sys;sys.path.insert(0,'engine');import host;host.history(sys.argv[1],'history')" $file
  (Get-Acl -LiteralPath $folder).Access
  (Get-Acl -LiteralPath $file).Access
} finally {
  python -I -B scripts/register.py unregister --fixture $id --port 49899
}
```

After inspecting, remove only that printed test directory. The evidence records specific tool versions and advisory data available at the time of execution. Future results can change. See [security review](SECURITY.md).
