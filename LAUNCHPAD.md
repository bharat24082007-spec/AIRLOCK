# AIRLOCK Phase 15 · LAUNCHPAD

AIRLOCK 0.15.0-dev packages the native Windows desktop, local detectors, isolated workers and the five synthetic Expo demonstrations. The experimental installer is for controlled synthetic demonstrations on Windows 11 x64. Public binary distribution and production deployment are blocked.

| Topic | Record |
| --- | --- |
| Install and remove | [Installation](INSTALLATION_GUIDE.md), [uninstall](UNINSTALL_GUIDE.md) |
| Build and runtime | [Architecture](INSTALLER_ARCHITECTURE.md), [packaging](PACKAGING_GUIDE.md), [runtime distribution](RUNTIME_DISTRIBUTION.md) |
| Lifecycle and trust | [Upgrade and rollback](UPGRADE_AND_ROLLBACK.md), [installer security](INSTALLER_SECURITY.md), [signing](SIGNING_STATUS.md), [integrity](ARTIFACT_INTEGRITY.md), [SBOM](SOFTWARE_BILL_OF_MATERIALS.md) |
| Qualification | [Installer test report](INSTALLER_TEST_REPORT.md), [clean host](CLEAN_HOST_QUALIFICATION.md), [offline operation](OFFLINE_QUALIFICATION.md), [accessibility](ACCESSIBILITY_REPORT.md), [product matrix](PRODUCT_QUALIFICATION_MATRIX.md) |

LAUNCHPAD starts from PRISM commit `f2ca1e76b84aa06329529b7f84321696cf66c5f5`. Draft PR #1 remains the Phase 13 integration proposal. Phase 16 should close publisher authentication, complete the embedded binary and license review, then qualify clean Standard User hosts and the failure matrix. Independent human detection and usability, the full Windows resource and package-state boundaries, and any real-site release each require their own evidence.
