# AIRLOCK

**0.5.0-dev · Windows x64 · Phase 5**

AIRLOCK helps you check sensitive information before sharing it. Run **File X-Ray** on files you choose, or install the Chrome or Edge extension to check supported plain-text pastes. Scanning runs locally with Gitleaks, Microsoft Presidio and AIRLOCK's contextual rules.

**Development build.** Use synthetic data for evaluation. File X-Ray reads originals and shows masked findings. It does **not** sanitize documents or intercept uploads. The [independent draft evaluation](ACCURACY_REPORT.md) missed 5 of 40 credentials and blocked 4 of 60 benign drafts. Do not rely on a clean-looking report as permission to share.

![File X-Ray showing a masked result from a synthetic test](evidence/phase5/xray.png)

## Start File X-Ray

From the repository root in PowerShell 7, use a standard Windows account, 64-bit Python 3.13+ with SQLite and Node 24 with npm. Setup needs internet access and several GiB for pinned tools, models and build caches. Review the [dependency inventory](THIRD_PARTY_LICENSES.md) before installation.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
.\scripts\setup-xray.ps1
python -I -B scripts/airlock.py status
.\scripts\xray.ps1
```

Choose or drop local files. Select a result and check inspection status, original integrity and engine results before reviewing findings. See the [user guide](FILE_XRAY.md) for limits, activity retention and troubleshooting.

| Input | What gets checked |
| --- | --- |
| Text, source and configuration | Local credential and personal data rules with line references |
| [PDF](PDF_SECURITY.md) | Text, objects, properties, visible page OCR and possible rendering discrepancies |
| [JPEG, PNG, TIFF, WebP](IMAGE_PRIVACY.md) | Selected metadata and [English OCR](OCR_ENGINE.md) |
| [Word, Excel, PowerPoint](OFFICE_DOCUMENT_SECURITY.md) | Supported OOXML parts, including hidden content and notes |
| [ZIP](ARCHIVE_SECURITY.md) | Bounded recursive member inspection in memory |

## Browser protection

Follow the [extension and native host setup](MANUAL_VERIFICATION.md) in a dedicated browser profile. Update both components together. The default build targets ChatGPT. The [guest Chrome textarea](LIVE_QUALIFICATION.md) passed a Phase 4 paste test. Authenticated editors and live submission remain unqualified. The experimental [submission shield](PRE_SUBMISSION_SHIELD.md) passed controlled tests. Website scripts and autosave may already have read drafts. See [coverage](PROTECTION_COVERAGE.md) and the [application matrix](INTEGRATION_MATRIX.md).

## Evidence and design

* [File benchmark](FILE_BENCHMARK_REPORT.md) · [Original integrity](FILE_INTEGRITY_REPORT.md) · [Performance](PERFORMANCE_REPORT.md) · [Reproduce tests](TESTING.md)
* [File architecture](FILE_INSPECTION_ARCHITECTURE.md) · [Parser security](PARSER_SECURITY.md) · [Detection policy](DETECTION_ENGINE.md) · [Native protocol](NATIVE_PROTOCOL.md) · [Event lifecycle](EVENT_LIFECYCLE.md)
* [Security audit](SECURITY.md) · [Privacy](PRIVACY.md) · [Threat model](THREAT_MODEL.md) · [Limitations](LIMITATIONS.md)
* [Changes](CHANGELOG.md) · [Phase 6 recommendations](ROADMAP.md) · [Publication procedure](GITHUB_WORKFLOW.md)
