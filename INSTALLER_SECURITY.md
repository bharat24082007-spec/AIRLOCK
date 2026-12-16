# Installer security

Setup runs at lowest privileges and coordinates with AIRLOCK's desktop and browser lifetimes. It checks the installation path and verifies the candidate inventory against the package manifest before staging workers. The release selection changes after the isolated detector, file role, OCR, Tk and synthetic database checks pass. Desktop CONTROL repeats readiness checks. Repairs and rollback use only local, compatible components.

The launcher accepts fixed entry-point actions and invokes only the private interpreter with fixed scripts and a filtered environment. Desktop controller IPC remains inherited, bounded and private. Optional native host registration checks existing registrations for conflicts and keeps the two native messaging lanes separate. The existing browser origin and permission scope remains in effect.

The per-user tree and the release selection are writable by the installing Windows account. The offline hashes detect package and inventory drift within that trust boundary. Publisher identity requires an Authenticode verification chain and authenticated distribution process. File and clipboard verification continue to apply independently of installer readiness. [Signing](SIGNING_STATUS.md), [review](SECURITY_REVIEW.md), [limits](LIMITATIONS.md)
