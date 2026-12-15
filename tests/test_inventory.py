"""Exercise real stage publication with inert bytes in a disposable root."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import stage


class InventoryTests(unittest.TestCase):
    def test_drift_and_interruption(self) -> None:
        with tempfile.TemporaryDirectory() as td, patch.object(stage, "ROOT", Path(td)):
            source = Path(td)/"bridge8.exe"
            source.write_bytes(b"synthetic")
            folder = Path(td)/"bridge-one"
            folder.mkdir()
            stage.populate(folder, "bridge")
            marker = Path(td)/"bridge.current"
            self.assertEqual(marker.read_text(),folder.name)
            binary = folder/"bridge.exe"
            binary.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                stage.audit(folder)
            binary.write_bytes(source.read_bytes())
            added = folder/"extra.dll"
            added.write_bytes(b"inert")
            with self.assertRaises(ValueError):
                stage.audit(folder)
            added.unlink()
            stage.audit(folder)
            second = Path(td)/"bridge-two"
            second.mkdir()
            with patch.object(stage,"audit",side_effect=OSError("interrupted")):
                with self.assertRaises(OSError):
                    stage.populate(second,"bridge")
            self.assertEqual(marker.read_text(),folder.name)
            stage.audit(folder)
