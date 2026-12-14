# Integration matrix · Phase 4 · 14 December 2026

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
