# Compatibility report

Observed on Windows 11 on 14 December 2026. The launch mode and target page are part of each result. A functioning browser listener alone does not establish editor compatibility.

| Target | Result | Evidence and boundary |
| --- | --- | --- |
| Controlled HTTP fixture in Playwright Chrome for Testing 160.0.8195.19 | **Local gate passed** | Real clipboard write, trusted Ctrl+V, capture listener, Python Native Messaging, SQLite and HTTP receiver. No external application is involved. [Run](evidence/phase1/browser.txt) |
| Textarea and text input on fixture | Passed for tested paths | Textarea allowed, blocked, cancelled and sanitized. A single-line input rejected a delayed edit after the field changed. Search input has code coverage only by shared implementation. |
| Editable div on fixture | Passed for tested paths | The dedicated `div#prompt-textarea` selector accepted literal text and blocked a marker. A basic DOM fixture has no third-party editor model. |
| Exclusions | Passed for tested paths | Ordinary password paste proceeded without an event. The same loopback hostname on a second port was left alone. |
| **https://chatgpt.com/** | **Pending manual verification** | An isolated public session reached “Just a moment…” without a visible composer. No authentication, challenge handling, clipboard transfer, draft or submission was attempted there. [Probe](evidence/phase1/chatgpt.txt) |
| Installed Google Chrome 158.0.8127.109 | Pending | Inventory only. No user profile was modified. The automated browser used a separately provisioned build. |
| Installed Edge 159.0.4402.55 | Pending | Manifest and registry path designed for it. Native launch, editor and lifecycle checks remain outstanding. |
| Other websites, frames, desktop apps, drag and drop, upload dialogs and Git clients | Unsupported | No enforcement adapter ships for these paths. |

The Phase 1 run recorded 218 unique controlled events, including a multi-engine Unicode redaction with contributions from all three engines. It also exercised repeated paste, navigation, cold cancellation, timeout and restarts. The receiver saw 109 requests with zero blocked markers. The separate public ChatGPT observation again stopped at a challenge. No credential, user profile or authentication bypass was used.

## Manual ChatGPT check

Use an account and machine you are authorized to test. Use only the harmless samples below. A site may synchronize a draft before explicit submission.

1. Install in a dedicated profile per [README](README.md). Note the AIRLOCK version, browser version, local time, starting `counts` output and whether the session is logged in. Keep account details, cookies, URLs beyond the origin and screenshots of real conversations out of the report.
2. Open [ChatGPT](https://chatgpt.com/) normally. If the service requests user interaction, complete only ordinary authorized steps yourself or leave this pending. Start an empty chat. Verify the origin and enable site access for this profile. Refresh the tab.
3. Inspect the focused composer using the browser's Elements panel. Record only the element type, editability and whether the supported selector matches. If it is a different editor, report it as unsupported. Do not alter the site.
4. Copy `AIRLOCK local check` and paste once with Ctrl+V. Expect exactly one editable copy, preserved cursor placement, a functioning editor and one `allow inserted` row in the totals. Type one punctuation character and undo it to check whether the editor model retained the inserted text. Clear the draft manually.
5. Copy `Reach me at lab@example.invalid`. Paste once. Expect an empty composer, a possible email warning and one additional block. Click **Cancel** and verify the draft remains empty and the outcome is `cancelled`.
6. Repeat that paste and click **Insert redacted**. Expect exactly `Reach me at [REDACTED]`, a responsive editor and a `block sanitized` outcome. Clear the draft. Never send the message.
7. Repeat the block after a browser restart and after an extension reload plus tab refresh. Test a missing host only in a dedicated installation by unregistering it, pasting the benign phrase, checking the visible failure and empty field, then reinstalling it.
8. Compare counts after receipts settle. Stop at any unexpected insertion, lost warning, duplicate, stale edit or mismatch. Record pass, fail or pending per action, plus version, time, broad selector and anonymized counts. No payloads or network traces from the live session are required.

Even a successful manual run establishes behavior only for that editor and version. Use the independent receiving endpoint for network observations.
