# Desktop performance

The managed Tk prototype created a real window in 220 ms on its corrected run. The first pipe handshake took 1,006 ms. These were separate experiments. The full Windows scenario below includes completed runtime checks and actual synthetic file and composer operations.

| Measurement | First passing Windows workflow | Latest passing workflow |
| --- | ---: | ---: |
| Window initialization | 491 ms including fixture generation | 250 ms excluding fixture generation |
| Initial controller and engine readiness after window creation | 9,559 ms | 6,941 ms |
| Synthetic PNG and blank PDF inspection batch | 2,235 ms | 1,719 ms |
| PURIFY candidate verification and previews | 6,288 ms | 5,018 ms |
| Strict GATEKEEPER candidate verification and previews | 7,017 ms | 5,211 ms |
| Warm VAULT verification after candidate creation | 51 ms | 50 ms |
| Controller restart and full health after injected failure | 9,741 ms | 7,028 ms |
| Longest observed route switch | Unmeasured in this run | 36 ms |
| Idle window and controller working sets | Unmeasured in this run | 65 MiB and 45 MiB |
| Active review window and controller working sets | Unmeasured in this run | 72 MiB and 46 MiB |
| GUI CPU time over the scenario | Unmeasured in this run | 3.14 s |

Existing local parser and PURIFY controls measured cancellation at 40.3 ms and 63.3 ms respectively. They measure worker-side tests and do not establish desktop UI cancellation latency. The Phase 11 controlled Chromium replay measured warm allow-to-field P99 at 34 ms and block-to-panel P99 at 97 ms, with 160 samples for each. The run exercised idle recovery and both results were under the corresponding 150 ms and 200 ms targets. [Browser latency methodology](PERFORMANCE_REPORT.md)

PowerShell launch smoke runs produced a visible window in 1,893 ms and 1,357 ms. The latter also observed one visible window after an additional launch. Working sets above are point-in-time samples of the GUI and controller and exclude the AppContainer worker tree. Workstation activity and Windows cache varied. There is no cache-flushed startup distribution.

The desktop test measures the actual interpreter process. A preliminary 12 MiB measurement sampled only its Windows virtual environment launcher and was discarded. The recovery test also observed the interpreter exit when its launcher was terminated. [CPython Windows virtual environment launcher](https://github.com/python/cpython/blob/main/PC/venvlauncher.c)

The historical native-lane benchmark, rerun on Phase 11, completed 40 warmed samples per lane and observed 25 overlapping samples with a concurrent file inspection. Native paste allow P99 was 14.61 ms separately and 133.72 ms during overlap. VAULT P99 was 28.43 ms separately and 111.30 ms during overlap. Peak sampled child working sets totaled 727.09 MiB. The file was partial in both the Phase 10 and Phase 11 versions of that test. This benchmark exercises native text transport and the file inspector. Combined browser/desktop P99 remains unqualified. [Desktop test method](DESKTOP_TEST_REPORT.md)
