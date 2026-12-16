# Phase 12 Windows scope

FORTRESS retains all seven role identities and adds per-installation admission. One versioned pointer selects all four worker images. The latest access-only run used bounded framing and access probes. The earlier shared-section and package-state findings continue to block full containment. [Worker resource evidence](WORKER_RESOURCE_ISOLATION.md) · [Runtime generation](ATOMIC_RUNTIME_UPDATES.md)

# Phase 10 Windows scope

VAULT uses a separate native connection and process through the installed AIRLOCK host. The same Gitleaks and Presidio workers receive scan text within the existing AppContainer architecture. No unrestricted scanner fallback. Separate connections allow an ordinary paste and a composer scan to proceed independently, with shared audit storage and machine resources. The file-host protocol and four file worker identities remain separate.

The Phase 9 access and resource probes were repeated with all seven identities and did not establish shared-section or package-state containment. Windows 11 Home Single Language build 26300 reported a hypervisor present. Sandbox and Hyper-V launch tools were absent from the resolved command paths. These observations do not establish that a disposable VM can be provisioned on this installation. No Windows features, firewall settings or privileged components changed. An aggregate job budget would constrain the scope of tested private memory. CPU caps can control scheduled CPU use. Neither observation establishes a bound on all pagefile-backed shared sections. A bounded disposable VM with networking disabled remains a candidate for a separately authorized lab. See [job CPU control](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_cpu_rate_control_information) and [Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-overview).

Per-image inventory and atomic marker publication remain. Built extension and installed host require the same version at open. A live policy change invalidates approvals. Mixed-version runtime images, ACL drift, artifact signing, global rollback and obsolete package cleanup remain outside the qualified lifecycle. Reinstall from reviewed sources to recover. No automatic deletion of profile directories.

## Earlier security measurements

# Phase 9 · Gate E incomplete

[Access probes](evidence/phase9/isolation.txt) ran with positive controls on both loopback and a private interface of this machine. All seven worker identities read their dependency and denied all seven other tested operations. Malformed IPC, deadline termination and parser recovery passed. No evidence about unrestricted internet routing, every Windows namespace, packaged app grants or another account.

[Budget probes](tests/budget9.py) use a disposable interpreter copy under the actual launcher identities, including both Go roles. The probe does not exercise allocation code inside the Go binaries. It grants RX on the disposable copy only. A dedicated Go allocation probe failed to build with access denied. No security setting changed. An early LocalState path did not exist. The final test used the actual per-profile AC directory and a uniquely named synthetic marker, then removed it.

[Every identity](evidence/phase9/allroles.txt) accepted small private commit, refused 1,537 MiB private commit and **mapped a 1,537 MiB pagefile section** despite the 1,536 MiB job limit. The unrestricted positive control could do both and see the sentinel file handle. Workers did not inherit that extra handle. Two simultaneous busy jobs per identity signaled startup and were terminated, followed by successful relaunch. Each fresh process could read the synthetic marker from the previous one. Do not place secrets in package state. A single sentinel cannot certify all handles. This is bounded private allocation failure and CPU load, with no attempt to exhaust system memory or saturate the workstation.

Microsoft documents [job commit limits](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information) and [file mapping](https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-createfilemappingw). A [CPU hard cap](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_cpu_rate_control_information) could limit processor time but cannot bound all shared memory. Next measure an aggregate job budget and a disposable VM with explicit memory limits, networking disabled, no profile shares and narrow brokered IPC. [Windows Sandbox defaults](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file) include networking. Availability on this edition and stronger containment remain unverified.

## Dependency integrity

The installer stages new UUID-named images, rejects redirected entries and records all copied file digests before changing each marker. Re-reading the inventory verified 1 bridge, 1 CLI, 5,941 NLP and 1,349 file runtime files. [Drift and interruption test](tests/test_inventory.py) exercises changed and additional files and failure before marker publication. OCR has an extra pinned launch digest. The existing Python, Go and module checks still apply.

The inventory and marker are mutable by the owner. Whole-image audit is explicit and checks file content, excluding ACL drift, runtime-loaded system DLLs and signatures. Copy-time hashes alone cannot authenticate transitive DLL origin. Marker replacement is per image. An interruption can leave versions mixed and orphan profiles. No supported automatic rollback, signing, obsolete-profile deletion or immutable image guarantee. Stop all workers and reinstall the prior reviewed source if necessary. Do not delete package folders or modify account ACLs manually. Managed signing and a privileged immutable installer need independent design.

## Historical scope and lifecycle

# Windows isolation and deployment

## Scope and decision

