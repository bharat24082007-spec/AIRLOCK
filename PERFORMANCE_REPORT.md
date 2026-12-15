# Phase 10 VAULT measurements

The [224-case benchmark](COMPOSER_BENCHMARK_REPORT.md) measured a cold selected verification near 5.01 s, including first local detector readiness. Warm P50/P95/P99 were 12.22/18.22/21.33 ms across successful native verification trials. These include exact edit checks, real rescans, and selected verification event commits. They exclude editing time and renderer handoff. [Benchmark](evidence/phase10/benchmark.json)

A separate [stdio concurrency probe](benchmarks/vault10_concurrency.py) exercised two warm native text connections and an actual local file inspection, with generated synthetic data. The old paste port and the new composer port used one temporary metadata database. File inspection had independent controller and storage.

|Native path|Separate P50/P95/P99 ms|Concurrent P50/P95/P99 ms|
|---|---:|---:|
|Paste scan|13.75 / 16.47 / 17.53|27.55 / 57.86 / 70.58|
|Composer scan|18.79 / 25.28 / 30.52|27.83 / 65.08 / 92.57|

Forty samples per lane in each condition. Twenty-two resource samples observed all three jobs overlapping. Sampled child tree peaked at 730.84 MiB total working sets. The long file fixture returned partial inspection. All text responses completed. These native times exclude browser routing or gesture latency and do not guarantee latency under other loads. [Concurrency evidence](evidence/phase10/concurrency.json)

The Phase 9 qualified browser archive replay measured 20/26/29 ms to insert and 37/45/97 ms to block on 160 samples each. Warm short-path targets stay at 150 ms and 200 ms P99. Cold, large, concurrent and incomplete paths need distinct reporting.

The [extension composer](evidence/phase10/composer.json) cold scan took 3.40 s from trusted click through visible completion. Eight warm scans took 52–69 ms, with P50/P95/P99 of 65/69/69 ms by nearest rank. Browser automation and rendering are included. This small sample does not bound real-world tail latency.

## Earlier measurements

# Phase 9 · measured on Windows 11 x64 build 26300

Intel Core Ultra 5 225H, 14 logical processors, Intel Arc 130T reported. No GPU used. Approximately 15.5 GiB visible RAM, 3.55 GiB free at first measurement and 295 GiB free on C. Workstation load varied. Some runs overlapped parser and browser work. Timing discontinuities during interruptions invalidate whole-session throughput estimates.

|Warm operation|n|P50 / P95 / P99 milliseconds|
|---|---:|---:|
|[Detector allow](evidence/phase9/perf.json)|150|7.78 / 18.15 / 28.72|
|Detector block and verify|150|17.25 / 42.22 / 67.26|
|Long detector path|20|212.80 / 256.91 / 296.32|
|[Trusted paste to insertion](evidence/phase9/qualified.txt)|160|25 / 31 / 40|
|Trusted paste to warning|160|41 / 50 / 100|
|[Shield short allow](evidence/phase9/shieldLast.txt)|100|37 / 44 / 46|
|Shield short block|100|35 / 44 / 47|
|Shield 15,600 character allow|20|206 / 310 / 310|

The observed short paste paths met 150/200 ms P99. Long and cold paths exceed those thresholds. Cold pipeline first allow took 5,209 / 5,065 / 5,415 ms. Sampled detector tree peak 226.54 MiB. Short allow and block consumed 89.19% and 84.23% of one logical core. [Startup breakdown](evidence/phase9/startup.json) and [IPC](evidence/phase9/ipc.json) use separate trials. Idle recovery took 5,160 ms and two forced host restarts took 5,401 and 5,412 ms. [X-Ray cancellation](evidence/phase9/parser.txt) took 73.3 ms. [PURIFY cancellation](evidence/phase9/safety.txt) took 8 ms, reinspection recovery 1,869 ms.

[MiniLM](evidence/phase9/deep.json) initialization including imports, hash checks and session creation took 2,360 ms. Centroid fitting took 4.311 s wall and 8.391 CPU seconds, about 1.95 cores. Peak process working set through fitting was 664.14 MiB. Standalone classifier plus candidates P99 was 18.96 ms. Measured serial deep hybrid P99 was 31.97 ms. A [separate sparse-only process](evidence/phase9/study2.json) peaked at 39.08 MiB through fitting and took 170 ms to fit and serialize. No browser integration of either model. Browser and lab workloads overlapped, without a controlled paired browser slowdown estimate. No claim about protected deep scan latency or cancellation.

