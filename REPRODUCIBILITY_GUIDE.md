# PROVING GROUND reproduction

Use Windows x64, synthetic inputs, a fixed source commit and private attempt output folders. Interactive suites write to the system clipboard and use disposable browser profiles. Run browser and desktop tests serially outside documented overlap. Start the scored detector run from a clean source checkout and record its commit and status before scoring. The form's offline browser smoke uses the installed Chromium channel from the pinned Playwright package.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
.\scripts\setup-xray.ps1
$tool = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1"
$py = "$tool\xray\Scripts\python.exe"
& $py -I -B scripts/stage.py --audit
python -I -B benchmarks/proving_detection.py
pwsh -NoProfile -File scripts/proving-ground.ps1 -Output .local/core-attempt-1
node tests/annotation13.mjs .local/annotation-attempt-1
python -I -B research/agreement13.py .local/annotation-attempt-1/packet.jsonl .local/annotation-attempt-1/test-a.json .local/annotation-attempt-1/test-b.json
```

Configure the separate [file benchmark Python](FILE_BENCHMARK_REPORT.md#reproduce), ExifTool and Poppler. Use the absolute path of that interpreter as `$bench`.

```powershell
pwsh -NoProfile -File scripts/proving-ground.ps1 -Group files -Output .local/files-attempt-1 -BenchPython $bench
pwsh -NoProfile -File scripts/proving-ground.ps1 -Group receivers -Browser chrome -Output .local/chrome-attempt-1 -BenchPython $bench
pwsh -NoProfile -File scripts/proving-ground.ps1 -Group receivers -Browser edge -Output .local/edge-attempt-1 -BenchPython $bench
& $bench -I -B benchmarks/proving_files.py generate .local/fresh13
$fresh = (Resolve-Path .local/fresh13).Path
& $py -I -B benchmarks/proving_files.py qualify $fresh
npm.cmd run test:browser -- --qualify --measure
pwsh -NoProfile -File scripts/proving-ground.ps1 -Group overlap -Overlap clipboard -Output .local/overlap-clipboard-1 -BenchPython $bench
```

Use `-Overlap files` in a new output folder for desktop plus controlled Chromium file preparation. For `-Group isolation`, supply `-InterfaceAddress` with an authorized private IPv4 assigned to this workstation. The runner uses access-only mode. Check result dictionaries even when scripts exit zero. Preserve first attempts in private storage, record retries under new paths and export privacy-reviewed aggregates.

For a targeted PURIFY retry, keep the same authorized synthetic input directory and pass `--cases 188` to `benchmarks/purify_run.py` with a new absolute output directory. Use the case number from the relevant first-pass report. If collecting evidence across attempts, use each verified receipt's format to select its exact output. Copy those outputs and receipts into a new private folder, abort on any duplicate and independently reopen the combined set with `benchmarks/fidelity.py`. Keep first-pass and retry summaries with the combined fidelity report.

For runtime reproduction, run setup once, retain the verified generation identifier privately, then run setup again when no tests are active. Audit the new generation, roll back to the first compatible identifier with `scripts/stage.py --rollback <generation>`, audit it and run `scripts/airlock.py status`. Reactivate the new generation, repeat controls and leave the newest audited compatible generation active. The synthetic runtime tests in `tests/test_fortress.py` exercise corrupt, missing and incompatible manifests without corrupting installed workers. Use a disposable lab for install/failure injection, power-loss and package-state experiments. [Runtime lifecycle](ATOMIC_RUNTIME_UPDATES.md)

The test environment was Windows 11 Home Single Language x64 build 26300, 14 logical processors, Node 24.22.1, Playwright 1.66.0, system Python 3.15.1, managed Python 3.12.16, Go 1.27.5, Gitleaks 8.30.1, Presidio 2.2.366, Tesseract 5.5.4, ExifTool 13.64 and Poppler 26.11.0. [Results and source revisions](evidence/phase13/) · [Historical recipes](TESTING.md) · [Publication and redacted scans](GITHUB_WORKFLOW.md)
