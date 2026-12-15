# VAULT controlled autosave evidence

The [test](tests/vault.mjs) ran Chrome for Testing 160.0.8195.19 with a fresh profile, one loopback page and the installed AIRLOCK extension and native host. A genuine debounced input handler sends each settled draft to its page's server without a Send gesture.

|Step|Receiver observation|
|---|---|
|Ordinary website input|One request with the exact independent synthetic control|
|Extension-owned entry including trusted Paste, scan, edits, verification, approval and initial clipboard copy|No additional requests|
|Separate test handoff by entering the clipboard content into the website editor|One request with exact reviewed UTF-8 bytes|
|Reviewed save, receipt, rejected copy/save, cleared and refused drafts|No additional requests|

The browser harness reads the synthetic clipboard using granted test clipboard-read permission. The copy uses the normal user-click write path without granted clipboard-write permission. The handoff uses Playwright input to simulate manual entry after reading the clipboard. Windows clipboard line endings are compared after CRLF-to-LF conversion. The downloaded UTF-8 text is independently reopened and compared byte for byte. A separate receipt download has only the expected five metadata fields. The native operation authorizes a browser save request, while the harness observes completion. The website received no designated canary in any request.

The composer document recorded zero HTTP(S) requests across the browser workflows. The extension used the real Airlock, Gitleaks and Presidio findings in its review UI. Tests exercised the draft editor's Clear and Undo, the candidate's blocked Ctrl+C, a manual Unicode selection, residual NFC refusal, invalidated approval on draft and target edits, duplicate release refusal in the native suite and a changed policy. The fixture set a 1 ms detector deadline to produce a real incomplete scan. Copy and Blob creation rejection used test-only fault injection. No production test switch is present.

The [successful outcome record](evidence/phase10/composer.json) has 85 fixed-stage events, including nine completed scans, nine verified selected edits, eight approvals, one copy, one save request, one receipt request and two reported handoff failures. No canary was found in the tested SQLite database or local, session and sync storage. The initial harness attempts are described [with the regression evidence](evidence/phase10/README.md).

The [ordinary Phase 10 browser suite](evidence/phase10/browser.txt) independently verifies trusted Ctrl+V via the website extension, with receipt, field, positive receiver, no blocked canary and timeout controls. That enforcement suite and the post-copy VAULT simulation address separate workflows. No third-party destination was contacted by these synthetic tests.
