# Known limitations

## Where protection applies

The production candidate is only the exact top-level origin `https://chatgpt.com`. The extension handles trusted cancelable pastes on enabled, writable text/search inputs, textareas and the editable `div#prompt-textarea` candidate. Password controls and common sensitive autocomplete or field hints are excluded. The actual ChatGPT editor is unverified. Only the [controlled fixture](INTEGRATION_MATRIX.md) has demonstrated enforcement.

The extension ignores unsupported controls. A disabled or missing extension, previously handled event, cross-origin frame, shadow editor, other website, programmatic draft, autofill, typed content, upload, drag-and-drop, file picker, mobile app or desktop app can bypass this integration. AIRLOCK does not inspect network payloads. The fixture establishes delivery behavior for its own instrumented paths only.

## Detector envelope

See [the exact patterns](engine/detect.py). Labels describe possible matches and never establish ownership or validity.

| Category | Initial formats | Examples of gaps |
| --- | --- | --- |
| API keys | `AIza` with a 35-character suffix and `sk-` with a 20–256 character suffix | Other providers, changed lengths, fragmented keys |
| Private keys | Standard uppercase PEM private-key headers including RSA, EC, encrypted and OpenSSH forms | Key bodies without a recognized header, binary containers |
| Passwords | Case-insensitive `password`, `passwd`, `pwd` or `db_password` assignments with a colon or equals sign | Standalone values, uncommon property names, values beginning with excluded placeholder characters |
| Access tokens | Selected GitHub-style token shapes and Bearer strings of at least 12 permitted characters | Unprefixed, shorter, obfuscated or split tokens |
| Databases | Credential-bearing PostgreSQL, MySQL, MariaDB, MongoDB, Redis and MSSQL URI shapes | Driver-specific key/value strings, password-only or nonstandard escaping |
| Email | ASCII address shapes with a dotted domain | Internationalized addresses, uncommon quoted syntax, overmatching part of an address |
| Phone | Plus-prefixed 10–15 digit forms and common North American forms | Local formats, extensions, different punctuation, unrelated order numbers |
| Personal ID | Hyphenated US SSN shape with reserved group exclusions and uppercase Indian PAN shape with holder-type check | Other countries, alternate separators, invalid but structurally plausible numbers |

## Operational boundaries

* One paste is evaluated on its own. Information split across the existing draft and the new text can be missed. Rules can overblock examples. Replacement rescanning shares the same blind spots. Review any retained text yourself.
* The browser restricts raw text to 16,384 UTF-16 units and target snapshots to 65,536 units. The engine also caps normalized UTF-8 at 16 KiB and refuses NUL and malformed text. Clipboard APIs can allocate data before these checks. Only plain text is inserted. File-bearing or unsupported payloads are stopped on supported controls.
* The four-second reply deadline bounds UI waiting. Browser timing, sleep and OS stalls can extend real elapsed time. The worker caps concurrent calls at eight. Native processes are per message. UI decisions expire after 30 seconds. Performance depends on local resources and security software.
* Selection and identity checks can discard an otherwise safe edit. Programmatic DOM insertion may affect undo, line breaks, focus, accessibility or controlled editor state. Keyboard focus moving to the warning may invalidate the saved field. An insertion failure can mean the page changed after the edit. Inspect the draft before retrying.
* Network isolation is a property of the scanner implementation. The site, OS, clipboard history, synchronization services, other extensions and security tools remain independent.
* The SQLite history is a bounded local record. No encrypted vault, tamper-proof audit, cross-device sync, retry queue, age-based expiration or delivery guarantee exists. Abrupt shutdown can lose the final receipt.
* No signed installer, desktop controls, managed policy, background service, document parsing, verified PDF redaction, metadata scrubber, system clipboard firewall or Git enforcement is included. The launcher currently requires a compatible Windows command environment and Python path.