[Controlled uploads](evidence/phase9/uploads.json) with concurrent file activity, nearest rank, 25 chooser batches and 18 releases per browser. Chrome chooser 9,042 / 10,608 / 10,673 ms and release 129 / 2,138 / 2,138 ms. Edge chooser 8,105 / 10,178 / 10,596 ms and release 126 / 2,105 / 2,105 ms. Excludes earlier unsuccessful runs.

## Historical reports

# Performance and recovery

## Phase 8 · Windows 11, 14 logical CPUs

These are workstation observations. Short paste latency starts at the trusted gesture and ends at input or visible intervention. Each warm row has 160 allow and 160 block samples in Chrome for Testing 160.0.8195.19.

|Run|Allow P50 / P95 / P99 ms|Block P50 / P95 / P99 ms|
|---|---|---|
|[P7 archive](evidence/phase8/browser7.txt)|23 / 41 / 48|41 / 97 / 114|
|[P8 during file work](evidence/phase8/browserFinal.txt)|22 / 33 / 37|39 / 49 / 99|
|[P8 final repeat](evidence/phase8/qualifiedLast.txt)|24 / 39 / 44|39 / 55 / 107|

All meet the 150/200 ms warm targets. Phase 7's published P99 was 35/99 ms. Scheduling, simultaneous file work and small tail samples varied between runs. These observations do not isolate a causal speedup. P8 restart to insertion took 6,137 and 5,735 ms under load, then 3,769 and 3,611 ms on repeat. After 85 seconds idle, recovery took 6,260 and 4,859 ms. The service worker was not observed restarting during either idle probe.

* [Pipeline](evidence/phase8/perfLatest.json) P99 over 150 short inputs was 29.135 ms benign and 58.297 ms blocked with verification. CPU was 90.86% and 90.57% of one core. Long input P99 was 306.954 ms over 20 trials. Sampled process-tree RSS peaked at 227.11 MiB. The [earlier run](evidence/phase8/perf8.json) measured 21.041/42.739 ms and 228.28 MiB before the diagnostic CLI change. The newly isolated CLI including version check took 459.43 ms median over five trials.
* [Initialization](evidence/phase8/startup8.json) took 4,676–5,282 ms to first allow over five launches. Bridge startup was 130–206 ms. spaCy import alone cost 2,900–3,307 ms. The three fresh pipeline trials on repeat ranged from 5,046 to 7,076 ms. Five browser connection-to-ready measurements ranged from 3,381 to 4,726 ms. Creating the connection alone is insufficient. Keep workers warm where possible and require a complete probe before claiming readiness.
* [First pass](evidence/phase8/alternatives.json) on 600 regression inputs gave P99 local 0.521 ms, Gitleaks 10.009 ms and Presidio 13.626 ms. Context tagging alone took 0.047 ms P99. Worker timings include transport, validation and computation. They do not isolate pure inference. The [fresh set](evidence/phase8/blind8.json) had 26 multi-value first passes at P50/P95/P99 4.933/14.414/18.435 ms. Job and token launch sampled 0–47 ms on the [substitute](evidence/phase8/budget.txt). A zero is below timer resolution.
* A separate [IPC measurement](evidence/phase8/transport8.json) used the actual Python AppContainer launcher, detector exchange method, deadline timer and an ID-only acknowledgement in a [lab child](benchmarks/transport8.py). Over 100 warm samples at each size, 64-byte payloads took 1.318/4.904/5.480 ms and 16 KiB took 1.215/5.623/8.151 ms at P50/P95/P99. This includes serialization, scheduling and pipe overhead. No model ran in this measurement. Do not subtract independently sampled percentiles to estimate inference costs.
* [File inspection](evidence/phase8/inspection8.json) took 190.656 s wall and 153.25 CPU seconds for 211 files, 326.33 MiB sampled peak. [PURIFY](evidence/phase8/purify8.json) took 1,087.906 s wall, 875.812 CPU seconds and 335.58 MiB versus 728.25 s wall for the earlier architecture. The added cost is material. [Warm host including SQLite](evidence/phase8/benchLast.txt) median/P95 was 9.389/10.338 ms versus 11.100/13.866 ms on P7.
* File processing, detector launches, protected selection and browser runs overlapped on the same workstation with distinct test profiles and databases. Multiple tabs, a closed window, late replies, queue overflow, cancellation, restarts and locked storage were also tested. This is neither a synchronized stress test of all failure modes nor continuous same-database saturation. [Transport](evidence/phase8/transportLast.txt) and [native framing](evidence/phase8/protocolLast.txt).

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Performance · 15 December 2026

