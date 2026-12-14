# Chrome, Edge and live-site verification

## Phase 7 protected file selection

Run `.\scripts\setup-xray.ps1` before registering the native hosts. Re-register with the same appropriate site and browser choices after an upgrade. The script installs the separate file protocol host when the X-Ray runtime is present. Reload the extension and tab in the disposable browser profile. To configure Drive, set `$env:AIRLOCK_SITE = "drive"` before the build and pass `--site drive` when registering. No Drive upload adapter is qualified.

Open AIRLOCK from the configured destination tab and choose **Protected file selection**. Confirm the displayed destination and check each file's result. The production build offers **Save approved copy** for one eligible file at a time. Inspect the saved copy before choosing it in an official website picker. Verify authorization first because selecting a file may transmit it immediately. Follow the [user workflow](GATEKEEPER.md) and [lab procedure](UPLOAD_BENCHMARK_REPORT.md).

Use synthetic data only. Work in a new, unsynced browser profile or an isolated Windows test account. Browser registration is per Windows user and the two browsers share one host installation. Do not overwrite an existing active deployment for this test. No administrator access, remote debugging flag or security policy change is required. If managed policy forbids sideloading, stop and record the constraint.

## Getting started

Set up the host and extension together using **Install** below. Select one website in PowerShell. Keep the default ChatGPT choice for the first run. Use an unsynced test profile and leave other browser profiles closed. No account details are needed by AIRLOCK.

After installation open the toolbar shield, then **Activity & settings → Qualification assistant**. Choose **Open selected site**. Return to the assistant, check readiness, choose **Safe paste** and press **Start check**. Copy the displayed sample and paste once into the blank linked editor. Return to see its local receipt. Use the [step-by-step workflow](LIVE_QUALIFICATION.md) to test cancellation and redaction and export the report. Leave submission pending without separate send permission.

## Troubleshooting

* No registration or scanner. Check the selected browser, run the status command, close only the test browser and repeat the host registration for the same website. Restart the browser and use **Check again**.
* Editor unavailable. Check the exact site, reload the tab, open one blank composer and close other draft windows. A challenge, changed editor or ambiguous match leaves the capability unavailable.
* Scanner connected but no Send match. An empty composer may hide Send. Other editors may have no supported action. Check [coverage](PROTECTION_COVERAGE.md) and never rely on an unverified action.
* No matched sample. Use the tab opened by the assistant, exact text and selected action within two minutes. After a worker restart, recheck health and arm a new trial.

## Quick check after installation

Use a separate authorized test account and a blank composer. Open AIRLOCK, check the exact site and wait for Ready. Paste `const apiKey = config.publicKey;` and verify it appears once. Clear it. Paste `my password is LabNeverLive!7` and verify that the original never appears. Review the masked category, decision, destination and sources. Cancel and repeat with Insert redacted. Expect `my password is [REDACTED]` and a sanitized receipt. Never submit. Use only the synthetic text here. If the editor autosaves, obtain permission to create an artificial draft first.

Record the browser version, app, date and visible results without any personal content. Use the full checklist below for menu Paste, scanner failure and application-specific qualification. A missing listener, login redirect or challenge leaves the row pending. Do not try to defeat an access control.

## Install

From the repository root in PowerShell 7 with Python and Node 24 installed, choose one entry. The same choice must be used for the distribution build and the host.

| AIRLOCK_SITE | Destination | Intended field |
| --- | --- | --- |
| chatgpt | https://chatgpt.com | New chat composer |
| gemini | https://gemini.google.com | New prompt editor |
| claude | https://claude.ai | Chat composer, outside sign-in |
| gmail | https://mail.google.com | Blank draft body, no recipients |

```powershell
$env:AIRLOCK_SITE='chatgpt'
$browser='chrome'
npm.cmd ci --ignore-scripts
npm.cmd run build
.\scripts\setup.ps1
python -I -B scripts/airlock.py status
python -I -B scripts/register.py install --browser $browser --site $env:AIRLOCK_SITE
python -I -B scripts/register.py counts --browser $browser
```

