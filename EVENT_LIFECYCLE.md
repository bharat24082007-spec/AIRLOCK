# Paste and audit lifecycle

## Submission receipts

A submit action owns one UUID. After ALLOW the row remains intercepted until the user repeats the checked gesture (released), cancels, or invalidates the content. WARN can end in allowed_once after explicit review and confirmation. Sanitized means a verified replacement was inserted into the editor. No state proves transmission. A worker stop may leave an intercepted row. A later user attempt always gets a new scan. See [controlled evidence](COMPATIBILITY_REPORT.md).

1. Capture a qualifying user paste and cancel browser insertion. Bind a random action UUID to the current script generation, origin, URL, navigation entry, original element, selection endpoints and prior value. The worker associates the UUID with the browser-assigned tab, frame and document. No arbitrary destination comes from page script.
2. Ask the local host to scan, or send a metadata-only reject if the field or clipboard cannot be represented. After 300 ms a progress card allows cancellation. The port queues at most eight outstanding messages. Work already accepted can still complete after cancellation. A revoked generation cannot edit the page.
3. Run custom, Gitleaks and Presidio checks in parallel. Redact joined spans, reject literal survival and scan the candidate with the same required engines. Timeout, missing evidence or failed verification gives no unchecked insertion. SQLite commits the decision before a positive reply.
4. Verify the request UUID and action UUID separately. Recheck generation, active element, focus, selection, URL, navigation identity and value. Blur, relevant mutations, another input, lost connection, navigation and target replacement can invalidate the edit. A newer paste supersedes its predecessor. Revalidation compares the final selection, so a change restored between observations may be invisible.
5. Clean data can be inserted immediately. BLOCK and SANITIZE allow cancel or an available verified replacement. WARN additionally offers **Review findings → Allow once**. The warning shows only categories, a hidden placeholder and rule names. Choices require trusted clicks and expire after 30 seconds. Page hide dismisses pending UI. No raw override for a block, rejection or incomplete scan.
6. Report the observed edit separately. A known event has at most one durable row. Duplicate acknowledgments cannot overwrite a conflicting result.

| Policy | Initial state | Permitted final receipt |
| --- | --- | --- |
| ALLOW | intercepted | inserted, stale, cancelled, insert_failed |
| BLOCK or SANITIZE | blocked | sanitized if available, cancelled, stale, insert_failed |
| WARN | blocked | same plus allowed_once |
| Error or unable to verify | blocked | no insertion transition |

The warned flag is independent. The activity view can show the initial state before a choice. A page unload, closed window, suspended worker or missing receipt can leave it there. An intercepted row lacks proof of insertion. A failure before commit can leave no event. A policy result and a final edit are separate facts. Browser session counters measure attempts, initially stopped attempts and incompletes, excluding metadata-only rejects and diagnostic probes. They can differ from history across restarts or deletion.

The monitor reads the latest 25 retained events every 1.5 seconds while visible. A health check runs on opening, returning to the page, manual recheck and periodic refresh. It tests real recognition and clean rescanning separately from session paste timestamps. A displayed check describes the last observation. A later crash can precede the next refresh. Confirmed retention changes immediately trim old rows. Deletion also removes verification records. Deleting during a pending edit can prevent its receipt from being recorded.
