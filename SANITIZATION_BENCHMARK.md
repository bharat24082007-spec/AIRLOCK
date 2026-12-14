# PURIFY benchmark · Windows x64

## Phase 8

[Archived baseline](evidence/phase8/purify7.json) and [current run](evidence/phase8/purify8.json) each preserved 258/258 originals, published 242 verified copies, refused 12 unsupported plans and cancelled four. Zero unexpected outcomes on these runs. [P7](evidence/phase8/fidelity7.json) and [P8](evidence/phase8/fidelity8.json) independent readers reopened all 242 copies with matching receipts, including 100 text files, 36 PDFs, 36 ZIPs and 30 Office documents. [Focused checks](evidence/phase8/focusFreeze.txt), [UI](evidence/phase8/purifyUI.txt) and [14 safety tests](evidence/phase8/safetyBound.txt) also passed.

An [interrupted earlier run](evidence/phase8/interrupted.json) had 90 unexpected outcomes when dependency images changed during the run. Case 156 failed and 89 later cases reported unsupported. No failed candidate was released. Stop workers before setup and rerun with a fresh output directory. In separate safety runs a verification precondition failed once and a temporary cleanup assertion was intermittent. Four of 80 interrupted trials briefly exposed a temporary directory entry that disappeared within 6 ms. None remained at 300 ms. The test now waits up to 500 ms for temporary cleanup while checking absence of the final destination immediately. It does not permit a temporary result to be published.

Verification applies to the chosen operations. This benchmark cannot establish recall on arbitrary text, images or nested content.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### PURIFY benchmark · Windows 11 x64

Phase 7 replayed the original 258 cases and added a focused fidelity suite for protected sharing. It verifies normalized geometry in a rotated two-page PDF, transparency outside the selected pixels, conservative color-profile refusal and two selected values in a ZIP with an unchanged nested archive. [Replay](evidence/phase7/baseline-purify.json) · [Focused checks](evidence/phase7/fidelity.txt) · [Reproduction](TESTING.md)

The [generator](benchmarks/purify_cases.py) creates a new folder with 258 deliberately synthetic files and ground truth. [Runner](benchmarks/purify_run.py) supplies explicit test selections through the real inspection, operation, worker, verification, publication and receipt code. It compares pre/post source hashes and exported file hashes, requires positive controls and checks selected canaries against the temporary SQLite file. The [external fidelity harness](benchmarks/fidelity.py) opens the actual exported files.

## Reproduce

Follow the [setup](README.md#install-and-launch) and [lab prerequisites](TESTING.md). Require Arial, Calibri and Consolas, ExifTool 13.64 and Poppler pdftoppm 26.11.0 on PATH for the additional checks. Only use a new test directory under your local account. The application itself does not require these command-line readers. Do not commit generated files.

```powershell
$root = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1"
$uv = "$root\bootstrap\Scripts\uv.exe"
$py = "$root\xray\Scripts\python.exe"
$lab = Join-Path $env:LOCALAPPDATA ("AIRLOCK-check-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $lab
$bench = "$lab\bench\Scripts\python.exe"
& $uv venv --python 3.12.16 --managed-python "$lab\bench"
& $uv pip install --python $bench --only-binary :all: -r benchmarks/file-requirements.txt
& $bench -I -B benchmarks/purify_cases.py "$lab\inputs"
& $bench -I -B benchmarks/file_resources.py $py "$lab\inputs" "$lab\outputs" --purify
& $bench -I -B benchmarks/fidelity.py "$lab\inputs" "$lab\outputs"
```

Check the JSON fields `unexpected` and `failures` even if an interpreter returns success. Existing destinations are refused. To reproduce the first PDF experiment, add `--blank` after a new generator directory name, and choose a fresh output directory. To reproduce overlap, run `npm.cmd run test:browser -- --measure` in another PowerShell window during the file workload. The extended test also accepts `--qualify --idle`.

## Results

The [repeat run](evidence/phase6/final.json) produced 242 verified exports, 12 unsupported outcomes and 4 cancellations. All 258 original hashes matched. There were zero unexpected statuses. The [fidelity run](evidence/phase6/fidelity.json) reopened all 242 exports and matched their receipts. No tested residual target was accepted. Negative controls include a wrong OCR rectangle and a repeated secret. This is a controlled acceptance result only.

The long repeat began after the integrity-level change and disk reopen check. During the run, additional interruption cleanup, cancellation checkpoints, UI gating and worker-response validation were tightened. The transformation algorithms stayed fixed. The [14 safety cases](evidence/phase6/safety.txt), [UI test](evidence/phase6/ui.txt) and [211-file inspection replay](evidence/phase6/recheck.json) were rerun on the tightened code. A final [20-case cross-format replay](evidence/phase6/sample.json) also completed with no unexpected outcomes. To repeat it after the commands above, run `& $py -I -B benchmarks/purify_run.py "$lab\inputs" "$lab\sample" --sample`.

## Experiments

The [first run](evidence/phase6/purify.json) exported 206 non-PDF files. The 36 PDFs had no legible text left after the selected region was removed. All 36 produced partial verification and were withheld. Their result is retained. The second run kept an unrelated footer visible in each PDF, leaving the target covered. The verifier still requires adequate OCR and explicitly withholds incomplete checks. The [final run](evidence/phase6/final.json) and [independent checks](evidence/phase6/fidelity.json) report actual outcomes.

| Group | Cases | Intended test |
| --- | ---: | --- |
| Text | 100 | Ten wrappers, three encodings, LF and CRLF, individual spans |
| Metadata | 16 | Four codecs, GPS and author tags, orientation |
| Image regions | 24 | Genuine pixel replacement and a retained line |
| PDF | 36 | Text, scanned, obscured, attachments and actions, forms and annotations, incremental revisions |
| Office | 30 | Properties across three families, Word comments, hidden sheets and slides, notes and defined names |
| ZIP | 36 | Explicit exclusions and replacements, intact nested archives |
| Refusals | 12 | Encrypted, unsupported, corrupt, alias, traversal, DTD, over-limit and binary cases |
| Cancellation | 4 | Before active transformation. Separate in-flight testing in [safety checks](evidence/phase6/safety.txt) |

The corpus is deliberately small per template and uses repeated markers. It evaluates known targets and scope boundaries. It cannot establish the rate of missed unknown secrets, semantic preservation in arbitrary Office applications or reliability on real scanned documents. Synthetic examples and the opt-in lab workflows are separate from production.