## Phase 7 · Concurrent browser and file processing

The [qualified Chrome for Testing run](evidence/phase7/concurrent.txt) used version 160.0.8195.19. The Phase 6 replay progressed from 163 to 224 exported files during the test. Across 160 warm trials per path, allow P50/P95/P99 was **24/34/35 ms** and visible block was **37/48/99 ms**. The receiver saw 214 POSTs, zero blocked markers and 376 unique activity events. Both P99 values were below the text targets. This run overlapped file sanitization and shared CPU resources. It used separate activity databases.

[Phase 6 sanitization replay](evidence/phase7/baseline-purify.json) processed all 258 inputs in 748.531 measured wall seconds, with a 387.75 MiB sampled peak and 572.172 CPU seconds. [Phase 6 inspection replay](evidence/phase7/baseline-inspection.json) covered 211 files. Workstation load and initial model startup influence the results. Resource sampling can miss short peaks and count shared pages multiple times.

The upload benchmark measures chooser-to-decision and approval-to-observed-receipt time. Its final nine-file instrumented replay measured median 4 ms for snapshot and digest, 7 ms for chunk transfer and acknowledgement, and 286 ms for parsing. Policy decisions rounded to 0–1 ms. Detection ran on eight files, with a 6,147 ms median including cold starts. These small-file stages include browser work. OS picker interaction time, release under heavy same-ledger writes and isolated upload peak memory remain unmeasured. [Upload benchmark](UPLOAD_BENCHMARK_REPORT.md) · [Instrumented replay](evidence/phase7/finalReceiver.txt)

## Phase 6 · Windows 11 x64

The [258-file run](evidence/phase6/final.json) measured the real worker exchange for transformation. Verification includes a separate worker and output reinspection with detection. The timing columns exclude manual review, subsequent disk staging and the additional export-time verification. Nearest-rank tails for small samples often equal the maximum.

| Workload | n | Transform P50 / P95 / P99 ms | Verify P50 / P95 / P99 ms |
| --- | ---: | ---: | ---: |
| Text | 100 | 287 / 461 / 500 | 555 / 891 / 1041 |
| Metadata cleanup | 16 | 1221 / 1607 / 1607 | 2131 / 2572 / 2572 |
| Pixel replacement | 24 | 1292 / 1575 / 2146 | 2274 / 2639 / 2812 |
| PDF | 36 | 906 / 1266 / 1291 | 2515 / 2933 / 2949 |
| DOCX | 10 | 339 / 875 / 875 | 702 / 1328 / 1328 |
| XLSX | 10 | 208 / 346 / 346 | 495 / 786 / 786 |
| PPTX | 10 | 247 / 432 / 432 | 1100 / 1824 / 1824 |
| ZIP | 36 | 427 / 539 / 724 | 802 / 921 / 999 |

Tree sampling every 80 ms recorded 389.24 MiB peak summed RSS and 573.672 CPU seconds over 772.844 seconds, about 74.2% of one logical processor on average. Shared pages can be double-counted and brief peaks can be missed. The 4 pre-cancelled requests returned at median 12.29 ms. [In-flight cancellation](evidence/phase6/safety.txt) took 45.77 ms. The next healthy transformation including fresh inspection took 1,093.45 ms after forced worker loss. These are single recovery trials. [Parser recheck](evidence/phase6/parser.txt) measured 41.1 and 232.1 ms respectively for parser-only tests.

### Browser concurrency

* [Extended concurrent run](evidence/phase6/concurrent.txt) spanned 17 to 121 completed exports in the first workload. For 160 trials per path, allow P50/P95/P99 was 22/28/37 ms and visible block 40/47/99 ms. The receiver saw 214 POSTs and zero blocked canaries. There were 376 unique events.
* [Repeat concurrent run](evidence/phase6/warm.txt) spanned 191 to 211 completed exports, overlapping Office and ZIP operations. For 100 trials per path, allow was 26/47/54 ms and block 42/55/110 ms. The receiver saw 109 POSTs and zero blocked canaries with 218 unique events.

