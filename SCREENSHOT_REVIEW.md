# PRISM screenshot review

These captures are actual Windows/Tk windows using synthetic inputs and private test stores. The before captures came from the verified Phase 13 checkout. The PRISM workspace captures exercise the running shell. Expo captures come from the same test session that verified and published both synthetic local copies.

| Workspace | Dark | Light |
| --- | --- | --- |
| Overview | [Dark](evidence/phase14/dark-overview.png) | [Light](evidence/phase14/light-overview.png) |
| LIVE | [Dark](evidence/phase14/dark-live.png) | [Light](evidence/phase14/light-live.png) |
| X-RAY | [Dark](evidence/phase14/dark-x-ray.png) | [Light](evidence/phase14/light-x-ray.png) |
| PURIFY | [Dark](evidence/phase14/dark-purify.png) | [Light](evidence/phase14/light-purify.png) |
| VAULT | [Dark](evidence/phase14/dark-vault.png) | [Light](evidence/phase14/light-vault.png) |
| GATEKEEPER | [Dark](evidence/phase14/dark-gatekeeper.png) | [Light](evidence/phase14/light-gatekeeper.png) |
| RADAR | [Dark](evidence/phase14/dark-radar.png) | [Light](evidence/phase14/light-radar.png) |
| POLICY | [Dark](evidence/phase14/dark-policy.png) | [Light](evidence/phase14/light-policy.png) |
| LAB | [Dark](evidence/phase14/dark-lab.png) | [Light](evidence/phase14/light-lab.png) |
| CONTROL | [Dark](evidence/phase14/dark-control.png) | [Light](evidence/phase14/light-control.png) |

Before and after [X-RAY](evidence/phase14/before-x-ray.png) · [PURIFY](evidence/phase14/before-purify.png) · [VAULT](evidence/phase14/before-vault.png) · [PRISM comparison](evidence/phase14/comparison.png)

Other states [High contrast](evidence/phase14/high-contrast-vault.png) · [Command palette](evidence/phase14/palette.png) · [Expo X-RAY](evidence/phase14/expo-x-ray.png) · [Expo PURIFY](evidence/phase14/expo-purify.png) · [Expo VAULT](evidence/phase14/expo-vault.png) · [Expo GATEKEEPER](evidence/phase14/expo-gatekeeper.png) · [Expo RADAR + CONTROL](evidence/phase14/expo-radar-control.png)

Review covered 1250×620 and 1320×680 Tk client areas, five 1920×1200 fullscreen Expo captures and a constrained large-text check. It focused on layout, scrollability, contrast, visible approval buttons, provenance and distinction between runtime and historical measurements. An early capture showed a misleading idle progress fill. The operation bar now appears during active work. Expo reclaims the preview space on text-only steps. One attempt produced blank window captures after leaving fullscreen. The final run captured each step in fullscreen and checked the capture pixels. Side-by-side previews preserve the scope and decision controls while showing differences. An interactive divider was considered for single-image comparison. Paired previews were used for this release, including non-image and multi-page review paths.
