# Desktop security boundaries

Tk has no WebView, HTML interpreter, remote assets or scriptable website integration. The checkout, managed Python installation, images and policy under the current account remain trusted. The application is designed for a standard non-elevated account. Developer launches should occur from a reviewed checkout.

The existing AppContainer token checks, explicit inherited handles, job limits and per-role dependencies apply to untrusted document parsing, preview, transformation and verification, and to external detector workers. A missing worker produces an unavailable or incomplete result. The controller performs bounded local file identity checks, controls publication and retains the candidate. Tk receives limited masked reports or private previews. Windows shared section and package-state gaps remain. [Windows isolation](WINDOWS_SECURITY_ARCHITECTURE.md)

AIRLOCK persists events using the existing fixed fields and retention. Document names, paths, fingerprints, extracts, drafts and designated values do not belong in RADAR. Local exported files, optional receipts, Windows clipboard history, backups, crash capture and paging have separate visibility. No secure memory erasure is claimed. See [privacy](PRIVACY.md).

Clipboard handoff consumes the backend approval, then verifies the current UI revision and output digest before the clipboard write. This crosses from backend policy verification to native UI and then Windows clipboard APIs. Those calls are not transactional with policy-file changes by another local process.

Release remains experimental. Phase 9 fresh credential precision was 80.49%, recall 33.67%, full-span coverage 34.26%, all-value coverage 30.61%, and benign false-block rate 8.16%. The Phase 10 selected-edit benchmark had 96 eligible edits and 128 correct refusals. In 64 eligible cases an intentionally undesignated value remained. [Detection evidence](ACCURACY_REPORT.md) · [Selected-edit benchmark](COMPOSER_BENCHMARK_REPORT.md)
