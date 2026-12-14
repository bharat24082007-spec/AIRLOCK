import io
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"engine"))
import host
from pipeline import get_service

ORIGIN = "https://chatgpt.com"


class Phase2(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"test.sqlite"
        self.item = {"op": "history", "origin": ORIGIN, "id": str(uuid.uuid4())}
        self.frame = {"v": 2, "request": str(uuid.uuid4()), "body": self.item}

    def run_packet(self, **parts):
        return host.dispatch(self.frame | parts, ORIGIN, self.path)

    def test_envelope(self):
        for changed in (dict(v=True), dict(v=1), dict(v=2.0), dict(request="oops"),
                        dict(extra=0), dict(body=[]), dict(body=self.item | {"origin": "null"}),
                        dict(body=self.item | {"op":"retain","limit":0}),
                        dict(body=self.item | {"op":"clear","limit":100})):
            self.assertEqual(self.run_packet(**changed),host.ERROR)
        self.assertFalse(self.path.exists())
        answer = self.run_packet()
        self.assertEqual(answer["request"], self.frame["request"])
        self.assertEqual(answer["body"]["events"], [])
        with self.assertRaises(ValueError):
            host.write_message(io.BytesIO(), {"long": "x"*host.FRAME_LIMIT})

    def test_allow_once_and_strong_overlap(self):
        for i, text in enumerate(["order #9000023841", "password=example",
                                  "password=example\nContact hello@example.invalid",
                                  'password="example"', "auth_token="+"ghp_"+"Demo4xysZ"*4]):
            req = self.item | {"id": str(uuid.uuid4()), "op":"scan", "text":text}
            answer = self.run_packet(body=req)["body"]
            self.assertEqual(answer["status"], "warn" if i<2 else "block")
            final = self.item | {"op":"finish", "outcome":"allowed_once","id":req["id"]}
            self.assertEqual(self.run_packet(body=final)["body"]["status"],"ack" if i<2 else "error")
        history = self.run_packet()["body"]
        self.assertEqual(history["total"],5)
        self.assertNotIn("hello@",str(history))
        self.assertNotIn("Demo4",str(history))
        self.assertEqual(self.run_packet(body=self.item | {"op":"clear"})["body"]["total"],0)
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT count(*) FROM checks").fetchone()[0],0)

    def test_incomplete_never_warns(self):
        service = get_service()
        text = "order #9080080000"
        parts = service.detect(text)
        parts["presidio"] = None
        result = service.decide(text, parts, ORIGIN, ORIGIN)
        self.assertEqual(result.action, "UNABLE_TO_VERIFY")
        self.assertIsNone(result.replacement)
