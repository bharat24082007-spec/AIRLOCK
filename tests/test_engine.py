import io
import json
import sqlite3
import subprocess
import struct
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ENGINE = Path(__file__).resolve().parents[1] / "engine"
sys.path.insert(0, str(ENGINE))
import detect
import host

ORIGIN = "https://chatgpt.com"
MARKER = "airlock-fixture-27@example.invalid"


class DetectorTests(unittest.TestCase):
    def test_benign_and_false_positives(self):
        for text in ["Today at 9", "password policy", "password = $ENV", "2026-12-14",
                     "000-12-3456", "900-10-1234", "sk-short", "me@localhost",
                     "SELECT * FROM tasks", "文🪴", "https://example.invalid/a", "x"*16384]:
            self.assertFalse(detect.scan(text).categories)

    def test_categories(self):
        samples = [
            ("api_key", "sk-" + "z"*30),
            ("api_key", "AIza" + "0"*35),
            ("private_key", "-----BEGIN OPENSSH PRIVATE KEY-----\nSYNTHEtiC"),
            ("password", '{"password": "not a usable credential"}'),
            ("password", "DB_PASSWORD=fixture-only"),
            ("access_token", "Bearer synthetic-only-never-real"),
            ("access_token", "ghp_" + "x"*36),
            ("database", "postgres://fixture:invalid@server.invalid/db"),
            ("email", MARKER), ("phone", "+1 202 555 0198"),
            ("phone", "(202) 555-0198"), ("personal_id", "123-45-6789"),
            ("personal_id", "XXX" + "PX0000X")]
        for category, sample in samples:
            result = detect.scan(sample)
            self.assertIn(category, result.categories)
            self.assertEqual(result.replacement, "[REDACTED]")
            self.assertEqual(detect.scan(result.replacement).categories, ())

    def test_redaction_merges_and_preserves_benign_context(self):
        result = detect.scan("Hi " + MARKER + " at +1 202 555 0198.")
        self.assertEqual(result.categories, ("email", "phone"))
        self.assertEqual(result.replacement, "Hi [REDACTED] at [REDACTED].")
        self.assertEqual(detect.scan(MARKER + " password=fixture").replacement, "[REDACTED]")

    def test_refuse_bad_inputs(self):
        for text in ("", "X"*16385, "🧪"*4097, "\0", "\ud800"):
            with self.assertRaises(ValueError):
                detect.scan(text)


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "events.sqlite"
        self.req = dict(origin=ORIGIN, id=str(uuid.uuid4()), op="scan", text=MARKER)

    def handle(self, **changes):
        return host.handle(self.req | changes, ORIGIN, self.path)

    def ack(self, outcome):
        return host.handle(dict(origin=ORIGIN, id=self.req["id"], op="finish", outcome=outcome),
                           ORIGIN, self.path)

    def rows(self):
        db = sqlite3.connect(self.path)
        try:
            return db.execute("SELECT decision, enforcement, health, warned FROM events").fetchall()
        finally:
            db.close()

    def test_duplicate_and_conflicting_receipts(self):
        self.assertFalse(self.path.exists())
        self.assertEqual(self.handle()["status"], "block")
        self.assertEqual(self.handle(text="ok"), host.ERROR)
        self.assertEqual(self.ack("inserted"), host.ERROR)
        for state in ["warned", "sanitized", "sanitized"]:
            self.assertEqual(self.ack(state)["status"], "ack")
        self.assertEqual(self.ack("cancelled"), host.ERROR)
        self.assertEqual(self.rows(), [("block", "sanitized", "ok", 1)])

    def test_not_replayable_allow(self):
        self.assertEqual(self.handle(text="ok")["status"], "allow")
        self.assertEqual(self.handle(), host.ERROR)
        self.assertEqual(self.ack("sanitized"), host.ERROR)
        self.assertEqual(self.ack("inserted")["status"], "ack")
        self.assertEqual(self.rows(), [("allow", "inserted", "ok", 0)])

    def test_unauthorized_and_extra_fields(self):
        for changes in [dict(origin=ORIGIN+".invalid"), dict(op="unknown"), dict(id=MARKER),
                        dict(text=123), dict(cookie=MARKER), dict(text="x"*16385)]:
            self.assertEqual(self.handle(**changes), host.ERROR)
        self.assertFalse(self.path.exists())
        result = subprocess.run([sys.executable, "-I", "-S", "-B", str(ENGINE/"host.py"),
                                 "chrome-extension://"+"a"*32+"/"],
                                input=b"", capture_output=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout+result.stderr, b"")

    def test_failure_is_not_allow(self):
        with patch.object(host, "scan", side_effect=RuntimeError(MARKER)):
            self.assertEqual(self.handle()["status"], "error")
        self.assertEqual(self.ack("inserted"), host.ERROR)
        self.assertEqual(self.rows(), [("error", "blocked", "scanner_error", 0)])
        self.assertNotIn(MARKER.encode(), self.path.read_bytes())

    def test_no_content_in_events_or_blocked_response(self):
        for text in (MARKER, "ordinary-log-canary", "password=unusable-test"):
            response = self.handle(text=text, id=str(uuid.uuid4()))
            self.assertNotIn(text, json.dumps(response))
            self.assertNotIn(text.encode(), self.path.read_bytes())
        self.assertEqual(len(self.rows()), 3)

    def test_frame_bounds_binary_stdio(self):
        stream = io.BytesIO()
        host.write_message(stream, dict(text="🪴\n"))
        stream.seek(0)
        self.assertEqual(host.read_message(stream), dict(text="🪴\n"))
        for data in (b"", struct.pack("<I", 0), struct.pack("<I", host.FRAME_LIMIT+1),
                     struct.pack("<I", 8)+b"{}", struct.pack("<I", 2)+b"aa"):
            with self.assertRaises((ValueError, struct.error)):
                host.read_message(io.BytesIO(data))


if __name__ == "__main__":
    unittest.main()
