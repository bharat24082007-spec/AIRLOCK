# Desktop accessibility

## Phase 13 Windows observation

The actual 0.13.0-dev Tk window exercised ten routes, synthetic in-toolkit Alt+Left/Right and focus restoration, long scrollable research text, non-color runtime status text, and failed controller recovery. LAB and CONTROL rendered the same versioned research record; CONTROL rechecked live health separately. Scripted dialog decisions and real Tk widgets provide regression coverage for these actions. Physical keyboard-only task completion, accessible control names via UI Automation, Contrast theme colors, scaling, physical dialog focus and Narrator output remain unqualified. [Synthetic harness](tests/desktop_e2e.py) · [Human protocol](USABILITY_STUDY_PROTOCOL.md)

Phase 14 should prioritize visible focus at all scales, named native controls and explicit status text before presentation work. Test keyboard-only file pick, dialog dismissal and focus return, then compare UI Automation and Narrator readings on one limited Tk screen before deciding whether to replace toolkit controls. Long findings and previews need text navigation, wrapping and preserved context at magnification.

## Phase 12 status

LIVE and CONTROL present status text for connection state, worker health and remaining release gates. The Windows harness opens routes and works with real Tk controls. Its keyboard check dispatches toolkit events and observes focus restoration. Physical keyboard navigation, contrast modes, display scaling and screen-reader output need separate manual assessment.

For a manual pass, start CONTROL in a synthetic session and traverse the navigation and actions using Tab and Shift+Tab. Use Alt+Left or Alt+Right to switch workspaces and Escape to leave each dialog. Test native file pick and save with the keyboard, bring focus back to the initiating button, and confirm cancellation and retry are discoverable. Repeat with Windows Contrast themes and Narrator. Record each control name, role, focus order, security message and error recovery. Mark unavailable checks separately.

Workspace buttons are reachable using Tab. Alt+Left and Alt+Right switch routes and move focus to the selected navigation button. Forms and file inspection use labelled controls, scrollable outputs and visible text for status. The vision workflows retain exact coordinate entry alongside drag redaction. Approval dialogs arrive before transformation and publication.

The desktop automation uses real Tk controls and window routing. A dedicated Narrator or NVDA audit, high-contrast theme verification, magnification and high-DPI review remain pending. No screen-reader conformance level is claimed. PURIFY's existing PDF raster export loses searchable text and may reduce accessibility, with warnings required before approval. [PDF limitations](PDF_REDACTION.md)
