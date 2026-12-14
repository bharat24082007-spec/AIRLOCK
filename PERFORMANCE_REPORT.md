# Performance report

Observed on 14 December 2026 on a 14-logical-processor Intel Core Ultra 5 225H Windows 11 workstation, approximately 15.5 GiB visible memory. The test environment and reproduction commands are in [TESTING.md](TESTING.md). Values are milliseconds, nearest-rank percentiles. Results are from real processes on a shared workstation.

## Browser decisions

| Ctrl+V through observation | n | P50 | P95 | P99 | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Allowed text appears | 100 | 19 | 23 | 23 | 24 |
| Block warning appears | 100 | 34 | 45 | 45 | 46 |

The **warm short-text median goal below 200 ms was met** for both measured paths. The first cold warning took **3,415 ms** in this run. The progress UI appears after 300 ms and permits cancellation. Blocking always precedes analysis. The [browser transcript](evidence/phase1/browser.txt) includes the 200 samples. Measurements include automation observation delay, the extension, native transport, decision and database commit. They exclude user reaction and receipt persistence. They do not measure a real ChatGPT editor.

Before modification, the [Phase 0 repeat](evidence/phase1/before.txt) measured 286 ms safe and 329 ms block medians over 15 trials each, versus the original 196 and 222 ms. Browser load and sampling differ between runs. The updated build replaces per-message startup with one reusable native port and two warm workers. It adds a significant first-use cost.

## Process measurements

| Operation | n | P50 | P95 | P99 | Peak | CPU during loop |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short benign message | 150 | 8.396 | 11.047 | 14.782 | 16.963 | 100.26% |
| Mixed credential and email including verification | 150 | 15.522 | 18.001 | 26.074 | 26.413 | 94.71% |
| 16,000-byte ordinary message | 20 | 131.141 | 172.850 | 180.624 | 180.624 | 97.26% |
| Gitleaks CLI including digest and version check | 5 | 327.360 | 367.590 | 367.590 | 367.590 | — |

[Raw measurements](evidence/phase1/performance.json) came from the [performance harness](benchmarks/performance.py). Full pipeline initialization plus the first short benign decision took 2,527.544, 2,627.571 and 2,573.352 ms across three new pipelines. The warm host handler including a SQLite commit had a 17.625 ms median in the [separate host benchmark](evidence/phase1/bench.txt). The other four lines in that script retain the earlier rule-only microbenchmarks.

Peak sampled sum of resident working sets across the Python harness and its descendants was **247.41 MiB**. The largest individual process peak was 186.79 MiB. Shared pages can be counted more than once. Samples taken after each operation can miss transient peaks. CPU is total process-tree CPU time divided by wall time during a continuous loop, with 100% equal to one logical processor. It includes sampling cost. No browser CPU, idle consumption or system-wide maximum is inferred. P99 in small runs is effectively the maximum.

Run after detector setup in PowerShell.

```powershell
& "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\runtime\Scripts\python.exe" -I -B benchmarks/performance.py
npm.cmd run bench
npm.cmd run test:browser -- --measure
```

The current scheduling strategy overlaps Gitleaks and Presidio with local rules. A bounded serial host prevents unbounded model copies, but a long paste delays queued work. The worker closes an idle port after 45 seconds, so another paste may pay the cold cost. A real 1 ms detector timeout and a cancelled cold allow were tested separately. No source cache is used to improve latency.
