# Installer architecture

Inno Setup 7.1.1 provides a resizable Unicode wizard, native shortcuts, disk-space checks and per-user uninstall registration. Setup selects lowest privileges and uses an x64-compatible process. The observed operating system was Windows 11 x64. MSI and WiX support per-user installation and offer MSI servicing semantics, with more authoring work for the AIRLOCK generation transaction. NSIS supports user execution levels and wizard pages with script-managed lifecycle. Inno is suitable for this small per-user experiment. Signing and accessibility require separate qualification for all three options. [Inno Setup](https://jrsoftware.org/inno-setup), [MSI installation context](https://learn.microsoft.com/en-us/windows/win32/msi/installation-context), [WiX package schema](https://docs.firegiant.com/wix/schema/wxs/package/), [NSIS reference](https://nsis.sourceforge.io/Docs/Chapter4.html)

| Location | Owner and purpose |
| --- | --- |
| `%LOCALAPPDATA%\Programs\AIRLOCK` | Default program directory. Contains Windows entry points, uninstaller and the atomic release selection. |
| `releases\r-<inventory digest prefix>` | Versioned code, private CPython, resources, extension and notices. Setup verifies the payload manifest and entries. |
| `releases\r-…\workers` | FORTRESS role images, separate AppContainer profile grants, generation inventories and worker selection. |
| `%LOCALAPPDATA%\AIRLOCK-Launchpad` | Installed-product policy, activity database and optional host manifests. Development copies keep their existing data paths. |
| `%LOCALAPPDATA%\AIRLOCK-Launchpad\operations` | Expo-owned temporary directories and separate synthetic ledgers. Worker admission and Windows package state also use their existing runtime mechanisms. |
| User-selected destination | Verified exports are published through the existing exclusive-output and approval path. |
| Windows temporary directory | Setup log or the destination supplied with the installer log option. Keep installation logs private. |

The Windows GUI-subsystem launcher uses the Windows-provided .NET Framework on Windows 11. Its desktop route starts the bundled Python GUI using a fixed script and an explicit working directory. Two host entry points select the existing, separate protocol implementations. Default paths inherit the account's Windows ACLs. This design assumes the installing account and the OS can be trusted.
