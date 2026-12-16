# Trusted runtime integrity

## Phase 13 managed generation checks

The 0.13.0-dev startup audit refused the selected 0.12.0-dev runtime with `incompatible_runtime_generation`. Setup built a compatible generation and audited all four roles. After serial qualification, setup staged a second compatible generation. The actual rollback command restored the first 0.13.0-dev generation and later reactivated the second. Both audited 8,147 entries in total and returned healthy local detector and CLI controls. The reactivated generation remains selected. A separate synthetic image test refused both same-length byte modification and a missing entry. The unit suite covers an interrupted pointer replacement and missing Python sidecars. [Runtime aggregates](evidence/phase13/runtime.json) · [Commands](REPRODUCIBILITY_GUIDE.md)

The historical component name and version maps match the locked detector (54), file (nine) and JavaScript (five) dependency sets. Authenticode reported the tested bridge, CLI and venv launcher unsigned. Publisher trust, clean-host setup and power-loss lifecycle qualification remain open. [Audit](SECURITY_REVIEW.md) · [Phase 15 scope](SIGNING_FEASIBILITY.md)

## Historical FORTRESS evidence

Phase 12 selects the bridge, CLI, NLP and file images using one versioned generation manifest. The selected images are pinned per controller process. New controllers refuse an absent, invalid or incompatible generation pointer. First image use checks its inventory, including unexpected directories, changed bytes and redirected or multiply linked entries. CONTROL also rechecks the selected inventories and the Python executable/DLL sidecar hashes. Runtime role validation checks shipped bridge and CLI binaries, OCR data and Python worker module copies through the applicable paths.

The local manifest and Python digest sidecars live under the current account. They establish consistency with a staged inventory. Authenticity requires a separate trusted publisher signature. Existing processes can retain timely loaded modules or a cached first-use check. Restart affected controllers after a failed health audit and restore a verified generation.

The desktop venv interpreter, Tk and its loaded DLLs, native launchers, shell registration, environment base interpreter, Python packages and system DLL resolution still depend on installation and same-user trust. Setup uses pinned dependency hashes and explicit executables for its applicable paths. Comprehensive launch-time attestation and trusted installer validation remain pending. [Atomic updates](ATOMIC_RUNTIME_UPDATES.md) · [Signing](SIGNING_FEASIBILITY.md)
