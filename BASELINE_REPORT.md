# Phase 3 baseline · 14 December 2026

The initial working tree was clean on main at `c6d8416729b71e17c6fae07049f4fbb5552efd5b`, identical to `airlock-phase-2`. Before implementation, fresh archive exports of `airlock-phase-1` and `airlock-phase-2` ran in separate LocalAppData directories. The original corpus, evaluator outputs and tags were left intact. See [commands](TESTING.md).

| Check | Observation |
| --- | --- |
| [Build, tests, status and benchmarks](evidence/phase3/baseline.txt) | 26 Python tests, including inherited suites, plus worker transport tests passed. The original 1,400 development and 840 held cases reproduced the committed JSON for both historical engines. Both original 285-case challenge outputs matched. |
| [Browser regression](evidence/phase3/baseline-browser.txt) | 373 unique events and 209 local requests. Zero blocked canaries. Warm P50/P95/P99 was 28/42/45 ms to allowed input and 40/55/109 ms to blocked UI, 160 each. This baseline omitted the optional idle paste. |
| [Installed browsers](evidence/phase3/baseline-installed.txt) | Chrome 158.0.8127.109 and Edge 159.0.4402.55 each inserted the benign control, blocked keyboard and native menu content and exposed zero paste events to the fixture listener. |
| [Native readiness](evidence/phase3/baseline-connect.txt) | Five new ports, median 3,619 ms, zero diagnostic events. Restart via worker manager passed. [Startup stages](evidence/phase3/baseline-startup.json) and [isolated harness](evidence/phase3/baseline-performance.json) use separate samples. |

Runtime versions were AIRLOCK 0.2.0-dev, Gitleaks 8.30.1, Presidio Analyzer 2.2.366, spaCy 3.8.21 and en_core_web_sm 3.8.0. The baseline confirmed three free-form password misses and 42 credential false positives. The [rule-level diagnosis](DETECTION_FAILURE_ANALYSIS.md) and [historical security review](SECURITY.md) informed this iteration. Earlier Go dependency patches, the public manifest ID key, synthetic PEM finding, private-folder requirement and four process-launch warnings remain in scope.
