# Desktop accessibility

## Phase 16 APEX

The installed Tk harness exercised ten workspaces, three themes, larger text, the collapsed navigation rail, the command palette and focus restoration. It used real widgets and scripted affirmative dialog answers. The first PRISM run reached every Expo step, then failed its fullscreen check. The delivery retry verified F11 exit and Escape. Inno's delivery wizard exposed visible named controls to Windows UI Automation, including Next and Cancel. The earlier generic-pane observation remains the evidence for individual Tk accessibility names. Native Windows picker and save dialog traversal, system-scale combinations, human Narrator use and accessibility conformance remain pending. [APEX test record](FINAL_TEST_REPORT.md)

## Phase 14 PRISM

The Windows harness exercised command search entry, Escape and earlier Alt+Left/Right navigation through actual Tk events. It recorded focus restoration after palette dismissal and used Expo's fullscreen and keyboard bindings. Windows key injection opened and closed the palette with Ctrl+K and Escape. UI Automation exposed the top-level window title and generic panes for representative shell and focus elements. Individual control names and roles were absent from this observation. [Screenshots](SCREENSHOT_REVIEW.md)

Calculated contrast for the five checked foreground/background pairs ranged from 6.88:1 to 14.36:1 in dark, 5.54:1 to 15.48:1 in light and 12.63:1 to 20.03:1 in high contrast. The harness exercised larger text and checked that the VAULT Copy control fit at a 1075×620 client size. These are token and Tk layout checks. System Contrast themes and accessibility conformance remain unqualified.

Native dialogs remain available from the ordinary workflow. The automated approval/file-picker branches substitute synthetic user decisions and filenames. Physical completion of a native picker, Windows 100%, 125%, 150% and 200% scaling, and human Narrator review require independent evidence. Use the [study protocol](USABILITY_STUDY_PROTOCOL.md) with consenting independent participants and keep raw recordings private.

## Phase 13 Windows observation

The actual 0.13.0-dev Tk window exercised ten routes, synthetic in-toolkit Alt+Left/Right and focus restoration, long scrollable research text, non-color runtime status text, and failed controller recovery. LAB and CONTROL rendered the same versioned research record; CONTROL rechecked live health separately. Scripted dialog decisions and real Tk widgets provide regression coverage for these actions. Physical keyboard-only task completion, accessible control names via UI Automation, Contrast theme colors, scaling, physical dialog focus and Narrator output remain unqualified. [Synthetic harness](tests/desktop_e2e.py) · [Human protocol](USABILITY_STUDY_PROTOCOL.md)

Phase 14 should prioritize visible focus at all scales, named native controls and explicit status text before presentation work. Test keyboard-only file pick, dialog dismissal and focus return, then compare UI Automation and Narrator readings on one limited Tk screen before deciding whether to replace toolkit controls. Long findings and previews need text navigation, wrapping and preserved context at magnification.

## Phase 12 status

LIVE and CONTROL present status text for connection state, worker health and remaining release gates. The Windows harness opens routes and works with real Tk controls. Its keyboard check dispatches toolkit events and observes focus restoration. Physical keyboard navigation, contrast modes, display scaling and screen-reader output need separate manual assessment.

For a manual pass, start CONTROL in a synthetic session and traverse the navigation and actions using Tab and Shift+Tab. Use Alt+Left or Alt+Right to switch workspaces and Escape to leave each dialog. Test native file pick and save with the keyboard, bring focus back to the initiating button, and confirm cancellation and retry are discoverable. Repeat with Windows Contrast themes and Narrator. Record each control name, role, focus order, security message and error recovery. Mark unavailable checks separately.

Workspace buttons are reachable using Tab. Alt+Left and Alt+Right switch routes and move focus to the selected navigation button. Forms and file inspection use labelled controls, scrollable outputs and visible text for status. The vision workflows retain exact coordinate entry alongside drag redaction. Approval dialogs arrive before transformation and publication.

The desktop automation uses real Tk controls and window routing. A dedicated Narrator or NVDA audit, high-contrast theme verification, magnification and high-DPI review remain pending. No screen-reader conformance level is claimed. PURIFY's existing PDF raster export loses searchable text and may reduce accessibility, with warnings required before approval. [PDF limitations](PDF_REDACTION.md)
# LAUNCHPAD installer accessibility

The installer uses native Inno Setup wizard controls and the existing Tk desktop and Expo experience. Keyboard, focus visibility, UI Automation names and roles, Windows display scaling, contrast and human screen-reader qualification are separate checks. See the observed results in the [installer test report](INSTALLER_TEST_REPORT.md).

On the tested Welcome page, Windows UI Automation exposed named Next and Cancel buttons and the welcome and disclosure text. The workstation wizard passed navigation, a Next-to-Cancel focus movement and a confirmed installation cancellation. The installed Tk run passed keyboard workspace bindings, Ctrl+K, focus return, the larger text option, Dark, Light and High contrast themes, and fullscreen Escape. The test did not establish full system contrast or scaling coverage. Human Narrator qualification remains pending.

For an independent run, use Tab and Shift+Tab from Welcome through Finish, exercise shortcuts, cancel and recover, and verify each dialog name and action with Narrator. Repeat at supported Windows display scales and with Windows contrast themes. Record screen reader version, focus order, announcements and any keyboard traps. The existing PRISM Tk UI Automation limitations remain open.
