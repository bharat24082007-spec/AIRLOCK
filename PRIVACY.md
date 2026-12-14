# Privacy and removal

## What is processed

The extension responds to a trusted paste event on a supported active field in a top-level authorized origin. It reads event-scoped plain text. It does not poll the clipboard, listen for keyboard input, collect passwords from controls, enumerate cookies, read account details or run analytics. A temporary snapshot of the target field and selection stays in the content script for race checks. It is never forwarded to the host.

Only the paste text, a generated UUID, the action and the configured origin are needed to scan. Refused browser inputs use a metadata-only request. A blocked response may contain a redacted candidate. The extension does not persist the draft or candidate. The Python host passes only the current input or candidate to the Gitleaks and Presidio worker processes over private local pipes. Workers are reused while active. The port closes after 45 seconds idle. The status and stdin CLI print metadata including transient offsets for manual scans. Do not redirect those reports into public logs. Pending choices expire after 30 seconds. Garbage collection, browser memory, paging and crash dumps are outside our secure-erasure guarantees. The original remains on the user's clipboard.

There is no remote validation, training, telemetry or inference in the scanning path. Once allowed or redacted text enters the page, that website can read and transmit it. The optional research downloads, advisory queries and public site probe are separate developer actions.

## Local state

| Location | Contents |
| --- | --- |
| `%LOCALAPPDATA%\AIRLOCK\events.sqlite` | UUID, UTC timestamp, destination origin, paste action, fixed category and detector labels, policy decision, processing milliseconds, enforcement, health, warning flag and whether a candidate was available and the corresponding verification result |
| `%LOCALAPPDATA%\AIRLOCK` | Python host modules, launcher, native manifest, origin configuration, policy and local database when created |
| `HKCU\Software\Google\Chrome\NativeMessagingHosts\org.airlock.paste` or `HKCU\Software\Microsoft\Edge\NativeMessagingHosts\org.airlock.paste` | Path to the native manifest |
| Browser profile | Browser-managed extension and site access settings. AIRLOCK requests no persistent extension storage. |

The cap is 10,000 rows across profiles sharing the host. There is no age-based expiry. Event history contains no raw match, clipboard content, complete URL, cookies, content fingerprint, account identifier or arbitrary error detail. The database is unencrypted at the application level. Its metadata can reveal sensitive activity to anyone with account or backup access. Use Windows account controls and appropriate disk protection.

Test profiles and databases are disposable. Tracked evidence contains controlled test metadata, version information, aggregate measurements and a screenshot of the synthetic fixture. Do not put a real database or real test data in this repository or a synced workspace.

## Inspect and remove

Run `python -I -B scripts/register.py counts` for totals grouped by decision, enforcement, health and warning flag. One event can be both warned and sanitized. Counts are current retained rows, not a lifetime total.

Remove the extension from every profile and close affected tabs. Run `python -I -B scripts/register.py unregister --browser chrome` and the corresponding Edge command if installed. The browser may use a fallback Chrome registration, so remove both if retiring the host. After the host exits, verify the exact LocalAppData directory. Delete the database and its associated SQLite sidecars to reset history, or remove the dedicated AIRLOCK folder to retire all host files. This does not guarantee removal from backups or forensic recovery media. The optional `AIRLOCK-Phase0-lab` folder is separate. The `AIRLOCK-Tools-v1` directory contains the compiler, runtime, CLI, bridge and optional baseline environment. After all host processes stop and the product is retired, that dedicated tool directory can also be removed. Shared development caches may remain.
