# Native Messaging protocol 2

## Phase 12 connection observation

`link_probe` and `link_confirm` keep the existing v2 envelope and configured origin and carry a fixed browser label. The host issues a short-lived challenge and takes one confirmation on the same port. The extension checks the reply version. The native host holds a volatile local signal until the port closes. These operations run without a scanner or ledger write. [Connection protocol](BROWSER_CONNECTION_PROTOCOL.md)

## Phase 4 extension to v2

`submit` carries the same required text field and UUID constraints as scan. `reject_submit` has no text. The worker and host allow these only on the selected ChatGPT origin or the isolated fixture. `released` is valid on an intercepted submission and never on paste. The SQLite action column distinguishes them. Only WARN permits `allowed_once`. History now includes the action UUID for linked-tab matching. Diagnostics include browser names found at standard install paths. Use matching extension and host versions.

## Phase 3 restrictions

The host rejects nonfinite JSON constants. It remembers the last 1,024 accepted request UUIDs on each connection and rejects repeats. A bucket holds 96 frames and refills at 64 per second. Exhaustion terminates the connection. Reconnection resets both limits. These checks do not grant access or replace the persistent action ID and receipt transition rules. Decisions include a human-readable explanation from fixed labels. [Defensive checks](PROTOCOL_TEST_REPORT.md).

The unpacked MV3 extension ID is `nbdhakpclohjibjoenceeobmlnocbhap`. The per-user host `org.airlock.paste` accepts exactly `chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/` in its manifest and as the first launcher argument. See the [Chrome](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) and [Edge](https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/native-messaging) specifications. The tested Windows launcher forwards this identity, never the paste, to an isolated Python interpreter. This is a browser allowlist, not an authentication scheme against a same-account process.

## Framing and validation

Each frame is an unsigned four-byte native length on Windows x64, little endian, followed by UTF-8 JSON. The application bounds each direction to 128 KiB. Zero length, malformed encoding, truncated frames, excessive nesting and duplicate JSON keys terminate reception. Extra request fields, wrong version, wrong UUID format, bad action or unauthorized origin cannot issue an allow. The host independently restricts the selected origin to the four listed HTTPS origins. Loopback is confined to named fixture installations. No localhost scanner exists.

```json
{"v":2,"request":"19681e7c-028b-4104-8489-dfae75bcf99f","body":{"op":"history","origin":"https://chatgpt.com","id":"1e5f25ae-b3c6-4aa9-87e2-dc79aef86b34"}}
```

The response echoes `v` and `request` with a `body` containing the event ID and result. Request UUIDs are unique even for two receipts about one action. The worker uses a pending map. Duplicate or unknown well-formed replies cannot consume the next action. A mismatched event identity receives no authorization. Protocol corruption or a broken port drops pending work. Report version must match the extension version name.

| Operation | Additional fields and behavior |
| --- | --- |
| scan | `text` only. Returns health, policy, status and ID. Matches can return categories, up to 12 source labels, verification and a sanitized candidate. Never return the original on an allow. |
| reject | No text. Record unsupported input. |
| finish | One outcome from the [transition table](EVENT_LIFECYCLE.md) or warned. Origin and action must match and the browser worker must still own the binding. |
| check | Probe local registry and manifest, loaded policy, storage, real recognition by each detector and complete redaction rescan. Returns health and history. No test row. |
| history | Newest 25 events, count, retention setting and database status. |
| retain or clear | A count limit of 100, 1000 or 10000 for retain. No fields for clear. Transactional with cascading removal. |

Only the two extension UI documents can request the administrative operations via runtime messages. Content scripts can request a warm-up that returns no history. Sender ID, origin, URL origin, frame zero, tab and document ID guard actions. Bindings expire after 65 seconds, with a maximum of 128. A lost worker also loses them. The extension owns pause state and session counts. Native storage belongs to the Windows user.

## Deadlines

The browser allows eight jobs per worker including probes and receipts. The host handles frames serially. Workers initialize concurrently with 16 s startup deadlines and default to 1.8 s per detector exchange. Policy can set 1–5000 ms. A detector failure closes that child and requires a new real scan. SQLite waits up to 400 ms for the lock. A 28 s transport deadline resets the port and a 30 s script guard revokes the edit. No automatic paste replay. Cancellation is logical at the insertion boundary. In-flight scanner work has its own timeout. A later request reconnects. After 45 s with no requests the worker disconnects. EOF closes the host and its persistent workers. Chrome describes [native ports and worker lifetime](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle). Never assume that a live port guarantees scanner readiness.
