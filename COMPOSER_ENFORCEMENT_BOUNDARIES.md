# Composer enforcement boundaries

The composer page is packaged with the extension. It includes local scripts and styles, a page-specific policy that disables network connections and form submission, and no remote page hook. It sends scan and verification inputs through the local Native Messaging port. Host stdout contains framed messages only. Content scripts retain their separate website scope. No new manifest permissions. See [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) and [extension CSP](https://developer.chrome.com/docs/extensions/reference/manifest/content-security-policy).

|Path|Observed or supported stopping point|
|---|---|
|Writing directly in a website|Website input code can read and transmit a draft before Send.|
|Local editing and verification|Local extension page and native host. The controlled website gets no draft input during these steps.|
|Copy approved text|The operating-system clipboard API reports success or failure. Clipboard format and line ending conversions are platform behavior.|
|Save approved text|A download request carries an exact approved UTF-8 Blob. Browser storage and completion are separate.|
|Manual handoff|When a person pastes or uploads elsewhere, the receiving page can read and transmit the data.|
|File routines|Use the existing explicit X-Ray, PURIFY and GATEKEEPER entry points and staged approvals. No automatic browser attachment from VAULT.|

The controlled receiver results cover tested page HTTP activity and measured request bodies. They do not cover every system network interface, other extensions, browser telemetry or malicious receivers. No live ChatGPT, Gemini or Gmail defaults or transfers were added. [Receiver evidence](AUTOSAVE_RECEIVER_EVIDENCE.md)
