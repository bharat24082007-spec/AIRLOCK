# PRISM design system

AIRLOCK uses an original aperture mark and the tagline “Inspect. Refine. Control.” The mark is rendered by `emblem()` for the shell and Windows title bar. The checked-in icon uses the same geometric drawing.

| Role | Dark | Light | High contrast |
| --- | --- | --- | --- |
| Window | `#0B1118` | `#EDF3F5` | `#000000` |
| Navigation rail | `#101B25` | `#E3ECF0` | `#000000` |
| Surface | `#16232F` | `#FFFFFF` | `#080808` |
| Raised or selected | `#233647` | `#D5E6EB` | `#232323` |
| Main text | `#EDF4F8` | `#132635` | `#FFFFFF` |
| Supporting text | `#A7B5C3` | `#455C70` | `#F2F2F2` |
| Primary action and focus | `#46D7B3` | `#066452` | `#6EFFD0` |
| Attention | `#E5B96A` | `#794400` | `#FFDF70` |
| Refusal | `#FF8998` | `#A1203B` | `#FFA6B1` |

Segoe UI is the Windows text face. Named fonts carry 9–10 pt labels and actions, 12 pt section titles, 18 pt metric values, 26 pt workspace titles and 32 pt Expo titles. The large-text control adds two points to named styles. Typical gaps are 4–8 px inside a control group, 12–16 px inside a surface and 20–28 px around the main views.

Primary buttons are filled. Secondary buttons and fields retain visible focus, including on the selected navigation row. Table headers name their columns. Findings expose masked values and expandable provenance. Colors reinforce explicit status text. Export and verification use different actions. Native pickers and confirmation dialogs remain Windows-owned. Help is available with F1 and from the command palette. Processing uses a moving status bar when completion percentage is unavailable.

Themes and large text are session preferences. The classic standalone X-RAY entry point retains its existing appearance and launch contract.
