# File X-Ray · 0.6.0-dev

Select an inspected row and choose **PURIFY selected** for the separate [approval and verified export workflow](PURIFY.md). X-Ray itself remains read-only. Reopen a source if identity or integrity has changed.

Follow [setup](README.md#start-file-x-ray). Relaunch with `.\scripts\xray.ps1` or `python -I -B scripts/airlock.py xray`. No browser registration or Office installation is needed to inspect files. Setup uses a separate per-user runtime. If imports or the English model check fail, stop and verify the locks and local installation. Never disable hash verification.

1. Choose files or drop up to 20 onto the drop area. Use ordinary local files on a fixed drive. Network paths, alternate streams and reparse points, including some synced folders, are rejected. Choose a locally stored copy you are authorized to inspect.
2. Watch hashing, parsing, detection when applicable and recheck progress. Stage percentages do not estimate elapsed time. **Cancel scan** interrupts active work and leaves queued files unstarted.
3. Select a row. **Findings** shows detector, version, rule, confidence basis and applicable line or location. **Metadata** lists structural observations and heuristics. **Archive tree** uses ordinal paths. **OCR** reports mean word confidence separately. **Integrity & engines** shows hashes, scan ID, observed versions and timings. No text result can mean the parser had nothing to pass to detectors.
4. Review the original privately. Sensitive means detector hits or high-risk structural fields. Review means other structure deserves attention. Unknown means coverage was incomplete without a stronger signal. No matches applies only within supported coverage. Multiple findings can describe the same value.

| Inspection | Interpretation |
| --- | --- |
| Complete | Supported checks finished. Detection can still miss sensitive data. |
| Partial | See issues for missing parts, low OCR, segmentation, detector trouble or an uncertain original. |
| Unsupported | No reader for the identified format. |
| Encrypted | Protected content was unavailable. No password attempt. |
| Corrupt | Parsing or structural validation failed, including prohibited XML. |
| Limit | A processing budget was reached. |
| Parser failure | Input access, worker or required store failed. Check activity and integrity separately. |
| Cancelled | Work stopped. A second fingerprint may be unavailable. |

**Clear view** removes the batch from the UI. **Local activity** reads the shared history. Deleting history affects browser and file events. A fresh store has no sample rows. Reports are session-only. Names and fingerprints can be identifying, so keep screenshots private. See [privacy](PRIVACY.md) and [integrity](FILE_INTEGRITY_REPORT.md).

[Automated UI test](tests/xray_ui.py) passed two synthetic paths into the batch handler and checked the live widgets, masking, empty state and shutdown. The [captured view](evidence/phase5/xray.png) uses only generated files. Explorer drag and the native picker gesture remain manual checks.
