# Worker package state

The role launcher uses AppContainer profiles and gives each worker a fixed dependency view and explicit input/output handles. Product code passes selected bytes through those handles and only places private outputs at a user-approved destination. Runtime installation intentionally preserves profile generations. Prior synthetic tests showed that all seven identities could create package-owned state that survives process restart. See the historical [seven-role evidence](evidence/phase9/allroles.txt).

Phase 12 preserves existing profiles. No broad profile deletion or teardown was attempted. A future cleanup design needs a generation ledger that records package names and SIDs at creation, validates those identities, proves no controller uses the generation and enumerates only its own recorded resources. Synthetic marker lifecycle qualification across cancellation, controller restart and upgrade remains pending.

A compromised process may leave package state. Windows paging, dump capture, privileged local tooling and backups are separate residency paths. Local garbage collection would provide lifecycle cleanup. Physical erasure needs a separate storage policy and validation.
