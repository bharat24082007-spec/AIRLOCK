# Parser security review · Windows x64

The following describes the Phase 5 baseline. See the [Phase 6 isolation tests](PARSER_ISOLATION.md) for the added integrity-level restriction, worker validation and remaining access.

## Process boundary

The [controller](xray/controller.py) accepts regular fixed-drive inputs, rejects reparse components, UNC and alternate stream paths and checks for the active ledger and sidecars. The primary process holds the selected path. A fresh Python worker receives an in-memory snapshot through anonymous pipes after successful assignment to a [Windows Job Object](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects). Its role, executable and script are fixed. No shell, editor, file association, user filename or archive name enters a command. Workers use isolated Python flags, explicit import locations and a restricted environment. Standard error is discarded to avoid diagnostic content. The controller limits replies to 6 MiB. The worker limits request frames to 17 MiB. No extraction directory or plaintext report file is created.

| Constraint | Policy |
| --- | --- |
| Batch | 20 files, one active job per viewer, bounded 256-message UI queue |
| Input | 16 MiB parse ceiling, hashing in 1 MiB steps |
| Disposable parser | 1 process, 640 MiB committed memory, 20 seconds user CPU, 30 seconds wall |
| Detector tree | 5 processes, 1,536 MiB job memory, separate from browser workers |
| Controller | 60 seconds per inspection plus up to 10 seconds for integrity recheck, cooperative I/O checkpoints |
| Output from parsers | 512 KiB UTF-8 text, 300 fragments, 400 structure notes |
| Pixels | 16 million per image or page, 48 million cumulative, 18,000 per dimension, 10 frames per image |

Workers run below normal priority. Pending exchanges check for cancellation roughly every 40 ms. Closing the job terminates its members. A crash or closed pipe can surface as parser failure, even when an OS budget triggered termination. The next file receives a new parser. Blocking kernel reads, process startup and cleanup can outlast cooperative deadlines. Limits apply per viewer and process tree. See [archive](ARCHIVE_SECURITY.md) and [PDF](PDF_SECURITY.md) for nested constraints.

## Remaining risk

**This is resource containment, not a sandbox.** Workers run as the current user. A compromised native parser could access that user's files, network or process resources and send malicious responses. The controller trusts installed worker code and parts of the response schema. There is no restricted token, AppContainer, virtual machine, DLL integrity monitor or outbound firewall policy. A local adversary could also replace dependencies, race a path check or inspect memory. Windows paging, crash collection, recent-file lists and security tools lie outside AIRLOCK's control. Do not open actively hostile material on a personal machine.

New activity directories use a protected DACL for owner rights, SYSTEM and administrators. Reparse store paths are rejected. Existing directories retain their ACLs. Use a private account directory and check permissions before operation. The program does not harden arbitrary pre-existing directories. A stronger build should test an [AppContainer boundary](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation) with explicit model and DLL access, capability restrictions, validated IPC and adversarial filesystem tests. It may require changes to packaging and OCR resource discovery.

[Robustness tests](evidence/phase5/parser.txt) exercise real job setup, forced worker loss, restart, timeouts, unsafe members, XML, literal text, metadata-only history, deletion, cancellation and changed input. A Python audit hook checks socket and subprocess events during the fixture ZIP/XML path. Sampling and source review cannot rule out transient native network calls. See [audit](SECURITY.md) for residual findings.

## Malware tools considered

[YARA](https://yara.readthedocs.io/en/stable/) can match binary patterns using local compiled rules on Windows. It introduces rule provenance, scanning time, false positives and native parsing surface. [ClamAV](https://docs.clamav.net/) provides signature and archive scanning, with Windows binaries, substantial definition storage, memory, startup and update requirements. Neither supplied an evaluated privacy-detection gain for this corpus. Neither runs in AIRLOCK. Active content indicators do not diagnose malware.
