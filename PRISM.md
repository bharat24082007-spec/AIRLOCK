# AIRLOCK Phase 14 · PRISM

PRISM updates the actual Windows desktop application to 0.14.0-dev. It retains native Tk, the pinned managed Python runtime, the private controller and the existing isolated workers. Use synthetic data in this experimental build. Production deployment remains blocked.

PRISM starts from the Phase 13 experimental commit `8f1e2de9fa6c4b54d65fa442f1f55f4ec0c9ad07`. The Phase 11 and 12 branches and the Phase 13 checkpoint retain their historical scope. Draft PR #1 retains its Phase 13 head and base. A future Phase 14 integration proposal should review the Phase 14 diff against the Phase 13 checkpoint and wait for the preceding integration decision.

| Topic | Evidence |
| --- | --- |
| Interface and workflows | [Design system](DESIGN_SYSTEM.md), [workspace guide](WORKSPACE_GUIDE.md), [command palette](COMMAND_PALETTE.md) |
| Framework and boundaries | [UI architecture](UI_ARCHITECTURE.md), [security review](SECURITY_REVIEW.md), [qualification matrix](PRODUCT_QUALIFICATION_MATRIX.md) |
| Controlled exhibition | [Expo Mode](EXPO_MODE.md), [presenter script](EXPO_DEMONSTRATION_SCRIPT.md) |
| Acceptance | [Regression and gates](UI_REGRESSION_REPORT.md), [performance](UI_PERFORMANCE_REPORT.md), [screenshots](SCREENSHOT_REVIEW.md), [accessibility](ACCESSIBILITY_REPORT.md) |

The latest internal detection challenge matched five of 22 labeled values and allowed 16 of 21 credential-bearing texts. An earlier selected-edit benchmark retained a deliberately undesignated value in 64 of 96 eligible outputs. Review all output. Independent human detection and usability, Windows shared-memory and package-state containment, and publisher signing remain separate release blockers. [Phase 13 record](PROVING_GROUND.md)

## Phase 15 installer recommendations

Keep one compatible worker generation per install and retain a reviewed previous generation for rollback. Package the PRISM icon and locked Tk runtime, sign the installer and executable entry points with a verified publisher identity, and exercise clean install, upgrade, rollback and removal in disposable Standard User Windows guests. Preserve local data during upgrades and make removal an explicit choice. Keep browser registration an explicit opt-in. Qualify installer UI Automation, Narrator, scaling and failure recovery before making accessibility or deployment claims. [Runtime lifecycle](ATOMIC_RUNTIME_UPDATES.md) · [Signing feasibility](SIGNING_FEASIBILITY.md)
