# PRISM performance

These timings come from the native Tk application, the managed Windows controller and synthetic work on one workstation. Times are in milliseconds. Working set covers the sampled GUI and its controller. Other worker processes are outside that sample. The active sample is a point observation.

| Operation | Phase 13 baseline | Phase 14 measurement |
| --- | ---: | ---: |
| Window creation | 316 | 349 |
| Controller readiness after initial paint | 8,461 | 7,366 |
| Slowest of ten route switches | 39 | 65 |
| Inspect synthetic image and blank PDF | 1,855 | 1,656 |
| Compare zoom and Fit | — | 15 |
| Verify a PURIFY image candidate and load comparison | 5,226 | 4,649 |
| Verify a GATEKEEPER image candidate and load comparison | 5,343 | 4,683 |
| Verify VAULT selected removals | 49 | 43 |
| Idle GUI / controller working set, MiB | 62.57 / 46.41 | 66.86 / 46.16 |
| Active GUI / controller sample, MiB | 72.33 / 46.04 | 74.23 / 46.77 |

The accepted Expo retry measured initial paint at 473 ms, runtime readiness at 8,320 ms, palette opening at 22 ms and theme changes at 21–40 ms. Inspecting the synthetic image took 818 ms. PURIFY and GATEKEEPER verification including both previews took 5,752 and 5,941 ms. Their independent export checks took 1,346 and 1,227 ms. Cancelling one synthetic inspection reached a controller response in 44 ms.

In the controlled Chromium sample, 160 warmed allow events produced a 32 ms P99 and 160 warmed block events produced a 90 ms P99 against 150/200 ms targets. The first blocked paste after starting the test took 5,410 ms to a visible warning. These warmed and cold measurements have different operating conditions. [Regression scope](UI_REGRESSION_REPORT.md)

PRISM startup and the measured slowest workspace switch took longer than the baseline on this host. Runtime readiness, preview behavior and memory depend on worker startup, file type and load. Peak aggregate memory and all scaling conditions require additional qualification.
