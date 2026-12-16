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

The final fullscreen Expo pass measured initial paint at 264 ms, runtime readiness at 7,831 ms, palette opening at 71 ms and theme changes at 37–61 ms. Inspecting the synthetic image took 816 ms. PURIFY and GATEKEEPER verification including both previews took 5,759 and 6,716 ms. Their independent export checks took 1,396 and 1,340 ms. Cancelling a synthetic inspection reached a controller response in 37 ms.

In the controlled Chromium 160.0.8195.19 sample, 160 warmed allow events produced a 32 ms P99 and 160 warmed block events produced a 90 ms P99 against 150/200 ms targets. The first blocked paste after starting the test took 5,410 ms to a visible warning.

During the separate desktop/browser overlap, 100 allows and 100 blocks produced 44 ms and 99 ms P99. Both processes passed. Peak sampled test process-tree working set was 1,553.9 MiB and private memory was 1,091.9 MiB across 226 simultaneous samples. [Regression scope](UI_REGRESSION_REPORT.md)

PRISM window creation and the measured slowest workspace switch took longer than the baseline in the desktop-to-desktop run. Runtime readiness, preview behavior and memory depend on worker startup, file type and load. Higher-load aggregate resource containment and the Windows scaling matrix require additional qualification.
