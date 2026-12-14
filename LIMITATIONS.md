# Known limitations

## Where protection applies

The production candidate is only the exact top-level origin `https://chatgpt.com`. The extension handles trusted cancelable pastes on enabled, writable text/search inputs, textareas and the editable `div#prompt-textarea` candidate. Password controls and common sensitive autocomplete or field hints are excluded. The actual ChatGPT editor is unverified. Only the [controlled fixture](INTEGRATION_MATRIX.md) has demonstrated enforcement.

The extension ignores unsupported controls. A disabled or missing extension, previously handled event, cross-origin frame, shadow editor, other website, programmatic draft, autofill, typed content, upload, drag-and-drop, file picker, mobile app or desktop app can bypass this integration. AIRLOCK does not inspect network payloads. The fixture establishes delivery behavior for its own instrumented paths only.

## Detector envelope

See [the registry](DETECTOR_REGISTRY.md) for exact initial formats and gaps. Credible-looking synthetic samples can match. Parsed values have no provider validation. The held-out corpus produced false positives on order numbers and example passwords. The combined API-key, password and configuration labels did not individually meet 95% precision. General names, addresses, arbitrary languages, handwritten identifiers and non-text content are outside coverage. Custom IDs require configuration. The phone, PAN, IFSC and UPI rules do not verify issuance.

## Operational boundaries

* One paste is evaluated on its own. Information split across the existing draft and the new text can be missed. Rules can overblock examples. Unquoted null, booleans and recognized environment references can also be literal values. A credential with one of those values may be missed. Replacement rescanning shares the same blind spots. Review any retained text yourself.
* The browser restricts raw text to 16,384 UTF-16 units and target snapshots to 65,536 units. The engine also caps normalized UTF-8 at 16 KiB and refuses NUL and malformed text. Clipboard APIs can allocate data before these checks. Only plain text is inserted. File-bearing or unsupported payloads are stopped on supported controls.
* The host uses a 16-second worker initialization deadline and a configurable per-scan deadline of 1,800 ms by default. The port deadline is 28 seconds and the content-side deadline is 30 seconds. Browser timing, sleep and OS stalls can extend real elapsed time. The worker caps concurrent calls at eight. Native and detector processes are reused. Cold start can take multiple seconds. A stalled queue can interrupt more than one paste. UI decisions expire after 30 seconds. Performance depends on local resources and security software.
* Selection and identity checks can discard an otherwise safe edit. Programmatic DOM insertion may affect undo, line breaks, focus, accessibility or controlled editor state. Keyboard focus moving to the warning may invalidate the saved field. An insertion failure can mean the page changed after the edit. Inspect the draft before retrying.
* Network isolation is a property of the scanner implementation. The site, OS, clipboard history, synchronization services, other extensions and security tools remain independent.
* The SQLite history is a bounded local record. No encrypted vault, tamper-proof audit, cross-device sync, retry queue, age-based expiration or delivery guarantee exists. Abrupt shutdown can lose the final receipt.
* No signed installer, desktop controls, managed policy, background service, document parsing, verified PDF redaction, metadata scrubber, system clipboard firewall or Git enforcement is included. The launcher currently requires a compatible Windows command environment and Python path.
