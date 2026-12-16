# Desktop accessibility

## Phase 12 status

LIVE and CONTROL present status text for connection state, worker health and remaining release gates. The Windows harness opens routes and works with real Tk controls. Its keyboard check dispatches toolkit events and observes focus restoration. Physical keyboard navigation, contrast modes, display scaling and screen-reader output need separate manual assessment.

For a manual pass, start CONTROL in a synthetic session and traverse the navigation and actions using Tab and Shift+Tab. Use Alt+Left or Alt+Right to switch workspaces and Escape to leave each dialog. Test native file pick and save with the keyboard, bring focus back to the initiating button, and confirm cancellation and retry are discoverable. Repeat with Windows Contrast themes and Narrator. Record each control name, role, focus order, security message and error recovery. Mark unavailable checks separately.

Workspace buttons are reachable using Tab. Alt+Left and Alt+Right switch routes and move focus to the selected navigation button. Forms and file inspection use labelled controls, scrollable outputs and visible text for status. The vision workflows retain exact coordinate entry alongside drag redaction. Approval dialogs arrive before transformation and publication.

The desktop automation uses real Tk controls and window routing. A dedicated Narrator or NVDA audit, high-contrast theme verification, magnification and high-DPI review remain pending. No screen-reader conformance level is claimed. PURIFY's existing PDF raster export loses searchable text and may reduce accessibility, with warnings required before approval. [PDF limitations](PDF_REDACTION.md)
