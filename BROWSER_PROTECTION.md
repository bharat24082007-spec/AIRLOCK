# Browser protection

AIRLOCK 0.4.0-dev restricts live operations to [recognized application editors](APPLICATION_ADAPTERS.md). The table also includes generic controlled fixture coverage. For experimental Send gestures see the [submission shield](PRE_SUBMISSION_SHIELD.md). A trusted, cancelable paste into an eligible field on the selected top-level origin is stopped synchronously at window capture. The script calls `preventDefault` and `stopImmediatePropagation` before reading `text/plain` or awaiting the service worker. The configured site alone receives the content script at `document_start`. The worker independently checks sender and origin. This relies on the [clipboard event model](https://www.w3.org/TR/clipboard-apis/) and [Chrome content script timing](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts). [beforeinput](https://developer.mozilla.org/en-US/docs/Web/API/Element/beforeinput_event) can be absent or non-cancelable. It is observed in tests, never used as the primary stop.

| Target or gesture | Behavior |
| --- | --- |
| Text or search input | Normalize away line breaks before scanning. Restore the original range with `setRangeText` if it still matches. Check maxlength and final value. |
| Textarea, including dynamically added elements | Normalize CRLF or CR to LF, preserve Unicode and check the complete resulting value. |
| Explicit top-level editable DIV | Use a single contained DOM range, insert a text node and confirm it survived the synchronous input handler. Inline bold selection was exercised. Unsupported range states are stopped. Other tags and shadow-root or frame editors are outside coverage. |
| Ctrl+V and Shift+Insert | Trusted browser paste exercised with synthetic clipboard data. A script-generated paste cannot authorize insertion. No global key listeners. |
| Native context menu | Windows UI Automation invoked Paste after a right-click in isolated [Chrome](evidence/phase2/private-host.txt) and [Edge](evidence/phase2/edge-menu.txt) windows. Both blocked the textarea marker. Actual application editors still need manual checks. |
| HTML, image or file data | Use the plain-text flavor only. Files or missing text in a captured event stop the paste. No general upload, drop or rich-formatting protection. |
| Oversize input | Stop above 16,384 UTF-16 units before transport. Independently reject above 16,384 UTF-8 bytes in Python. Existing field limited to 65,536 UTF-16 units. No prefix-only allow. |

Disabled, read-only, password and non-text inputs are outside scope. The guard checks common password, PIN, payment and OTP hints, login paths and forms with credential controls. Heuristics cannot identify every sign-in or payment screen. Avoid these surfaces entirely. A paused site receives ordinary paste. No clipboard polling, general key interception, input capture for analysis, TLS inspection or general submission filter exists.

## Interception boundary

A page listener already ahead in the capture order, a competing extension, an editor reading the clipboard separately, a disabled extension, a stale tab after reload, paste into an unsupported field or an alternate import route can expose data. The page can observe or remove the warning host, modify layout or fake a similar card. Closed shadow DOM is presentation isolation. It provides no trusted browser chrome. Allow once deliberately exposes the original. Confirm the site in the toolbar first.

Allowed and sanitized values become available to the page immediately, including via a synthetic input event. A framework can reject, reinterpret or later overwrite an insertion. An editor may autosave. Confirmation checks the synchronous field state and cannot roll back content already read. Rich text selection spanning blocks, IME, undo, line rendering and app model synchronization need editor-specific tests. See [lifecycle](EVENT_LIFECYCLE.md) and [network observations](RELIABILITY_REPORT.md).
