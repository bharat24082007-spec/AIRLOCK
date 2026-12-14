# Controlled upload benchmark · Phase 7

The installed Chrome and Edge suite uses disposable profiles, real extension-owned file selection, the registered native scanner, PURIFY and an independent loopback receiver. The test exercises the native HTML chooser through Playwright's file chooser interception with generated files. It also uses direct website attachment and multipart controls. No controlled test sends to another machine.

## Results

Installed Chrome 158.0.8127.109 and Edge 159.0.4402.55 each inspected 127 files and released 50 approved files in 18 independently received requests. Together they inspected **254 files** and delivered **100 approved files** in **36 protected requests**. Two of the approved files were verified PURIFY PNGs. The benchmark withheld 63 files or oversized selections per browser and counted seven cancellation or invalidation scenarios per browser. These counts include different boundaries and cannot be summed into a single file denominator.

All 36 protected requests matched the selected membership and hashes. Zero contained the cleartext blocked marker. No unexpected duplicate requests were observed. Eight direct-path controls reached the receiver with the planted marker, four per browser. The direct controls establish early exposure and are excluded from the protected result. Profile history and live guest findings are outside this denominator. [Run transcripts](evidence/phase7/uploads.txt)

| Path | Chrome P50 / P95 / P99 | Edge P50 / P95 / P99 |
| --- | --- | --- |
| Chooser through decision, 25 batches each | 8016 / 10098 / 10531 ms | 9095 / 12164 / 12647 ms |
| Approval click through observed receiver request, 18 each | 143 / 4853 / 4853 ms | 137 / 235 / 235 ms |

The largest batch contained 713,224 bytes. The installed-browser cohort preceded the final replay and commit checks. The final build reran receiver, restart and identity controls with the tightened protocol. Chrome overlapped the qualified paste workload and Phase 6 file processing during part of the run. Tails reflect workstation load and small samples. No separate user selection timing or peak memory was sampled during these cohorts.

[Final Chrome for Testing smoke](evidence/phase7/finalReceiver.txt) exercised the hardened commit path and a disk change after selection. The receiver obtained the original approved snapshot hash. The independently generated sanitized reference and the received 8,875-byte PNG had the same SHA-256. The selected original had a different digest. [Sanitized receipt and restart evidence](evidence/phase7/finalReceiver.txt) · [ExifTool comparison](evidence/phase7/image-reference.txt)

## Reproduce

Run [setup](TESTING.md) first. In PowerShell, use a new lab directory and the separate [Phase 5 fixture generator](FILE_BENCHMARK_REPORT.md) with its benchmark Python. The same synthetic corpus supplies the varied negative cases.

```powershell
$root = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1"
$py = "$root\xray\Scripts\python.exe"
$uv = "$root\bootstrap\Scripts\uv.exe"
$lab = Join-Path $env:LOCALAPPDATA ("AIRLOCK-upload-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $lab
$bench = "$lab\bench\Scripts\python.exe"
& $uv venv --python 3.12.16 --managed-python "$lab\bench"
& $uv pip install --python $bench --only-binary :all: -r benchmarks/file-requirements.txt
& $bench -I -B benchmarks/file_cases.py "$lab\corpus"
& $py -I -B benchmarks/upload_fixtures.py "$lab\image"
$env:AIRLOCK_UPLOAD_FIXTURES = "$lab\image"
$env:AIRLOCK_UPLOAD_CORPUS = "$lab\corpus"
$env:AIRLOCK_UPLOAD_BATCHES = "20"
node tests/installed.mjs --uploads --windows-dialog --edge-dialog
```

The 20 batch repetitions per browser vary one held image, PDF, ZIP, Word or encrypted case and two other held inputs. Three benign files are eligible per batch. Every fifth batch is cancelled. The suite also uses an explicit same-name different-hash case, a verified EXIF cleanup, a replacement input, navigation, oversized selection and native host termination. Some shapes and benign carriers repeat. This estimates controlled regression behavior, rather than statistical real-world protection.

[Receiver tests](UPLOAD_RECEIVER_EVIDENCE.md) distinguish proof at the lab endpoint from the adapter's release state. Exact digests capture copied bytes even when a JPEG, PDF, Office or ZIP container compresses a planted marker. The marker counter covers the named cleartext marker. Stored evidence contains only generated identities, sizes and status summaries. Direct-path control uploads are counted separately from protected attempts.

[Initial Edge smoke](evidence/phase7/upload-smoke.txt) validated the same-name and sanitized receiver cases. An initial scripted change could not satisfy the picker gesture and produced a timeout, which is retained in [pending evidence](evidence/phase7/upload-pending.txt). The harness uses a trusted click and Playwright's browser chooser interception. An optional direct Windows Open-dialog automation attempt did not find the expected control. The ordinary HTML chooser remained available. [Native-dialog attempt](evidence/phase7/native-chooser-pending.txt) Do not infer a native drop or screenshot paste qualification from the scripted direct-path controls.
