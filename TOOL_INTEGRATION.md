# Tool integration

## Runtime checks in 0.4.0-dev

The popup and activity view check the native manifest and per-user registration, detect a fixed synthetic probe with all three engines and verify a clean replacement. No probe enters history. Health includes engine, model and policy details. The local CLI runs separately and cannot verify a browser listener. The NLP worker reports stage durations and loads the English pipeline with unused parser and NER components excluded. See [startup results](PERFORMANCE_REPORT.md) and [wire protocol](NATIVE_PROTOCOL.md).

## Install and inspect

Run [the setup script](scripts/setup.ps1) in PowerShell on Windows x64 before host installation. The script uses a dedicated `%LOCALAPPDATA%\AIRLOCK-Tools-v1` directory. It checks pinned model and compiler downloads, installs an isolated hash-locked Python runtime and compiles both Go executables. Module integrity is checked against [go.sum](native/go.sum). The native host checks pinned executable digests, versions and worker handshakes. Compiler, source, flags or dependency changes require a reviewed digest update. Do not work around an unexpected mismatch.

```powershell
.\scripts\setup.ps1
python -I -B scripts/airlock.py status
'An ordinary local note' | python -I -B scripts/airlock.py scan
'An ordinary local note' | python -I -B scripts/airlock.py gitleaks
```

The CLI reads UTF-8 stdin only. Do not type real secrets into shell arguments or history. For actual content use an authorized browser paste or a private stdin stream. Output excludes values and candidates. A scan prints transient offsets, finding metadata, policy and verification status. Treat redirected metadata carefully.

**Status** starts a real process, validates configuration, probes every required detector and separately runs the Gitleaks CLI. [Example from this machine](evidence/phase1/status.json). It reports initialization duration, actual version, model handshake, result, execution time, availability and cumulative failures for that process. After a mask is offered, the last detector result can be the candidate rescan. The status CLI checks a new local pipeline. It does not attest that a specific browser tab is protected. Browser decisions and failures are recorded separately by the host.

## Gitleaks

The [upstream v8.30.1 module](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) is pinned by [go.mod](native/go.mod). The upstream command is built with patched dependencies as `gitleaks-cli.exe`. Version output alone is insufficient. SHA-256 validation precedes a version probe and real `stdin` invocation. The adapter uses a fixed argument array, no shell, explicit working directory, restricted environment, full report redaction, JSON stdout, no stderr capture and exit code 23 for findings. Status distinguishes clean, findings, timeout and execution or integrity failure. Only validated rule IDs and mapped categories leave the adapter.

The real-time path uses [DetectString](https://pkg.go.dev/github.com/zricethezav/gitleaks/v8/detect) inside [the persistent bridge](native/main.go). This avoids repeated CLI startup. The private worker consumes one bounded JSON string per stdin line. It verifies the actual module version using Go build information. Only rule IDs and Unicode offsets return to Python. Repeated copies of a detected value are all protected, even outside their original context. An unmappable value or excessive hit count fails the worker. No archive, repository or external credential service is scanned.

## Presidio and local NLP

[Presidio Analyzer](https://presidio.dataprivacystack.org/analyzer/) 2.2.366 runs inside a separate CPython 3.12.16 environment. [spaCy](https://spacy.io/models/en) 3.8.21 directly loads the installed en_core_web_sm 3.8.0 model. The English lemmatizer provides context enhancement. Parser and general named entities are disabled. The registry includes country-aware and application-specific recognizers. See [detector registry](DETECTOR_REGISTRY.md).

No model download branch is used at scan time. A Python audit hook rejects network resolution, connection, datagram and subprocess events in the analysis worker after imports. This is defense in depth within a trusted local process, not OS sandboxing. The email recognizer is local and does not consult a suffix server. [Memory zones](https://spacy.io/usage/memory-management) scope transient NLP objects to one request. Logging is disabled in the worker. No raw draft cache is maintained.

## Deadlines and recovery

Each worker has a 16 s startup read deadline, followed by a configurable request deadline, 1,800 ms by default. Expiry kills the offending worker. The current operation stops as UNABLE_TO_VERIFY. A later request can start a fresh worker. The extension disconnects a non-responsive port after 28 s. Its content-side guard expires after 30 s. An idle connection closes after 45 s. A failed host cannot write a database row. Older tabs must be refreshed when the extension changes.

## detect-secrets

[detect-secrets](https://github.com/Yelp/detect-secrets) 1.5.0 ran only in the independent [diff baseline](benchmarks/baseline_ds.py). It detected 114 out of 240 held-out credential-bearing cases and added zero unique positive cases. No production dependency was justified by this corpus. No provider checks were used. See [accuracy](ACCURACY_REPORT.md) and [security findings](SECURITY.md).
