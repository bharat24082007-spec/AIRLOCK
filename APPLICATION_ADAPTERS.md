# Application adapters · 0.4.0-dev

## Phase 7 file adapter

The only automatic attachment adapter is enabled by the controlled loopback build. It binds the unique compatible input, top document, exact URL, tab and a single-use operation token. A replaced input or navigation invalidates release. After approved bytes are handed off, page action and actual receiving evidence are separate. Real applications use the detached chooser and local export. [Receiver evidence](UPLOAD_RECEIVER_EVIDENCE.md) · [Live status](INTEGRATION_MATRIX.md)

A build targets one exact HTTPS origin. [Build](scripts/build.mjs), [registration](scripts/register.py), [host](engine/host.py), [worker](extension/worker.ts) and the isolated top-frame listener must agree. No all-sites grant. An adapter identifies a potential operation. Eligibility also requires an active version-matched listener, enabled settings, a valid editor and a complete local scan before release.

[Adapter contracts](extension/adapters.ts) associate origin, editor selectors, container relationship, optional button selectors, limitations and evidence. Discovery combines element type, editability, visibility, accessibility metadata, containment, context exclusions and uniqueness. Ordinary search, password, sign-in and other unrelated inputs are outside scope. A fixture-only branch retains earlier generic field tests on the registered loopback port. The separate controlled composer runs the ChatGPT selector logic labeled as a fixture.

| Site | Candidate editor | Gesture scope | Evidence |
| --- | --- | --- | --- |
| [ChatGPT](https://chatgpt.com/) | Prompt or mobile composer textarea, or matching editable DIV, in a form or composer root | Plain-text paste. Experimental click and plain Enter only with one associated named Send button in a form | [Guest Chrome](LIVE_QUALIFICATION.md). Send unverified live. |
| [Gemini](https://gemini.google.com/) | Quill or textbox within rich-textarea, or scoped prompt textarea | Paste candidate only | [Controlled selector tests](evidence/phase4/adapters.txt). No live qualification. |
| [Claude](https://claude.ai/) | Named chat input or scoped ProseMirror textbox | Paste candidate only | Controlled selectors. Login and composer state unverified. |
| [Gmail](https://mail.google.com/) | One English Message Body or Message text editable DIV in a compose dialog or matching form | Paste candidate only | Controlled selectors. Draft saving and sending unverified. |

A document-start script registers [paste capture](extension/content.ts) before waiting for the worker. [Chrome content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts) run in an isolated JavaScript world but share the DOM with the website. Focus and debounced structural mutations refresh discovery. A new matching form gets an Enter listener. Action-time and pre-edit discovery avoid trusting cached nodes. A changed or missing match updates the [inspector](PROTECTION_COVERAGE.md). There may be a gap before a new keyboard listener attaches. Closed shadow trees, frames, unrecognized forms, translated controls and hidden application state are outside qualification.

[Controlled DOM tests](tests/adapters.mjs) run the built selector and field logic on small local documents, passing a test location argument. They check unrelated fields, lookalikes, login routes and duplicate candidates. They neither load an application nor test its private editor state. For new adapters, document the exact editor, a cancelable boundary and explicit unsupported interactions. Require isolated live evidence before promoting each operation.
