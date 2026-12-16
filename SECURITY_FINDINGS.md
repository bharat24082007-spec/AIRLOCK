# FORTRESS findings

| Priority | Evidence | Disposition |
| --- | --- | --- |
| High · containment | Prior seven-role evidence recorded shared-section and package-state gaps. OS process memory and process-count limits have narrower accounting. | Added bounded admission for cooperative launches. Full containment and disposable VM evidence remain open. |
| High · runtime authenticity | Local inventories and their binaries share a writable per-user trust boundary. Desktop venv and browser launchers are outside image activation. | Versioned worker selection and local drift checks added. Signing and trusted installer verification are pending. |
| High · release quality | Phase 9 credential recall 33.67% and full-span coverage 34.26% failed the automatic gate. | Preserve the evaluation and the independent selected-removal path. |
| Medium · source identity | Prior snapshot code checked pathname metadata, then opened the path separately. | The broker now opens ancestry and source handles and reads the checked handle. Protected store paths are refused before hashing. |
| Medium · runtime selection | Independent image pointers could activate at different times. | One versioned pointer selects four verified images. Setup prerequisites remain a separate mutable boundary. |
| Medium · browser state | Registration and a local version marker were previously the sole desktop signals. | The v2 proof now reports a volatile port observation. Historical Edge timeouts remain unresolved. |
| Medium · IPC recovery | A serialization error could advance the client sequence without sending a valid frame. A file-worker wait exception could bypass cleanup. | The client closes the failed transport. File-worker cleanup runs after a wait failure. |

The earlier upload worker closed the picker port immediately after sending the terminal reply. It now waits for picker closure with a short deadline. The archived Edge receiver results do not establish that the earlier ordering caused those timeouts. Keep receipt-stage and receiver-stage failures distinct. [Order and privacy review](SECURITY_REVIEW.md)