Both passed the warm P99 objectives of less than 150 ms allow and 200 ms block. These measurements include the extension and host. The jobs used separate fixture databases and shared machine resources. They do not stress simultaneous writes to the same ledger. Cold starts and low-memory scenarios can be slower.

## Phase 5 · Windows 11 x64 build 26300

[Final file run](evidence/phase5/final.json) measures wall time from inspection start through integrity recheck, excluding final history commit and UI updates. It includes first detector startup. Stage rows are cumulative time within each participating file, including embedded images. Nearest-rank P99 is the maximum for each small group.

| Work | n | P50 ms | P95 ms | P99 ms |
| --- | ---: | ---: | ---: | ---: |
| Small text | 80 | 226.18 | 331.83 | 5216.79 |
| PDF | 25 | 776.07 | 849.56 | 862.09 |
| Image | 32 | 480.57 | 620.58 | 775.16 |
| Metadata stage | 53 | 18.05 | 28.56 | 34.41 |
| OCR stage | 78 | 79.34 | 146.66 | 237.67 |
| DOCX | 10 | 653.77 | 708.45 | 708.45 |
| XLSX | 10 | 371.24 | 487.93 | 487.93 |
| PPTX | 10 | 947.81 | 1356.68 | 1356.68 |
| ZIP | 24 | 212.08 | 317.96 | 332.37 |

Generated inputs include text in the tens to hundreds of bytes, small PDFs up to about 14 KB, TIFFs of 712,940 bytes, Office packages around 5–38 KB and an oversized 16 MiB + 1 byte guard. Real multi-page scans and large workbooks are underrepresented.

The controller and descendants used a sampled peak of 378.69 MiB RSS and 67.891 CPU seconds over 91.312 seconds, about 74% of one logical core on average. The 80 ms sampler can miss short-lived workers and count shared pages more than once. [Cancellation and recovery](evidence/phase5/parser.txt) measured 35.5 ms from cancellation signal to return and 164.98 ms for the next healthy inspection after forced loss. These are single trials.

[Warm browser](evidence/phase5/browser.txt) n=160 each measured 21/26/30 ms to insert and 38/46/50 ms to visible block at P50/P95/P99. The initial warning took 3,909 ms. Idle recovery took 3,095 ms. The browser has its own native host and queue. File workers run below normal priority and perform short ledger transactions. A worst-case concurrent latency bound has not been established. See [submission](evidence/phase5/shield.txt), [microbenchmark](evidence/phase5/bench.txt), [OCR](OCR_ENGINE.md) and [reproduction](FILE_BENCHMARK_REPORT.md).

## Phase 4 · Windows 11 x64 build 26300

Same workstation and versions described below. Real detectors stayed mandatory. [Browser run](evidence/phase4/browser.txt) measures gesture to field or visible stop. [Submission run](evidence/phase4/shield-final.txt) measures Enter through the decision notice, including automation overhead and excluding human confirmation. Unit is milliseconds.

| Workflow | n | P50 | P95 | P99 |
| --- | ---: | ---: | ---: | ---: |
| Warm paste allow | 160 | 36 | 49 | 53 |
| Warm paste block | 160 | 44 | 108 | 114 |
| Short submission allow | 100 | 49 | 61 | 64 |
| Short submission block | 100 | 47 | 111 | 122 |
| 15,600-character submission allow | 20 | 333 | 855 | 871 |

Both short paths met the 150/200 ms targets. Long prompt native P99 was 324.18 ms. The 871 ms browser value is the maximum of twenty. [Five fresh connections](evidence/phase4/connection.txt) reached verified readiness in 3,228–3,470 ms, median 3,362. The previous 1.5 s goal remains missed. The earlier stage breakdown identifies spaCy imports as the largest component. Retain parallel startup, early warm-up and idle release. Skipping the model or trusting an unscanned cold draft would invalidate the gate.

