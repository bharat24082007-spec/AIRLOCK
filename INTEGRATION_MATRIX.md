# Integration matrix · 14 December 2026

Open **Activity & settings → Coverage by website** to see the current build's scope. A build has exactly one selected site. Other rows are Unavailable. Pausing makes the selected row Disabled by user. A failed scanner check makes it Unavailable. A Ready scanner alone never marks a live editor Verified.

| Surface | Clipboard plain text | Editable DIV with plain-text insertion | Formatted paste | Direct typing | File upload | Message submission | Last verification and evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Chrome for Testing 160 loopback | Verified | Experimental | Unsupported | Unsupported | Unsupported | Unsupported | 14 Dec 2026 [receiver](evidence/phase2/browser.txt) |
| Installed Chrome 158 loopback | Verified for Ctrl+V and menu in textarea | Pending manual verification | Unsupported | Unsupported | Unsupported | Unsupported | 14 Dec 2026 [headed check](evidence/phase2/private-host.txt) |
| Installed Edge 159 loopback | Verified for Ctrl+V and menu in textarea | Pending manual verification | Unsupported | Unsupported | Unsupported | Unsupported | 14 Dec 2026 [installed channel](evidence/phase2/edge-menu.txt) |
| ChatGPT | Pending manual verification | Pending manual verification | Unsupported | Unsupported | Unsupported | Unsupported | None · [public probe](evidence/phase2/sites.txt) |
| Google Gemini | Pending manual verification | Pending manual verification | Unsupported | Unsupported | Unsupported | Unsupported | None · [public probe](evidence/phase2/sites.txt) |
| Claude | Pending manual verification | Pending manual verification | Unsupported | Unsupported | Unsupported | Unsupported | None · [public probe](evidence/phase2/sites.txt) |
| Gmail | Pending manual verification | Pending manual verification | Unsupported | Unsupported | Unsupported | Unsupported | None · [public probe](evidence/phase2/sites.txt) |

Verified describes the exact fixture and gesture recorded. Experimental indicates a tested DOM strategy that still needs application-level validation. Pending manual verification has no successful end-to-end editor evidence. Unsupported has no enforcement adapter. Unavailable means that a required scope or integration is absent. Disabled by user means a site was expressly paused. The fixture's explicit submit is a measurement control. There is no interception at send time.

## Site investigations

No authenticated account, paste, draft or send was used in these [public navigations](evidence/phase2/sites.txt). An element count says nothing about whether an app accepts replacement input.

* **ChatGPT**. The [official help page](https://help.openai.com/en/articles/9125172-the-chatgpt-home-page) describes the prompt workflow. No visible candidate appeared in this probe. The [Phase 1 run](evidence/phase1/chatgpt.txt) saw a challenge. Check a new chat and an in-app route change manually.
* **Gemini**. One visible candidate was observed. [Gemini help](https://support.google.com/gemini/answer/14886647?hl=en-SG) describes prompting. Check the editable root, multiline rendering and actual draft state.
* **Claude**. The page showed “Just a moment...” without an editor. Stop at the challenge. Access to a public page does not validate the chat composer. Use an authorized test session for [Claude](https://claude.ai/).
* **Gmail**. Redirected to Google Accounts, outside the allowed host. [Compose and draft behavior](https://support.google.com/mail/answer/9259768?hl=en) can save content before Send. Test only in an account authorized for draft creation and cleanup.

No stable editor-specific contract was established. The origin choices gate the same input and DIV adapter. Special-case selectors and application model writes would require separate evidence. Consult [manual verification](MANUAL_VERIFICATION.md) and the [browser report](RELIABILITY_REPORT.md).
