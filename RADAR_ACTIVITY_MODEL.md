# RADAR activity model

RADAR reads the existing SQLite database using short read-only connections and bound filter values. Filters cover UTC date, action, recorded origin, category, enforcement and verification. The latest 100 matching rows show provenance and recorded latency. A new installation has empty history. A retained count is a database count and decreases after retention or an authorized clear in the existing browser tools.

| Recorded value | Interpretation |
| --- | --- |
| `inspect/complete` | Inspection completed, with the actual result and integrity shown separately. |
| `inspect/started` | Start exists without a terminal update. The operation may be active or interrupted. |
| `paste/blocked` and `submit/blocked` | Recorded policy/enforcement blocks. |
| `purify/verification_passed` and `composer/verified` | Selected removal verification only. |
| `purify/output_exported` | Verified copy passed disk reopen and publication returned successfully. |
| `composer/copied`, `save_requested`, `receipt_requested` | Local handoff stages. Save and receipt retain the historical vocabulary. |
| `upload/released_to_page` | Attachment release to the controlled page. Network delivery requires receiver evidence. |
| `desktop_share/manual_copy_exported` | A strictly reviewed verified copy was saved for manual sharing. |

Stages measure different intervals. PURIFY stores elapsed time since operation start per stage and VAULT stage events have no operation latency. Aggregating those as individual action durations would be misleading. The database has no document-name or raw matched-value filter. Old schemas may lack verification rows. Schema migration, data corruption and any database contention are tested and reported separately as available.
