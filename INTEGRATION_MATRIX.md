# Integration matrix

## Phase 8 · controlled results

|Surface|Observed scope|Stopping point or exclusion|
|---|---|---|
|Chrome 158.0.8127.109 and Edge 159.0.4402.55|[P7 replay](evidence/phase8/installed7.txt) and [P8 run](evidence/phase8/installedFinal.txt), 29 events per browser, native Paste, positive insertion, cancellation, redaction and restart|Loopback and disposable profiles. Each Send test recorded 4 approved POSTs and 44 autosaves. Typed drafts reached autosave before intervention|
|Chrome for Testing 160.0.8195.19|[Extended run](evidence/phase8/qualifiedLast.txt), 376 unique events and 214 receiver requests. [Ordinary run](evidence/phase8/pasteLast.txt), 18 events and 9 requests|Zero blocked canaries at checked receiver, console or SQLite paths. Stale operations, changed fields, navigation, locked DB, absent host, timeout, cold cancellation, retention and deletion exercised|
|Submission shield|[Controlled tests](evidence/phase8/shield.txt), click, Enter, stale rejection and explicit retry|240 new events, four approved submissions, 49 autosaves. No blocked draft in submission POSTs. Website scripts still see manual typing|
|GATEKEEPER|[Protected batches](UPLOAD_BENCHMARK_REPORT.md) and [host checks](evidence/phase8/gateLast.txt)|Test receiver verifies approved bytes. Ordinary product supports manual approved-copy export. Direct pickers and drops remain exposed|
|ChatGPT|[Historical Chrome guest paste](LIVE_QUALIFICATION.md) only|No current live qualification, authenticated attachment, Send or independent live receiver proof. Prior sign-in wait expired|
|Other editors|[Synthetic discovery only](evidence/phase8/adapters.txt)|No Gmail, Gemini, Claude or other live expansion|

Early attempts included a stale oversize expectation, a closed Edge session, delayed unpacked-extension dialogs and a picker failure caused by shadowing the policy loader. Updated expectations require an explicit unsupported receipt and no insertion. Corrected policy resolution and allowed a longer manager click. Dialog discovery remained intermittent. The [later Edge run](evidence/phase8/installedLast.txt) passed. Chrome failed before registration produced any test events on that run and two repeats. The harness now waits for focus and the developer toolbar animation before opening the folder chooser. The [Chrome retest](evidence/phase8/chromeFocus.txt) passed. This does not guarantee reliable UI automation on every desktop. [Enforcement](UPLOAD_ENFORCEMENT_BOUNDARIES.md) and [limitations](LIMITATIONS.md).

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Integration matrix · 15 December 2026

## Phase 7 file sharing

| Destination | Protected selection | Website attachment and upload evidence |
| --- | --- | --- |
| Chrome 158 and Edge 159 on loopback | Verified with X-Ray and PURIFY | Scoped attachment plus independently received multipart hashes. Direct picker and form, scripted drop and mixed clipboard positive controls |
| ChatGPT guest | Local selection and approved download tested | Attachment control prompted sign-in in installed Chrome. No guest file selection occurred. Earlier Phase 4 plain-text paste evidence remains historical. |
| ChatGPT authenticated | Sign-in confirmation pending | Disposable Edge wait expired before a file was chosen. No live delivery evidence. |
| Gmail | Available for configured origin, pending live test | Authentication and upload qualification pending |
| Google Drive | Available for configured origin, pending live test | Direct upload and folder selection unqualified |
| Gemini and Claude | Available for configured origin, pending live test | Direct attachment unqualified |
| Outlook Web, WhatsApp Web and GitHub | Unsupported destination | No live file workflow qualified |

