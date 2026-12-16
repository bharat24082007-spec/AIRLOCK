# Windows signing feasibility

Authenticode verification on this workstation reported `NotSigned` for the managed desktop venv Python launcher, the rebuilt Go bridge and the rebuilt Gitleaks executable. No release signing was performed.

For installer qualification, define the permitted Windows publisher and certificate policy, sign the distributable binaries and installer with an authorized code-signing identity, and timestamp signatures from the release pipeline. Verify signer identity, chain, timestamps and file list on a clean machine. Sign a versioned manifest over the deployed inventory and bind it to authenticated build provenance. Track license notices alongside signed artifacts. Avoid judging publisher authenticity by a local self-generated manifest. No SmartScreen, Defender or security-feature changes are needed for this development branch. [Microsoft SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool)