For Edge set `$browser='edge'` before registration. Use a local ASCII Python path and avoid percent signs in paths. Check CLI status for all three detectors and the installed model. Installing over an older AIRLOCK preserves its policy and events. Inspect custom policy before reuse. A fresh database starts empty.

1. In the separate profile open `chrome://extensions/` or `edge://extensions/`. Enable Developer mode. Choose **Load unpacked** and select the generated `dist` directory. Verify ID `nbdhakpclohjibjoenceeobmlnocbhap`, version 0.4.0-dev, native messaging, local storage, active-tab access and exactly the selected site. Do not enable incognito. See [Chrome loading instructions](https://developer.chrome.com/docs/extensions/get-started/tutorial/hello-world) and [Edge sideloading](https://learn.microsoft.com/en-us/microsoft-edge/extensions/getting-started/extension-sideloading).
2. Pin AIRLOCK. Open or refresh the selected site. Follow ordinary sign-in only when authorized. Do not paste into login fields. Stop at a challenge or restricted account. Do not try to work around it.
3. Click the toolbar icon. Check the exact origin, enabled state, **Ready**, the three detector results, registration, policy, database and **Safety probe**. A Ready result confirms the scanner and listener at that instant. Check the [field boundaries](BROWSER_PROTECTION.md). The site still requires this test.
4. Switching sites requires closing all test browser processes using this host, changing `AIRLOCK_SITE`, rebuilding, repeating registration, reloading the extension and refreshing the site. All registered browsers use the same host origin. Reset the shell choice after building with `Remove-Item Env:AIRLOCK_SITE`.

## Harmless verification checklist

Use local [fixture testing](TESTING.md) if the website could upload drafts and you lack permission for even synthetic content. On a live service use only an authorized test account. Never press Enter to send, click Send, add recipients or attach files. The site may transmit as you edit.

1. Paste `Garden notes for Monday` using Ctrl+V. Expect one edit, matching visible text and an inserted receipt. Undo or clear it manually.
2. Paste `Contact fixture-check@example.invalid`. The editor should remain unchanged and a warning should identify email. Review findings. Confirm the original is hidden. Choose **Cancel** and inspect the cancelled receipt.
3. Repeat the paste. Choose **Insert redacted**. Expect `Contact [REDACTED]` with a verified sanitized receipt. Check actual editor state after moving focus and returning. A visible DOM edit can differ from the app's draft.
4. Paste `password=fixture-only` into the same message editor, never a password control. Expect a block with no raw override. Cancel. Optionally test the ambiguous `order #8123456791` and inspect the review-only **Allow once** choice. Use Cancel to avoid sharing the original.
5. Repeat with Shift+Insert and the browser's native right-click Paste. Record each path separately, including unsupported paths. Also try replacing selected words and navigating to a new draft while a scan is pending.
6. Inspect **Activity & settings**. Compare origin, time, masked categories, detectors, policy, enforcement, duration and verification. A diagnostic check should create no event. Cancel or delete synthetic drafts in accordance with account policy.
7. For a failure check **only on the dedicated Windows test account**, close all test browsers to release native ports. Run `python -I -B scripts/register.py unregister --browser $browser`. Edge may find an existing Chrome registration. Use a clean lab account with no fallback registration. Reopen the browser, refresh the site and use only the benign phrase. Expect **Unavailable**, a stopped paste and no invented row. Close the test browser, repeat the install command, restart and check readiness and recovery. Never delete a shared registration to force failure.

Record date, browser and extension versions, origin, editor, gesture, visible result, event ID if available locally, decision and discrepancies. Record no pasted values, personal URLs or account details. Stop on unexpected insertion. Keep site status pending until results have been reviewed.

## Remove

Use **Delete event history** first if you want the shared local history cleared. Remove AIRLOCK in each test browser's extension manager, close affected tabs and close the test browser instances. Unregister each browser that you installed.

```powershell
python -I -B scripts/register.py unregister --browser chrome
python -I -B scripts/register.py unregister --browser edge
```

This retains files and settings. Confirm the relevant HKCU native host entries are gone. For full cleanup after retirement, see [local state and removal](PRIVACY.md).
