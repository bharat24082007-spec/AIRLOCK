# Remaining qualification work

| Requirement | Evidence needed before changing the disposition |
| --- | --- |
| Publisher identity | An authorized publisher, protected signing key or service, trusted timestamp and verified final Authenticode chains. [Signing](SIGNING_STATUS.md) |
| Binary redistribution | Verified provenance and applicable notices and source obligations for all shipped native and model components. [Distribution](DISTRIBUTION_CLEARANCE.md) |
| Independent Windows host | An approved disposable x64 Windows 11 guest and Standard User credentials with no developer tools. Retest final bytes, shortcuts, workspaces, Expo, browser registration, upgrade, rollback, repair and removal. |
| Offline operation | A separate authorized disconnected Windows environment. Stage the installer, its checksums and synthetic fixtures before isolation. Record network availability and all installed workflows, then restore networking through the environment owner. [Offline protocol](OFFLINE_QUALIFICATION.md) |
| Automatic credential detection | Independent human-authored, annotated and frozen evaluation. Phase 13 misses remain release-blocking. [Detection analysis](DETECTION_FAILURE_ANALYSIS.md) |
| Human accessibility and usability | Consenting participants using Narrator, keyboard-only workflows, dialogs and scaling. Tk focus and initial UI Automation results support only their measured checks. |
| Windows isolation | Approved high-commit and package-state qualification with shared sections, aggregate memory, CPU and lifecycle observation. Keep workstation probes bounded. |
| Browser attachments and third-party sites | The installed packaged extension supports local export. Each attachment adapter needs actual qualification with the matching package and controlled receiver before deployment. Any live transfer needs separate authorization. |
| Maintenance interruption | Separate recovery cases for interrupted extraction, forced activation and shortcut failure with preserved earlier state. Power-loss behavior needs disposable infrastructure and actual evidence. |

These are future qualification and research items. APEX closes the planned development sequence as an experimental checkpoint.
