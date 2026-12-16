# APEX signing decision

The 0.16.0-dev Setup and AIRLOCK launcher remain unsigned and local. The Windows certificate store query found no code-signing candidates in the current-user or local-machine personal stores. SignTool was absent from command lookup and the inspected Windows SDK path. Publisher authentication remains pending. Preserve valid upstream signatures on the copied dependencies.

An authorized publisher can use Windows SDK SignTool with a trusted code-signing certificate and protected key, or a supported managed signing service. Identity eligibility, key protection and certificate issuance are service-specific. Obtain approval before using a signing identity or paid service. Sign AIRLOCK-owned files, apply an RFC 3161 timestamp, verify the expected identity and chain with Authenticode policy, then recalculate checksums and retest final signed bytes. [Microsoft SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/using-signtool-to-sign-a-file) · [Microsoft Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/concept-trust-models) · [CA/Browser Forum requirements](https://cabforum.org/working-groups/code-signing/requirements/)

# Signing status

The AIRLOCK release candidate is an unsigned experimental local-test build. No authorized AIRLOCK code-signing identity was available for this run. The build tool itself came from the pinned official Inno Setup release and authenticated as Pyrsys B.V. Windows signing and reputation settings stayed at their workstation defaults.

Windows Authenticode verification reported the final Setup and launcher unsigned, as well as CPython's application executables, its core DLL and both compiled Go executables. The packaged Tcl and Tk DLL signatures verified as valid. SignTool was unavailable in the checked SDK and command locations.

Authorizing release requires a trusted publisher identity, supported executable signatures, an RFC 3161 timestamp, and verification of signer identity, chain and timestamps on the distribution channel and a clean Windows host. The local SHA-256 list identifies exact bytes. Public binary distribution remains blocked. [Microsoft SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool), [Inno download verification](https://jrsoftware.org/inno-setup/downloads/verify)