On Windows 11 x64 build 26300 the Phase 7 low-integrity parser, build, preview and verifier probes could read an unrelated generated file and reach loopback. Each denied writes and child creation. The detector allowed reads, writes, children and loopback. UI flags were 7 for the four restricted jobs and 0 for detection. Dependency reads succeeded. Job limits and low integrity alone did not address these observations.

Use Windows [AppContainer profiles](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer) and [process creation attributes](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute) for a package identity with zero requested capabilities. A separate local account would require credential and service management. A VM would add startup and transfer overhead. Neither alternative was benchmarked. No elevation, loopback exemptions, shared home-directory grant or firewall modifications are required.

1. [Setup](scripts/stage.py) copies new versioned images under `%LOCALAPPDATA%\AIRLOCK-Tools-v1`. There are separate images for the Go bridge, CLI, NLP and file runtime. Four file SIDs share read/execute permission on the file image. Other profile grants are image-specific. Copies are hash-compared and reparse sources rejected. A small current marker is replaced per image after copying.
2. [Launcher](engine/container_win.py) fixes the executable, working directory and minimal environment. The only inherited child handles on its explicit list are input, output and null stderr. It creates the process suspended with the package SID, assigns a kill-on-close one-process job, checks TokenIsAppContainer, package SID and zero capability entries, then resumes. Failure closes resources and refuses the operation. Python starts isolated with `-I -B -S` and explicit local packages.
3. Input is sent only after launch checks. File workers receive bounded bytes without original paths. The controller owns identity and publication. Runtime nonce checks reject stale replies. Model and binary launch failure cannot fall back to an unrestricted detector.

## Observed access and resource limits

[Actual results](evidence/phase8/budget.txt) from [isolation.py](tests/isolation.py) and a [test-only substitute](tests/probe_windows.go) use the same token and job launch configurations. Seven unrestricted controls succeeded on every operation, including a byte read from the role dependency, generated file read, new file creation, modification, unrelated directory enumeration, child process, loopback and private-interface TCP. Each isolated run could read the dependency and failed every other operation. Both ephemeral servers were on this computer. These are connection attempts with no application payload. No third-party destination, internet routing, IPv6 or remote LAN host was tested.

|Role|Dependency probed|Denied checks|Private commit over limit|
|---|---|---:|---|
|Parse|English OCR data|7/7|Refused|
|Preview|English OCR data|7/7|Refused|
|Build|English OCR data|7/7|Refused|
|Verify|English OCR data|7/7|Refused|
|Presidio|NLP entry point|7/7|Refused|
|Gitleaks bridge|Bridge executable|7/7|Shared detector job configuration only|
|CLI|CLI executable|7/7|Shared detector job configuration only|

A first Go memory-test build returned access denied and produced no valid result. A separate Python control tested small and 1,537 MiB private allocations without writing those pages. The unrestricted control succeeded and the five tested profiles refused the large request with Windows error 1455. A pagefile-backed shared section of the same size **mapped successfully** in each. This is a resource-exhaustion risk. Private commit limits are not a bound on all mappings. The two Go identities were not separately exhausted. No per-role CPU saturation test. File decoder and detector framing tests, forced deadline and fresh parser recovery in 522 ms passed. The substitute adds read/execute permission only to its disposable binary. Functional tests load the actual dependencies separately.

The tested access properties passed. Gate C remains incomplete for the full requested isolation qualification. These probes cannot certify every path or prevent a worker from returning plausible but false results. Standard [AppContainer isolation](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation) still permits package state, Windows resources and ACLs granting broad app-package access. No LPAC, process mitigation policy, encrypted memory, read-only package state, hostile kernel defense or exhaustive egress test. An adversary with the user's authority can replace the controller, dependencies, markers or policy.

## Lifecycle

Run both setup scripts with workers stopped. Never rotate images during a benchmark or scan. Updates require rebuilding and reopening the extension, native hosts and file UI. The marker switch is per image, with no cross-component transaction. A loader checks bridge and CLI hashes, the Python executable and core DLL against local digests and selected modules against source. The dependency locks and setup checks matter. Transitive DLLs, standard library, OCR data and models are not all rehashed on every launch. The runtime search path and the installation owner remain trusted.

Updates can leave older images, Windows package profiles and private package data. Unregister hosts and close processes before removal. Inventory only the exact installation's recorded GUID names. Retire verified obsolete profiles through Windows DeleteAppContainerProfile and remove only their corresponding images and markers. Deleting the checkout does not remove profiles. There is no automatic garbage collection or complete uninstaller. No AIRLOCK signing identity or signed release. A future package should verify a signed immutable manifest, versioned ACLs, native DLL dependencies and rollback before switching the entire installation together.
