# APEX workstation performance

Measurements come from bounded synthetic workload tests on the connected development workstation. They describe those runs and the tested entry points. Warm browser results below are from the controlled source fixture. Packaged browser timings have separate scope.

| Operation | Scope and observation |
| --- | --- |
| Phase 15 baseline install | 77.43 s on the same workstation with the prior package. |
| APEX upgrade | 77.36 s on the first exercised APEX candidate. |
| APEX installer and rollback | The maintenance candidate upgraded in 73.22 s. Verified rollback took 29.36 s. The final delivery Setup is 123,128,820 bytes after pruning build-only files. |
| Delivery installation | 100.78 s on the workstation. Selected installed release 731,797,715 bytes, including worker images. |
| APEX maintenance | 48.50 s repair. 33.67 s preserve-data uninstall after the intentional lock was released. |
| Actual installed launcher | 1.65 s to the maintenance candidate's identified private Tk window and 1.75 s for the delivery package. |
| Installed desktop harness | 7.91 s controller readiness. GUI and controller idle working-set samples 65.05 and 48.03 MiB. Active samples 73.70 and 48.89 MiB. |
| Installed image and PDF inspection | 1.82 s in the desktop harness. The 211-case X-RAY process completed in 119.79 s. |
| Installed desktop verification | 5.21 s PURIFY, 5.79 s GATEKEEPER, 111.71 ms VAULT and 7.54 s controller recovery. |
| Controlled clipboard | Warm allow P99 31 ms and warm block P99 49 ms over 160 of each. The first cold block took 5.48 s. Two real native host restarts returned to an inserted receipt in approximately 4.80 and 4.57 s. |
| Delivery Chrome for Testing and Edge | First safe insert 5.27 and 5.15 s. Single warm blocks 32 and 36 ms. Post-reopen safe insert 4.73 and 5.45 s. These are individual samples. |
| Maintenance-candidate Expo | 7.58 s to readiness, 639.5 ms inspect, 4.80 and 5.30 s verify PURIFY and GATEKEEPER, 1.18 and 1.17 s independently reopen the two exports, 48.14 ms cancellation. |
| Delivery Expo and removal | 6.73 s to readiness, 666.82 ms inspect, 4.93 and 5.34 s verify, 1.22 and 1.17 s reopen, 84.79 ms cancellation, and 8.26 s for the delivery preserve-data uninstall. |
| Installed OCR | 78 samples in the file corpus, P50 73.35 ms and P99 157.03 ms. |
| Installed bulk sanitization | 258 scenarios in 799.48 s, with 242 independent output reopens in 13.05 s. |

Cold initialization includes Presidio and spaCy startup and worker validation. The desktop samples exclude worker peaks and do not establish aggregate process memory containment. [Historical performance](DESKTOP_PERFORMANCE_REPORT.md) · [Qualification](FINAL_QUALIFICATION_REPORT.md)
