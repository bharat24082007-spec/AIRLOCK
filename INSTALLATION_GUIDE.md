# Install AIRLOCK on Windows

1. Obtain the local experimental `AIRLOCK-0.15.0-dev-x64-Setup.exe` and verify its SHA-256 against the accompanying checksum record. This build is unsigned. Use only the package obtained for this controlled demonstration. [Signing and scope](SIGNING_STATUS.md)
2. Run Setup under the account that will use AIRLOCK. Review the experimental disclosure and choose the default per-user location or an empty local folder. Keep the recommended free space shown by Setup.
3. Optionally select the desktop icon or Start Menu Expo shortcut. Leave browser integration unchecked for desktop-only demonstrations.
4. Start AIRLOCK from the installer completion page or the Start Menu. Wait for Overview and CONTROL to report runtime readiness. Review any degraded status before using the corresponding workflow. Use the bundled synthetic Expo fixtures.
5. Choose AIRLOCK Expo Mode from the Start Menu when selected, or open Expo from the desktop. It runs its own readiness check before enabling the demonstrations. Escape leaves fullscreen.

Browser integration is an opt-in native-host registration for Chrome or Edge. It uses the fixed AIRLOCK extension ID and the bundled ChatGPT origin configuration. Load the active release's `extension` directory manually using Load unpacked in an authorized disposable browser profile. This is a developer extension. Host registration, extension availability and a verified native connection are separate statuses in LIVE. Use the installed desktop for synthetic demonstrations. Real-site transfer needs its own authorization and qualification. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging), [Edge native messaging](https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/native-messaging)

If Setup or startup reports a missing component, close AIRLOCK and disconnect its browser hosts. Retry with the reviewed installer and retain the private Setup log if the problem repeats. [Upgrade and rollback](UPGRADE_AND_ROLLBACK.md), [uninstall](UNINSTALL_GUIDE.md)