Official upload instructions describe user workflows and do not qualify the extension. [ChatGPT file uploads](https://help.openai.com/en/articles/8555545-uploading-files-audio-and-videos-to-chatgpt) · [Google Drive uploads](https://support.google.com/drive/answer/2424368) · [Gmail attachments](https://support.google.com/mail/answer/6584)

[Guest transcript](evidence/phase7/live3.txt) · [Authenticated attempt](evidence/phase7/authRetry.txt) · [Installed Chrome paste](evidence/phase7/installed-chrome.txt) · [Installed Edge paste](evidence/phase7/installed-edge.txt) · [Controlled benchmark](UPLOAD_BENCHMARK_REPORT.md) · [Upload boundaries](UPLOAD_ENFORCEMENT_BOUNDARIES.md)

## Phase 6

[Ordinary browser](evidence/phase6/browser.txt) and [concurrent qualification](evidence/phase6/concurrent.txt) passed. The [controlled submission shield](evidence/phase6/shield.txt) recorded 240 distinct events and four authorized submission requests. Typed text reached autosave before submission review. [Installed Chrome and Edge](evidence/phase6/installed.txt) each recorded 29 events with native Paste. The [first Chrome dialog miss](evidence/phase6/installed-first.txt) is preserved. A bounded retry checks only the disposable profile's own controls.

Guest ChatGPT clipboard behavior retains the earlier [live evidence](LIVE_QUALIFICATION.md). No new live editor or signed-in session was tested. Authenticated ChatGPT, Gemini, Claude, Gmail, live Send checks and browser upload interception remain unqualified. PURIFY exports local files only.

## Phase 5

[Chrome for Testing 160](evidence/phase5/browser.txt) passed trusted paste and failure paths. The [controlled shield](evidence/phase5/shield.txt) recorded 240 unique events, 4 approved POSTs and 49 autosaves. In [installed Chrome 158 and Edge 159](evidence/phase5/installed.txt), each completed 29 events with native Paste and 4 approved submission POSTs. Chrome's [first launch](evidence/phase5/installed-first.txt) missed the folder dialog. A [second run](evidence/phase5/installed-second.txt) missed its native menu. The final fresh-profile run exercised both. Autosave observed typed text before submission review.

ChatGPT guest paste retains its Phase 4 evidence only. Authenticated ChatGPT, Gemini, Claude and Gmail remain unverified. Live submission is unverified across applications. Upload protection is unimplemented. [File X-Ray](FILE_XRAY.md) is a separate local action.

## Phase 4 evidence

| Surface | Plain-text paste | Submission | Evidence and limits |
| --- | --- | --- | --- |
| Controlled Chrome for Testing 160 | Keyboard including Shift+Insert, Unicode, selection, editable DIV and textarea | Controlled form, Send click and Enter | [Paste](evidence/phase4/browser.txt), [form](evidence/phase4/shield-final.txt) |
| Installed Chrome 158 loopback | Ctrl+V, native menu textarea, input and editable DIV | Controlled form click and Enter | [Installed run](evidence/phase4/installed.txt) |
| Installed Edge 159 loopback | Ctrl+V, native menu textarea, input and editable DIV | Controlled form click and Enter | [Installed run](evidence/phase4/installed.txt) |
| [ChatGPT](https://chatgpt.com/) | Guest Chrome Ctrl+V textarea tested | Experimental matching form only. No live gesture attempted | [Real editor](LIVE_QUALIFICATION.md). Authenticated, Edge, native menu and rich editor pending |
| [Gemini](https://gemini.google.com/) | Candidate, unverified | Unsupported | Public sign-in surface. [Prompt instructions](https://support.google.com/gemini/answer/14886647?hl=en) give no stable DOM contract. |
| [Claude](https://claude.ai/) | Candidate, unverified | Unsupported | Public research access unavailable. [Earlier probe](evidence/phase2/sites.txt) saw a challenge. |
| [Gmail](https://mail.google.com/) | Candidate, unverified | Unsupported | Earlier probe redirected to sign-in. [Draft autosave](https://support.google.com/mail/answer/9259768?hl=en) precedes Send. |
| [Microsoft Copilot](https://copilot.microsoft.com/) | Unsupported | Unsupported | Public research request redirected to copilot.com and displayed sign-in. No grant to either origin. |
| [WhatsApp Web](https://web.whatsapp.com/) | Unsupported | Unsupported | Public research returned a browser compatibility page. Device linking and conversation access were outside scope. |
| [GitHub](https://github.com/) | Unsupported | Unsupported | Public homepage is unrelated to editing. [Issue creation](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue) has a distinct form and can suggest duplicates during entry. No issue was created. |

Except for the explicitly authorized ChatGPT trial, Phase 4 site research used public web sources. Earlier browser observations are labeled separately. Recognition and fixture tests provide no live qualification. No site has verified attachment, typing-time, formatted clipboard or network enforcement. See [adapters](APPLICATION_ADAPTERS.md) and [manual workflow](MANUAL_VERIFICATION.md).
