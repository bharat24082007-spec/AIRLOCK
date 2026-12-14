# File X-Ray evaluation

## Phase 8

The [211-file run](evidence/phase8/inspection8.json) recorded no missed fixture expectations. All original hashes were preserved. Sampling saw zero open connections in 3,530 observations. Sampling can miss short-lived connections. [Parser checks](evidence/phase8/parserFreeze.txt) and [viewer tests](evidence/phase8/viewer.txt) passed. See [Windows launch probes](WINDOWS_SECURITY_ARCHITECTURE.md) for explicit network controls. The historical fixture generator and reproduction commands below remain applicable with current setup.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Synthetic file evaluation · Phase 5

The [generator](benchmarks/file_cases.py) creates 211 files and a sidecar manifest in a new local directory. [Scoring](benchmarks/files.py) measures expected category presence, one selected feature where labeled, explicit status guards and integrity. The [resource wrapper](benchmarks/file_resources.py) runs the actual application controller with a temporary activity database. Each case is counted once per applicable column. Benign means no text detector hits expected. Metadata review signals are allowed.

| Group | Files | Expected category found | Benign flagged | Structural hits | Complete / partial |
| --- | ---: | ---: | ---: | ---: | ---: |
| Text and source | 80 | 48/48 | 0/32 | — | 80 / 0 |
| JPEG, PNG, TIFF, WebP | 32 | 24/24 | 0/8 | 24/24 | 32 / 0 |
| PDF | 25 | 20/20 | 0/5 | 20/20 | 15 / 10 |
| Word | 10 | 8/8 | 0/2 | 10/10 | 0 / 10 |
| Excel | 10 | 8/8 | 0/2 | 10/10 | 6 / 4 |
| PowerPoint | 10 | 8/8 | 0/2 | 10/10 | 0 / 10 |
| ZIP | 24 | 18/18 | 0/6 | 24/24 | 24 / 0 |
| Guard cases | 20 | — | — | 4/4 | 3 / 5 |

[Final measurements](evidence/phase5/final.json) show **134/134** labeled category checks, **102/102** structure checks and **18/18** explicit status checks. The full distribution is 160 complete, 39 partial, 6 corrupt, 1 encrypted, 2 unsupported and 3 limit results. The two renamed files target mismatch detection. A partial status can coexist with accurate detection. No original changed. See the [integrity report](FILE_INTEGRITY_REPORT.md), [OCR comparison](OCR_ENGINE.md) and [timings](PERFORMANCE_REPORT.md).

A [separate four-PDF test](evidence/phase5/details.txt) confirmed page-one reserved-domain email findings from AIRLOCK and Presidio, plus expected forms, annotations, bookmarks, links, actions, JavaScript presence, XMP, attachments and a covered-text discrepancy across the examples. All four returned partial coverage. They are excluded from the 211-file totals.

## What the sample represents

* Sixteen text families vary wrappers, encodings, benign notes, passwords, reserved-domain email and dummy keys. Images vary font, size, background, small rotations, codec and selected synthetic GPS or comment metadata.
* PDF templates exercise ordinary text, scanned material, covered text, annotations and object structures. The Office generators vary hidden text and sheets, notes, headers, footers, properties, comments and slides. ZIP templates vary nesting, hidden configuration and benign or sensitive assignments.
* Guards include malformed signatures, broken and prohibited XML, encryption, binary and legacy families, decoding, mismatches, traversal, symlinks, compression ratio, count, depth, oversized input and unsupported nested data.
* The fixtures are repetitive synthetic regression cases. They test category presence anywhere in a file. They cannot prove recovery of every value, exact OCR, correct attribution of every occurrence or real-world precision. The independent [draft evaluation](ACCURACY_REPORT.md) measures a different question. Generated timestamps, archive bytes and font rendering can vary between machines.

## Reproduce

Complete [setup](README.md#start-file-x-ray) first. Run in PowerShell 7 with Windows Arial, Calibri and Consolas available. Use a separate benchmark environment. Never point the harness at personal data. Test dependencies require download. They remain outside the deployed runtime.

```powershell
$root = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1"
$uv = "$root\bootstrap\Scripts\uv.exe"
$py = "$root\xray\Scripts\python.exe"
$lab = Join-Path $env:LOCALAPPDATA ("AIRLOCK-eval-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $lab
$bench = "$lab\bench\Scripts\python.exe"
& $uv venv --python 3.12.16 --managed-python "$lab\bench"
& $uv pip install --python $bench --only-binary :all: -r benchmarks/file-requirements.txt
& $bench -I -B benchmarks/file_cases.py "$lab\cases"
& $bench -I -B benchmarks/file_resources.py $py "$lab\cases"
& $bench -I -B benchmarks/file_resources.py $py "$lab\cases" --connections
& $bench -I -B benchmarks/file_details.py $py
& $bench -I -B benchmarks/ocr_compare.py "$lab\cases"
```

Read `misses` even when the runner exits successfully. [Initial](evidence/phase5/files.json) and [repeat](evidence/phase5/repeat.json) runs precede the additional XML source pass. The final run includes that pass. See [tests](TESTING.md) for crash and cancellation checks.