Across 320 warm clipboard operations in 29.46 s, sampled browser RSS peaked at 846.35 MiB, host at 29.71 and detector group at 184.14. CPU time was 23.125, 6.156 and 2.938 seconds respectively (78.5%, 20.9%, 10.0% of one logical core). No sampled descendants remained after close. Real host restart took 3,431 and 3,231 ms. The 85 s idle retry took 3,387 ms. [Installed tests](evidence/phase4/installed.txt) recovered in Chrome and Edge in 4,596 and 4,321 ms for paste and 4,526 and 4,530 ms for submission including 520 ms confirmation wait. No sustained capacity claim.

[Live Chrome](evidence/phase4/live-final.txt) recorded 0.9 ms for adapter setup at document start, before editor readiness. Loopback setup measured 0.4 ms in Chrome and 0.3 in Edge. Mean [controlled selector discovery](evidence/phase4/adapters.txt) over 100 calls was 0.026 ms ChatGPT, 0.011 Gemini, 0.009 Claude and 0.008 Gmail. These tiny static documents exclude page loading and third-party rendering. Uncontrolled background load, concurrent verification work and OS scheduling affect timings.

## Phase 3 · Warm targets met, cold target missed

Windows 11 x64 build 26300, Core Ultra 5 225H, 14 logical processors, about 15.5 GiB visible RAM. CPython 3.15.1 host, detector runtime 3.12.16, Node 24.22.1 and Playwright 1.66.0 with sandboxed Chrome for Testing 160.0.8195.19. [Reproduction](TESTING.md). All samples use real detectors. No clock locking or OS cache flush. Other local jobs, including browser checks, overlapped portions of the profiling runs. Do not interpret small changes as a causal speedup.

| Browser observation, ms | Phase 2 fresh baseline | Phase 3 |
| --- | ---: | ---: |
| [Allow](evidence/phase3/baseline-browser.txt) P50 / P95 / P99, n=160 | 28 / 42 / 45 | [26 / 39 / 44](evidence/phase3/browser.txt) |
| Block P50 / P95 / P99, n=160 | 40 / 55 / 109 | 37 / 50 / 117 |
| Cold connection through verified health, median n=5 | [3,619](evidence/phase3/baseline-connect.txt) | [3,366](evidence/phase3/connection.txt) |

The controlled warm P99s met 150 and 200 ms budgets. The block tail rose by 8 ms versus the fresh baseline. Phase 3 first warning took 3,895 ms. Native readiness ranged 3,292–4,584 ms with P95 and P99 both the maximum on only five trials. Initial connect through history took 248–309 ms, median 261. The three real matching engines and verification rescan ran before Ready. The separate initial paste timing includes UI, scheduling and possible prewarm.

[Five cold stage traces](evidence/phase3/startup.json) give median 41 ms for a blank Python launch and exit, 137 ms with host imports, 5.27 ms for an empty SQLite store, 0.244 ms for configuration, 110 ms for the Go bridge and 2,867 ms for Presidio startup. Within that last measurement spaCy import took 1,861 ms, model loading 257 ms and remaining Presidio setup 562 ms. Timings overlap. Compare the [archived baseline stages](evidence/phase3/baseline-startup.json). The 1.5 s goal is already below every observed spaCy import. Existing staged initialization, parallel workers, bounded reuse, exclusion of unused model components and early site warm-up remain. New structural hints have parse limits. Keeping processes resident indefinitely would extend memory and privacy exposure. We did not remove required checks to reach the target.

[Isolated runtime](evidence/phase3/performance.json) short-text P99 was 12.834 ms on benign scans and 25.034 ms with block and rescan. CPU was 98.02% and 101.51% of one logical core in those tight loops. Near-limit P99 reached 208.076 ms on 20 trials. Maximum sampled tree RSS was 240.49 MiB. See also the [baseline runtime](evidence/phase3/baseline-performance.json) and [warm transaction microbenchmark](evidence/phase3/bench.txt).

In the [browser endurance run](evidence/phase3/browser.txt) over 320 warm operations in 22.97 s, browser, host and detector groups accumulated 18.094, 4.594 and 2.391 CPU seconds respectively. Browser RSS grew from 748.68 to 866.50 MiB, host from 29.34 to 29.58 and detector group from 183.17 to 184.45. The final samples were the largest at the five checkpoints. No matching descendants were sampled after close. This short run with a fixture retaining event observations cannot rule out longer-term leaks.

## Archived Phase 2 analysis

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
