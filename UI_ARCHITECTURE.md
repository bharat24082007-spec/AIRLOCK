# PRISM UI architecture

`desktop/main.py` owns the workspace shell, local jobs, cancellation and the native controller client. `desktop/prism.py` supplies visual tokens, named fonts, focus treatment, the app mark and window-local command selection. `xray/app.py` and `xray/purify_ui.py` retain the operational file and comparison paths. `desktop/composer.py` owns editor-local state.

The UI dispatches to the fixed private pipe. The controller owns policy, current operation identity, independent verification and exclusive publication. Worker responses continue through the existing framed protocol and request IDs. File and composer activity write fixed stage metadata. Tk paints preview pixels in the application process. Each comparison retains at most two page previews and corresponding display images. UI resizing changes display scale, while redaction bounds remain in original image coordinates.

The tested prototype was the live Overview, followed by the same styles in all ten routes. Tk keeps existing native file pickers, the locked Explorer drop bridge, worker compatibility and the packaged Windows runtime. A migration would add a second presentation/runtime bridge and require new preview, keyboard, DPI, accessibility, deployment and security evidence. Human Narrator qualification remains open. [Framework baseline](FRAMEWORK_SELECTION.md)

The Expo window launches the same backend with the fixed `--expo` mode and a fresh private pipe. Its request allowlist selects only bundled inputs, fixed synthetic output names and local operations. Readiness, progress and results come from the running controller. Rendering and key handling run on Tk's event loop. OCR, verification, inventory rechecks and publication run off that loop. [Expo scope](EXPO_MODE.md)
