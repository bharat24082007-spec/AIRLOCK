# Approval and policy

An approval binds the operation, transfer IDs, digests, selected original or verified output, override flag, action, configured origin, live tab, document and policy version. Policy revision is SHA-256 over the version and exact configured rules. A receipt from PURIFY alone grants no upload. Only the live picker can request a release. The controlled adapter consumes its approval once and requests a final commit immediately before assigning files. Cancellation is available before that commit sequence starts.

| Result | Effect |
| --- | --- |
| ALLOW | Eligible for explicit approval |
| WARN | Requires a separately selected override and final approval |
| BLOCK | Original unavailable for approval |
| SANITIZE_REQUIRED | Original stays held. Independent PURIFY verification and a fresh ALLOW are required for the copy. |
| UNABLE_TO_VERIFY | Incomplete, unavailable or changed policy. No automatic allow. |

By default, credential findings and selected sensitive structural signals require remediation. Other findings prompt review. Inspect any remaining findings even when a known transformation succeeds. Any detector result can miss data. Native policy can be configured per supported HTTPS destination in upload-policy.json inside the per-user AIRLOCK native host directory. Map exact HTTPS origins to standard, strict or deny. Strict blocks review findings. Deny blocks originals and alternatives for the listed origin. An invalid or newly changed rule file revokes eligibility. No wildcard origin aliases are accepted.

File names are for review and output labels. The original snapshot and candidate are bound through their length and digest. The artifact stays in memory until explicit export. Production manual sharing remains a separate user action. A site can immediately transmit approved material. Working tabs, adapter readiness and historical measurements are distinct.
