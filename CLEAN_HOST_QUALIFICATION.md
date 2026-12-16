# Clean Windows host qualification

Independent clean-host qualification is pending. The available host is Windows 11 Home Single Language x64, with development tooling already present. The installation session ran at Medium integrity. No authorized disposable Windows guest was identified.

Microsoft lists Windows Sandbox support for Pro, Enterprise and Education editions. The available Windows Home edition is outside that support. [Windows Sandbox requirements](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/)

A clean-host run needs a disposable Windows 11 x64 guest with a Standard User account and no development tooling, a reviewed installer carried in separately, and a repeatable snapshot. Record installation, actual shortcuts, readiness, offline inspection, optional browser registration in disposable profiles, upgrade, rollback and uninstall. Keep privileged features and host configuration outside that run.
