"""Regression checks for volatile browser proofs and worker generation selection."""
import _winapi
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from browser_link import PortProof, active
import container_win
from model import VERSION
from runtime_images import ACTIVE, KINDS, active_generation, generation, inventory, verify_image, write_json
import stage


class FortressTests(unittest.TestCase):
    def test_admission_recovers_after_release(self) -> None:
        with tempfile.TemporaryDirectory() as directory, patch.object(container_win, "ROOT", Path(directory)):
            for kind, limit in container_win.ADMISSION.items():
                with self.subTest(kind=kind):
                    handles = []
                    try:
                        handles.extend(container_win.reserve_worker(kind) for _ in range(limit))
                        with self.assertRaises(BlockingIOError):
                            handles.append(container_win.reserve_worker(kind))
                        container_win.K.CloseHandle(handles.pop())
                        handles.append(container_win.reserve_worker(kind))
                    finally:
                        for handle in handles:
                            container_win.K.CloseHandle(handle)

    def test_browser_challenge_is_port_bound_and_volatile(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            one = PortProof(root, VERSION)
            other = PortProof(root, VERSION)
            probe = {"op": "link_probe", "id": "synthetic", "origin": "synthetic", "browser": "Edge"}
            with patch("browser_link.time.monotonic", return_value=10):
                challenge = one.handle_request(probe)["challenge"]
            confirm = probe | {"op": "link_confirm", "challenge": challenge}
            self.assertEqual(other.handle_request(confirm)["status"], "error")
            with patch("browser_link.time.monotonic", return_value=15):
                self.assertEqual(one.handle_request(confirm)["status"], "error")
            fresh = one.handle_request(probe)["challenge"]
            try:
                self.assertEqual(one.handle_request(confirm | {"challenge": fresh})["status"], "link_verified")
                self.assertTrue(active(root, VERSION, "Edge"))
                self.assertFalse(active(root, VERSION, "Chrome"))
                self.assertFalse(active(root, "different", "Edge"))
                self.assertEqual(one.handle_request(confirm)["status"], "error")
                self.assertEqual(list(root.iterdir()), [])
            finally:
                one.close()
                other.close()
            self.assertFalse(active(root, VERSION, "Edge"))

    def test_generation_requires_complete_compatible_images(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            current = uuid.uuid4().hex
            candidate = uuid.uuid4().hex
            images = {kind: kind + "-" + uuid.uuid4().hex for kind in KINDS}
            manifest = {"schema": 1, "version": VERSION, "images": images}
            for name in images.values():
                (root / name).mkdir()
            write_json(root / ("runtime-" + current + ".json"), manifest)
            write_json(root / ACTIVE, current, replace=True)
            self.assertEqual(set(generation(root, current)), set(KINDS))
            write_json(root / ("runtime-" + candidate + ".json"), manifest | {"version": "0.0.0-dev"})
            with self.assertRaises(ValueError):
                generation(root, candidate)
            with patch.object(Path, "replace", side_effect=OSError("interrupted activation")):
                with self.assertRaises(OSError):
                    write_json(root / ACTIVE, candidate, replace=True)
            self.assertEqual(active_generation(root), current)
            self.assertEqual(list(root.glob("*.tmp")), [])

    def test_inventory_detects_directory_drift_and_hardlinks(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "image"
            folder.mkdir()
            entry = folder / "file"
            entry.write_bytes(b"fixture")
            manifest = root / "image.inventory.json"
            write_json(manifest, inventory(folder))
            self.assertEqual(verify_image(root, folder), 1)
            extra = folder / "unexpected"
            extra.mkdir()
            with self.assertRaises(ValueError):
                verify_image(root, folder)
            extra.rmdir()
            os.link(entry, root / "alias")
            with self.assertRaises(OSError):
                verify_image(root, folder)
            (root / "alias").unlink()
            redirected = folder / "redirected"
            outside = root / "outside"
            outside.mkdir()
            _winapi.CreateJunction(str(outside), str(redirected))
            try:
                with self.assertRaises(OSError):
                    verify_image(root, folder)
            finally:
                redirected.rmdir()

    def test_activation_and_rollback_revalidate_python_sidecars(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = stage.BASE
            fixture = b"inert installer test bytes"
            expected = hashlib.sha256(fixture).hexdigest()
            manifests = []
            for _ in range(2):
                token = uuid.uuid4().hex
                images = {kind: kind + "-" + uuid.uuid4().hex for kind in KINDS}
                for kind, name in images.items():
                    folder = root / name
                    folder.mkdir()
                    if kind in ("nlp", "parsers"):
                        for binary in ("python.exe", "python312.dll"):
                            (folder / binary).write_bytes(fixture)
                            (root / (name + "." + binary + ".sha256")).write_text(expected, encoding="ascii")
                    if kind == "nlp":
                        (folder / "pii.py").write_bytes((source / "engine" / "pii.py").read_bytes())
                    if kind == "parsers":
                        (folder / "eng.traineddata").write_bytes(fixture)
                        for module in stage.FILE_MODULES:
                            (folder / module).write_bytes((source / "xray" / module).read_bytes())
                    if kind in ("bridge", "cli"):
                        (folder / ("bridge.exe" if kind == "bridge" else "gitleaks-cli.exe")).write_bytes(fixture)
                    write_json(root / (name + ".inventory.json"), inventory(folder))
                write_json(root / ("runtime-" + token + ".json"),
                           {"schema": 1, "version": VERSION, "images": images})
                manifests.append((token, images["nlp"]))

            baseline, candidate = manifests
            real_digest = stage.digest
            def setup_digest(path: Path, **kwargs) -> str:
                if path.name == "eng.traineddata" and real_digest(path) == expected:
                    return "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
                return real_digest(path, **kwargs)
            with (patch.object(stage, "ROOT", root), patch.object(stage, "BRIDGE_HASH", expected),
                  patch.object(stage, "CLI_HASH", expected), patch.object(stage, "digest", setup_digest)):
                stage.activate(baseline[0])
                sidecar = root / (candidate[1] + ".python312.dll.sha256")
                sidecar.unlink()
                with self.assertRaises(OSError):
                    stage.activate(candidate[0])
                self.assertEqual(active_generation(root), baseline[0])
                sidecar.write_text(expected, encoding="ascii")
                stage.activate(candidate[0])
                self.assertEqual(active_generation(root), candidate[0])
                stage.activate(baseline[0])
                self.assertEqual(active_generation(root), baseline[0])
