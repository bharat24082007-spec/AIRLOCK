# File transfer protocol v3

File operations have a separate native host, org.airlock.files. Clipboard and submission retain the v2 host. The companion host examines the exact browser-supplied extension origin and installer-selected destination. The service worker serves only the extension-owned picker port. Capability bindings are memory-only, bound to the tab and document and expire after five minutes. Service worker restart or port loss requires a new selection. [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) · [Edge Native Messaging](https://learn.microsoft.com/en-us/microsoft-edge/extensions-chromium/developer-guide/native-messaging) · [Service worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)

| Layer | Limit or invariant |
| --- | --- |
| Native frame | Four-byte little-endian length, UTF-8 JSON, 144 KiB cap |
| Envelope | Version 3, correlation request ID, bounded body with operation ID |
| Transfer identity | Random ID, claimed byte size, SHA-256 of snapshot and normalized suffix |
| Chunk | Zero-based, contiguous sequence, explicit decoded size, at most 96 KiB, canonical base64 |
| Session | Six files, 4 MiB each, 8 MiB aggregate originals, 8 MiB aggregate alternatives and 48 unique transfer IDs and a 512-request cap |
| Stages | Open, begin, chunk, inspect, remove, sanitize, read verified candidate, approve, consume for the lab, commit to the checked page, release receipt or cancel |

The host checks each chunk length against the exact remaining capacity. Duplicate request and transfer IDs, conflicting, missing, reordered, oversized and noncanonical payloads fail closed. The case-specific policy, file identity and selection are revalidated at approval. Native candidate bytes return in the same chunk size. The v3 cap is below Chrome's 1 MB host-to-browser limit even after base64 expansion. The browser hashes them before use. The loopback content message holds at most 8 MiB decoded bytes plus base64 overhead. The content adapter independently verifies each exact digest and size. The destination receives a normal FileList with the approved order and names.

Workers receive bounded snapshots through anonymous pipes and see no document path. The extension writes no file payload to its local, session or sync storage. The scanner runs without an application network listener. Browser paging, OS dumps and filesystem retention for explicit exports remain relevant. A connected renderer or compromised same-account process is outside the claimed IPC boundary.
