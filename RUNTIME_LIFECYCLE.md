# Desktop lifecycle

## Phase 12 launch and update

The launcher requires the generation marker and rejects redirected runtime paths within the managed installation. The desktop controller checks the current compatible worker generation before completing runtime health. An inventory failure clears active desktop operations and requires successful reinitialization. Existing native hosts retain the generation selected within their process. Restart them after setup or rollback. [Installation and recovery](ATOMIC_RUNTIME_UPDATES.md)

## Phase 11 lifecycle

The launch script starts the checked-out Windows application with the fixed managed interpreter. The controller verifies its transport and build version before invoking the backend. Health distinguishes a completed handshake, worker launch, synthetic control results and SQLite availability. Inspection, verification and preview run on worker threads. Opening and closing a file-review session still uses a short synchronous controller request. A slow or failed handoff at that boundary can briefly stall the window.

CONTROL can restart only the backend created by the current desktop process. The desktop session mutex discourages duplicate windows inside the current logon session. It is not an identity check or a cross-session lock. Browser processes and registrations have their own lifecycle. Setup is a deliberate developer command and should run with AIRLOCK workers stopped. No service, system tray process, login task or elevation is created.

On close the client requests cancellation and closes its pipes. EOF also initiates cancellation. If the child does not exit within its bounded wait, the client stops that owned process. Existing kill-on-close job handles own its isolated workers. If interruption occurs near an atomic rename, inspect the chosen destination before retrying. A hard termination can leave an operation-owned private staging file or a completed output whose receipt was lost. Started rows in RADAR can also be incomplete or abandoned. Automatic stale cleanup and ownership reconciliation are pending.
