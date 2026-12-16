# Phase 11 desktop qualification

Windows 11 x64 build 26300, CPython 3.12.16 in the managed runtime, Tk 8.6.15 and desktop version 0.11.0-dev. All fixtures and GUI captures are synthetic. The GUI test invokes the real Windows widgets and controller. The test entry point supplies a temporary ledger and substitutes affirmative human decisions and save destinations. Receiver delivery follows the independent browser tests.

```powershell
$py = "$env:LOCALAPPDATA\AIRLOCK-Tools-v1\xray\Scripts\python.exe"
& $py -I -B tests/desktop_ipc.py
& $py -I -B tests/desktop_e2e.py .local/control11/screenshots
```

| Windows workflow | Recorded evidence |
| --- | --- |
| Startup and routing | Visible window via the documented launch script, controller handshake, positive engine control, four checked file role launches, empty activity history and all ten routes. |
| X-RAY | Complete PNG inspection with structural metadata. Blank synthetic PDF was recognized and reported partial. Both original identities verified. |
| PURIFY | Source and candidate previews, verified metadata removal, exclusive new file publication, independent disk reopen and receipt export. |
| GATEKEEPER | Separate strict policy review on a verified candidate. Exact output identity and manual export to a new name. |
| VAULT | Multiple exact matches, edited-draft approval invalidation, independent verification, audited copy, injected clipboard failure, reviewed file save and a private receipt. |
| RADAR and POLICY | Real SQLite event filter, confirmed shared retention and validated policy update. |
| LAB and CONTROL | Actual selected-removal control, local test instructions, owned-backend recovery after deliberate failure and scrubbed diagnostics export. |
| IPC and lifecycle | Wrong version, oversized, duplicate, truncated, nonfinite, unknown and replayed requests refused. Protected path refusal, cancellation, policy drift, failed verified save, one-use approval and SQLite contention exercised. Missing backend, a synthetic historical database copy, shutdown during inspection and clean restart exercised. Two launcher invocations produced one visible application window. |

The initial Windows E2E run reached file inspection and exposed a local argument collision in the PURIFY proxy. The next attempt reached verified PURIFY preview and exposed an invalid HWND in the screenshot harness. Both defects were corrected. A later run caught a ledger key collision and refused a manual export after desktop sharing activity was added. Sharing stages gained separate opaque IDs. The corrected runs passed the listed Windows workflows. Review [security findings](SECURITY_REVIEW.md) and [performance measurements](DESKTOP_PERFORMANCE_REPORT.md).

Synthetic workflow captures from the passing Windows application. [X-Ray metadata](evidence/phase11/xray.png) · [PURIFY preview](evidence/phase11/purify.png) · [VAULT review](evidence/phase11/vault.png)

## Regression record

* Phase 10 baseline and Phase 11 each passed 60 unit tests, the ordinary Chromium receiver run with 19 event IDs and nine receiver POSTs, and the native protocol checks. The qualified Phase 11 Chromium run recorded 377 unique events and 214 receiver POSTs with zero blocked canaries in tested requests or storage. Browser VAULT passed local copy, export failure, policy-change and no composer-HTTP checks in both runs.
* The Phase 10 VAULT benchmark reproduced 224 cases with 96 eligible edits, 128 correct refusals, and 256 unauthorized retry refusals. The unit suite includes all 11 historical residual-secret cases.
* Current core file checks passed 14 parser, 14 PURIFY and 10 GATEKEEPER cases. Existing X-Ray and PURIFY GUI harnesses and installed image inventory checks passed.
* The 211-file X-Ray run with absolute fixture paths produced zero misses. A first command used a relative path and was refused by the fixed-volume file interface. Its benchmark assertion failed and its results were discarded.
* PURIFY inspected 258 synthetic cases in two first-pass batches of 129 with zero unexpected outcomes. The independently joined output had 242 matching disk-reopened receipts and no reported fidelity failures.
* Chrome passed 127 controlled file inspections, 50 approved deliveries, 18 protected receiver requests and zero cleartext canaries in those requests. The initial Edge run recorded 73 inspections and reached ten attachment-release stages before a 15-second release-state timeout. An Edge-only retry recorded 19 inspections and reached three attachment-release stages before an expected selection checkbox timed out. Each Edge run independently received the verified synthetic PNG. The third Edge attempt passed 127 inspections, 50 approved deliveries and 18 protected requests without a cleartext canary. The first two Edge outcomes remain unresolved as reliability observations. The final Chrome and Edge passes independently establish scope for 254 inspections, 100 approved deliveries, 36 protected receiver requests and eight direct-path controls.
* Controlled AppContainer access checks reproduced all seven positive dependency controls and denied the seven tested operations in each role. Existing shared memory and package state results remain release blockers.

### Prior transient outcomes

Phase 10's archived Phase 9 X-Ray replay reported two incomplete detector outcomes in cases 0 and 1. Both were benign UTF-8 cases and neither proved a category miss. No raw detector stage code identified the specific source of the incomplete result. The complete retry reported zero misses.

In the archived PURIFY first pass, cases 0 and 1 had incomplete sources, 38 and 176 were reported as unsupported and 62 failed before export. There were 237 reopened first-pass exports. The five targeted retries verified, bringing the joined disk evidence to 242. The first run overlapped setup and other acceptance activity. The causes of those five failures remain unproven. [Preserved Phase 10 evidence](evidence/phase10/README.md)

### Remaining qualification

Physical Explorer drag and drop, Narrator behavior, physical native picker gestures and ongoing Chrome/Edge connectivity remain unqualified by the GUI harness. Further lifecycle coverage is needed for missing OCR or parser installations and cross-session coexistence. Independent human studies and stronger Windows isolation remain pending. Production release remains blocked. [Workspace scope](DESKTOP_WORKSPACES.md) · [Accessibility](ACCESSIBILITY_REPORT.md)

## Acceptance gates

| Gate | Development status |
| --- | --- |
| A · Unified desktop | Controlled Windows startup, routes and essential local workflows passed. LIVE registration and activity evidence are available. Active connection discovery remains pending. |
| B · Backend reuse | Passed the tested local detector, file inspection, transformation, verification and manual sharing paths using the existing engines and worker roles. |
| C · IPC | Passed the tested protocol and state checks within the trusted native dialog and same-user pipe model. |
| D · Reliability | Passed cooperative cancellation, owned process recovery, one-window launch, database contention and shutdown checks. The broader concurrency and installed dependency failure matrix remains partial. |
| E · Regression | Core and file regressions and the final controlled Chrome and Edge batches passed within their tested scope. Initial Edge failures and retries are retained separately. |
| F · Privacy | Passed synthetic persistence checks and redacted artifact review within the tested scope. |
| G · Detection and isolation | Failed or incomplete independently. Experimental detection and Windows shared-section and package-state limits remain release blockers. |
| H · Publication | This development revision is separate from the Phase 11 checkpoint, which remains pending full qualification. The remote Phase 10 branch commit and annotated tag were verified. |
