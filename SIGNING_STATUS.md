# Signing status

The AIRLOCK release candidate is an unsigned experimental local-test build. No authorized AIRLOCK code-signing identity was available for this run. The build tool itself came from the pinned official Inno Setup release and authenticated as Pyrsys B.V. Windows signing and reputation settings stayed at their workstation defaults.

Windows Authenticode verification reported the final Setup and launcher unsigned, as well as CPython's application executables, its core DLL and both compiled Go executables. The packaged Tcl and Tk DLL signatures verified as valid. SignTool was unavailable in the checked SDK and command locations.

Authorizing release requires a trusted publisher identity, supported executable signatures, an RFC 3161 timestamp, and verification of signer identity, chain and timestamps on the distribution channel and a clean Windows host. The local SHA-256 list identifies exact bytes. Public binary distribution remains blocked. [Microsoft SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool), [Inno download verification](https://jrsoftware.org/inno-setup/downloads/verify)
