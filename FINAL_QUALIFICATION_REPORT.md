# APEX acceptance gates

Scope is the experimental 0.16.0-dev checkpoint and controlled synthetic qualification on the development workstation. See the first-pass and retry records before combining results. [Functional evidence](FINAL_TEST_REPORT.md) · [Installer evidence](FINAL_INSTALLER_REPORT.md)

| Gate | Status | Scope |
| --- | --- | --- |
| A · Architecture and security audit | Partial | Component map, important source findings, targeted fixes and separate model review. Some lower-priority source findings and human review remain open. |
| B · Functional regression | Passed | Bounded source clipboard and file receiver, all 65 unit tests, file and VAULT corpora, installed desktop, Expo and local export. |
| C · Installed application | Passed | Tested on the workstation with a separate working directory, bundled runtime, installed Expo and stock packaged Chrome for Testing and Edge. |
| D · Installation lifecycle | Partial | Explicit upgrade, verified rollback, repair and preserve-data removal passed. Invalid digest, selection, missing dependency and locked-file refusals passed. Broader interruption and recovery remain pending. |
| E · Publisher authentication and redistribution | Pending | No authorized signing identity. Embedded native obligations and complete redistribution clearance pending. |
| F1 · Independent clean host | Pending | No authorized independent disposable Windows guest. |
| F2 · Disconnected runtime | Pending | Workstation and restricted browser traffic do not qualify offline installation and operations. |
| G · Automatic credential detection | Failed | Phase 13 found 5/22 labeled values, allowed 16/21 credential-bearing texts and fully covered 4/21 texts. |
| H1 · Windows scoped access | Passed | Seven roles met the access-only probe assertions under the documented workstation conditions. |
| H2 · Resource containment | Partial | Enforced per-job limits and cooperative admission. Shared sections, aggregate memory and CPU containment pending. |
| H3 · Package state | Pending | Independent transient package-state and retirement tests require a disposable guest. |
| I · Human validation and accessibility | Pending | Toolkit, theme and focus checks cover selected flows. Windows UI Automation details, scaling, Narrator and independent people remain separate. |
| J · Expo | Passed | Initial and exit fullscreen assertions failed on earlier attempts. The delivery retry passed all five steps, both independent output reopens, isolated restart, cancellation and the F11 exit. |
| K · GitHub publication | Passed for reviewed source | Git and the GitHub API verified the published implementation checkpoint. The experiment tag and final report commit are verified separately after this evidence is committed. [Checkpoint record](CHECKPOINT_RECONCILIATION.md) |
| L · College handoff | Passed | Architecture, limitations, installation, demonstration, viva and release records assembled with the evidence available. |

[Release decisions](FINAL_RELEASE_DECISION.md) · [Remaining qualification](REMAINING_BLOCKERS.md)
