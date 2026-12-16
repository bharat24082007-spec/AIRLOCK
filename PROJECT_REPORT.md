# AIRLOCK college project report

AIRLOCK is an experimental local-first privacy inspection, targeted sanitization and controlled-sharing toolkit with best-effort automatic DLP detection.

## Problem and objectives

Users can see a document's rendered page and a text editor's visible value. They have less visibility into metadata, hidden document representations, the exact bytes selected for sharing and the limits of automatic detection. Clipboard warnings can help with recognizable credentials. Manual file cleanup and isolated scans address other parts of the problem. AIRLOCK brings those operations into one local review workflow and records the points that were actually verified.

The engineering objectives are to inspect before sharing, keep originals and drafts under the selected operation's control, verify designated removals independently, require a separate output decision and report incomplete work accurately. The research objective is to measure automatic detection independently of user-designated matching or successful transformations.

## Architecture and data flow

```mermaid
flowchart LR
    Editor[Supported browser editor] -->|Trusted paste stopped synchronously| Extension[Manifest V3 extension]
    Extension -->|Local v2 Native Messaging| Host[Clipboard host]
    Host --> Detect[Context rules, Gitleaks and Presidio]
    Host --> Ledger[Local SQLite activity]
    Host -->|Decision and optional verified replacement| Extension
    Selected[Local file or draft] --> Desktop[Tk desktop]
    Desktop -->|Fixed private stdio requests| Controller[Desktop controller]
    Controller -->|Bounded input and candidate bytes| Workers[AppContainer parser, builder and verifier]
    Workers -->|Findings or independent verification result| Controller
    Controller -->|Exact approved copy| Export[Exclusive local save]
    Controller --> Ledger
    Expo[Expo Mode] -->|Fixed synthetic inputs| Demo[Separate controller and ledger]
```

```mermaid
flowchart TD
    Source[Snapshot the selected original and current policy] --> Report[Inspect bounded representations]
    Report --> Decision[User approves selected transformation]
    Decision --> Build[Build a candidate in memory]
    Build --> Verify[Independent replay, parser or rescan]
    Verify -->|Failed, incomplete or cancelled| Refuse[Keep the original and refuse release]
    Verify -->|Required checks pass| Approval[Show exact review and request output approval]
    Approval -->|Changed input or stale choice| Refuse
    Approval -->|Current single-use decision| Publish[Reopen and publish to a new local path]
```

The controller uses bounded JSON frames over inherited handles. The browser keeps clipboard and file traffic in separate Native Messaging lanes. The desktop keeps document bytes and drafts in operation memory. File worker jobs do not receive output paths. The local publisher verifies the staged bytes again and requests an exclusive Windows rename. The destination can read a copy after explicit export or clipboard handoff. Windows, a same-user process and another application remain outside that confidentiality boundary. [Desktop IPC](DESKTOP_IPC.md) · [Threat model](THREAT_MODEL.md)

## Stack and module behavior

| Module | Implementation and observable result |
| --- | --- |
| Browser clipboard | TypeScript, Manifest V3, trusted paste interception, local reachability and decision checks. Eligible edits are confirmed in the same field and logged as fixed outcomes. |
| Detectors | Python contextual rules and deterministic validators, Go-compiled Gitleaks and Presidio with spaCy's English model. The private worker generation verifies expected dependencies. |
| X-RAY | Pillow, Tesseract, pikepdf, PDFium and bounded Office and archive handling. Returns masked findings, coverage and explicit incomplete states. |
| PURIFY | Selective transformation, separated parser and verifier roles, and exclusive publication of verified copies. Original file identity is rechecked. |
| VAULT | Local text composition plus user-designated values, exact-range selection, full-mask replay, a complete rescan and explicit copy or save. |
| GATEKEEPER | Exact-byte approval binds the candidate and policy. Packaged manual export stops at the local copy. A separately controlled browser fixture measures attachment and receipt. |
| RADAR, POLICY, LAB and CONTROL | SQLite stage history, local policy, historical benchmark results and component readiness and limits. |
| Expo Mode | Five real synthetic demonstrations, a dedicated controller and ledger, two-stage file approval, and verification on disk. |
| Installer | Per-user Inno Setup package, C# launcher, bundled CPython and hash-locked runtime inputs, with compatible retained release and readiness checks. |

## Results, evidence and limitations

APEX independently reproduced 211 installed X-RAY cases, 258 PURIFY cases and 242 reopened verified exports. Its Phase 15 baseline replay exercised 224 VAULT cases. In 64 of 96 eligible edits a deliberately undesignated value remained. Phase 13 automatically matched 5/22 labeled credential values, allowed 16/21 credential-bearing texts and covered every label in 4/21 texts. These measure three different outcomes. [APEX test results](FINAL_TEST_REPORT.md) · [Phase 13 results](PROVING_GROUND.md)

APEX measurements, screenshots and qualification dispositions are linked from the final test and performance reports. The controlled receiver establishes evidence only for tested requests and adapters. The prototype does not establish universal sensitive-content removal, publisher authentication, hard aggregate isolation or deployment on untested applications. [Final tests](FINAL_TEST_REPORT.md) · [Performance](FINAL_PERFORMANCE_REPORT.md) · [Limitations](LIMITATIONS.md)

![Installed APEX Overview after successful local readiness checks](evidence/phase16/overview.png)

![Installed APEX Expo comparing the synthetic input with the independently verified PURIFY candidate](evidence/phase16/expo-purify.png)

## Installation, demonstration and future research

Use the verified local package and synthetic Expo fixtures on a compatible Windows workstation. The public repository documents source and history. Local qualification executables are unsigned and their distribution stays restricted. Possible follow-on research includes independent credential labeling, Windows isolation and accessibility, provenance completion and authorized qualification of specific browser adapters. [Installation guide](INSTALLATION_GUIDE.md) · [Five-step demonstration](EXPO_DEMONSTRATION_SCRIPT.md) · [Viva and presentation](VIVA_PREPARATION.md) · [Public source](https://github.com/bharat24082007-spec/AIRLOCK)
