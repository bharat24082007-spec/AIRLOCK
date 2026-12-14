# GATEKEEPER · 0.7.0-dev

GATEKEEPER starts from **Protected file selection** in the AIRLOCK extension popup on the configured website. It opens an AIRLOCK-owned tab with a normal file picker. The tab holds the original snapshot until local checks finish.

![Protected picker showing two synthetic files with the same name and different policy decisions](evidence/phase7/gatekeeper.png)

1. Install the extension, detector and X-Ray runtimes. Re-register the native hosts and reload the extension and website after upgrading. [Installation](MANUAL_VERIFICATION.md)
2. Open the protected picker. Its heading shows the observed destination. Choose up to six files, at most 4 MiB individually and 8 MiB in total.
3. Check each result for detected type, scan completeness, masked detector and rule labels, SHA-256 and policy. Remove unwanted rows. Cancel closes the operation. A failure requires a fresh selection.
4. For suitable material, open the sanitization options, select the removals and approve the transformation. The result is eligible only after PURIFY verification, X-Ray reinspection and the destination policy all pass. File X-Ray and PURIFY remain available for visual comparison, zoom, several pixel rectangles and an independent local export. Select those exported bytes afresh if you plan to share them.
5. Select the eligible copies and approve the exact membership. The loopback adapter attaches approved copies to the test page. Ordinary builds expose an explicit **Save approved copy** action for one file, followed by manual sharing. The recipient can receive it immediately on attachment.

ChatGPT guest testing approved and saved the generated file locally. The attachment control required sign-in. An authenticated attempt timed out waiting for readiness. [Live qualification evidence](INTEGRATION_MATRIX.md)

A completed release means the isolated adapter assigned the approved snapshot to its checked input. The extension cannot infer delivery from that action. Controlled receipt evidence comes from the independent test server. [Boundaries](UPLOAD_ENFORCEMENT_BOUNDARIES.md) · [Approval](FILE_APPROVAL_MODEL.md) · [Protocol](FILE_TRANSFER_PROTOCOL.md)
