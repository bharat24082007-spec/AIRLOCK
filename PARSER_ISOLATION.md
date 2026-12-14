# Windows isolation · release blocked

A freshly started Python process enters a resource-limited [Job Object](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) before the controller writes input. The [worker](xray/worker.py) lowers and verifies its token integrity level before reading untrusted data. Failure exits the job. This applies to parse, preview, build and verify roles. The separate reused detector job still runs with current-user rights to start the required local detectors. See [resource limits](SANITIZATION_ARCHITECTURE.md).

[Mandatory integrity controls](https://learn.microsoft.com/en-us/windows/win32/secauthz/mandatory-integrity-control) help restrict writes to higher-integrity objects. The [implementation](xray/isolation.py) lowers the integrity SID. It does not remove every privilege or convert the account to an AppContainer. Trusted Python startup, imports and runtime directories must remain protected. [Restricted tokens](https://learn.microsoft.com/en-us/windows/win32/secauthz/restricted-tokens) could also restrict group SIDs and privileges, but do not alone provide a network capability boundary. [AppContainer](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation) would require a tested packaged runtime, read grants to the exact DLLs and models, appropriate IPC handles and a no-network capability profile. It is a future hardening step.

## Controlled probes

[Probe](tests/isolation.py) launches a test-only child under the same job policy, explicitly applies the production integrity drop and uses only a generated directory and a loopback listener. No test command is present in production worker routing.

| Attempt | [Observed](evidence/phase6/isolation.txt) |
| --- | --- |
| Read unrelated generated file | Allowed |
| Write in the ordinary test folder | Denied |
| Start a second Python process | Denied |
| Connect to controlled loopback | Allowed |

These observations rule out a full sandbox claim. Egress is not denied. No remote scanning, provider validation, firewall change or background monitoring was added. Do not use arbitrary hostile documents. [Worker tests](tests/purify_checks.py) check wrong nonce, role or identity, duplicate keys, malformed packets, contradictory count, oversized content, interruption and stale results. Schema checks cannot detect every plausible malicious response.

## Temporary data

The original and candidate are bounded memory snapshots. The controller alone stages approved bytes under a protected owner, SYSTEM and administrators DACL at a random sibling name. No extracted member trees, previews or OCR transcripts are written by the application. Temporary files are marked for deletion while writing and during disk verification. Deletion is cleared briefly to reopen the file and for final rename. Failure closes the marked handle. The [interrupted-stage test](evidence/phase6/safety.txt) forced exit during verification and found no candidate or leftover temporary file. Very short windows around creation, reopening, rename, OS failure or power loss could still leave a private `.airlock-*.tmp`. After interruption inspect only the chosen destination and verify ownership before removing a known abandoned stage. AIRLOCK never sweeps arbitrary user folders.

Windows paging, recent items, crash dumps, synchronization, backups, ACL changes by privileged processes and physical storage remanence are outside application control. Secure erasure is not promised.
