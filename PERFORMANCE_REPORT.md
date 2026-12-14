# Performance · 14 December 2026

**Warm short paste target met in this run. Cold readiness target missed.** P99 was 51 ms for allowed insertion and 112 ms to a visible block. A real cold native connection including a positive multi-engine probe and clean rescan took a median 3,604 ms. A site visit starts the probe before a paste where possible. This can hide startup time for a later interaction. It does not shorten the required cold work.

## Browser observations

| Run | Samples per path | Allow P50 / P95 / P99 ms | Block P50 / P95 / P99 ms |
| --- | ---: | --- | --- |
| [Phase 1 published](evidence/phase1/browser.txt) | 100 | 19 / 23 / 23 | 34 / 45 / 45 |
| [Phase 1 rerun](evidence/phase2/airlock-phase-1.txt) | 100 | 29 / 44 / 45 | 41 / 50 / 106 |
| [Phase 2 first endurance](evidence/phase2/endurance-first.txt) | 160 | 24 / 39 / 47 | 41 / 52 / 112 |
| [Phase 2 repeat](evidence/phase2/browser.txt) | 160 | 29 / 47 / 51 | 44 / 93 / 112 |

The last run had maximum 52 and 168 ms respectively. The first had one 321 ms blocked observation. Under 200 ms at P99 is not an upper bound. The separate first-warning observations were 3,895 ms for the Phase 1 rerun and 6,458 and 3,415 ms for the two Phase 2 runs. Browser activity overlapped other qualification work in the first endurance run. Warm P95 and P99 regressed relative to the Phase 1 rerun. The larger fixture and extra status writes merit profiling. The evidence cannot isolate a cause.

Playwright starts the clock after clipboard write, immediately before Ctrl+V. Allow waits for the value or next input and checks the field. Block waits for a visible warning. Both include browser and automation scheduling. Cancellation and the receipt wait are outside the timed interval. Samples alternate. Nearest rank uses ceil(p × n). The warm run follows correctness tests, restarts and an idle interval with a separate recovery paste. [Hardware, versions and exact commands](TESTING.md) apply. No CPU pinning, OS cache flush, load control or paired randomization.

### Phase 0 discrepancy

| Same original implementation | n per path | Allow median | Block median |
| --- | ---: | ---: | ---: |
| [First Phase 0 record](evidence/browser.txt) | 15 | 196 ms | 222 ms |
| [Phase 1 baseline](evidence/phase1/before.txt) | 15 | 286 ms | 329 ms |
| [Phase 2 fresh tag export](evidence/phase2/airlock-phase-0.txt) | 15 | 282 ms | 318 ms |

The discrepancy is real. The latest repeat was close to the second run. The three traces include clustered observations around 200 and 320 ms and block maxima of 341, 840 and 838 ms. In Phase 0 each request launches a host and imports Python modules. A paste also leads to a receipt. The Phase 0 in-process warm host median was only 2.28 ms on the repeat. The browser run includes launch, message delivery and locator observation. Changes in scheduling, process startup, filesystem caching and competing load can move the median of just 15 samples. Historical load and process timing were not recorded at each event. No single cause or isolated speedup can be inferred. The Phase 0 matcher is much simpler. Later builds keep a heavier process tree alive and use different test flows.

## Cold decomposition

[Five instrumented runs](evidence/phase2/startup.json) on the system interpreter, in ms. Ranges show observed minima and maxima. Separate launches include shutdown. Nested or concurrent timings cannot be added.

| Measurement | Median | Range |
| --- | ---: | ---: |
| Python blank process, isolated without site | 41 | 34–71 |
| Python plus host imports and exit | 151 | 108–260 |
| Create empty SQLite tables and read history | 8.78 | 6.56–11.17 |
| Read and validate policy | 0.33 | 0.26–0.54 |
| Construct pipeline before starting workers | 0.25 | 0.23–2.71 |
| Gitleaks bridge startup | 135 | 94–180 |
| Presidio child launch through handshake | 3,084 | 2,979–3,357 |
| spaCy import inside child | 1,991 | 1,893–2,207 |
| Model load | 267 | 225–296 |
| Other Presidio imports and setup | 605 | 543–669 |
| First allow from constructed pipeline | 3,091 | 2,987–3,367 |

A [separate browser probe](evidence/phase2/connection.txt) connected five fresh native hosts. Connection through the first history response took 299–460 ms, median 310. This includes launch, IPC and storage. The following diagnostic took 3,175–3,516 ms. Full readiness was 3,486–3,884 ms, median 3,604 and P95/P99 3,884, both the maximum with n=5. All probes passed and created zero events. A [second series](evidence/phase2/worker-stop.txt) ranged from 3,118 to 3,842 ms.

The engine now excludes unused parser and NER components at model load. Existing token, tag, lemma, context and pattern checks remain on the real path. spaCy import alone exceeded the 1.5 s budget in all five samples. Keeping workers resident across browser use would cost memory and expand their lifetime. This build retains the 45-second idle disconnect. No detector is skipped to meet a timing goal.

## Warm engine and resources

The [runtime harness](evidence/phase2/performance.json) used CPython 3.12.16. Its three cold trials were 3,286, 3,377 and 3,137 ms compared with 2,918, 2,858 and 2,825 ms in the archived Phase 1 rerun. Short warm P50/P95/P99 were 6.249/10.601/13.155 ms for an allow and 18.524/25.592/28.978 ms for a block plus verification, n=150 each. The near-limit input reached 167.832/209.754/212.892 ms, n=20. Peak sampled tree RSS was 240.57 MiB. Loop CPU use was 93.57%, 95.11% and 99.14% of one logical CPU, respectively. The [separate browser resources](RELIABILITY_REPORT.md) use a different process set. The [legacy microbenchmark](evidence/phase2/bench.txt) includes 100 warm host transactions and a 21.001 ms median.
