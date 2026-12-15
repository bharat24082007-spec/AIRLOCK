"""Local protocol and failure regressions. Synthetic content only."""
import io
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"engine"))
import host
from vault import MASK, Refusal, Session, check_edits, occurrences


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.policy = "stable"
        self.time = 100.0
        self.hits = []
        self.session = Session(lambda _: self.hits, self.events.append, lambda: self.policy, lambda: self.time)
        self.send("open")

    def send(self, op, **body):
        return self.session.handle(dict(op=op, **body))

    def preview(self, text="Public violet\nviolet", targets=None, ranges=None):
        reply = self.send("preview", text=text, targets=["violet"] if targets is None else targets,
                          ranges=[[7,13],[14,20]] if ranges is None else ranges)
        self.assertEqual(reply["status"], "candidate")
        return reply, {k: reply[k] for k in ("review", "output")}

    def test_exact_repeated_and_copy_once(self):
        reply, key = self.preview()
        self.assertEqual(reply["candidate"], f"Public {MASK}\n{MASK}")
        self.assertEqual(self.send("verify", **key)["status"], "verified")
        self.assertEqual(self.send("approve", acknowledge=False, **key)["status"], "approved")
        receipt = self.send("release", method="copy", **key)
        self.assertEqual(receipt["status"], "authorized")
        self.assertNotIn("violet", str(receipt))
        self.assertNotIn(key["output"], str(receipt["receipt"]))
        self.assertEqual(self.send("result", method="copy", success=True)["status"], "ok")
        self.assertEqual(self.send("release", method="copy", **key)["status"], "stale")
        self.assertEqual(self.events,
                         ["opened","candidate_generated","verified","approved","handoff_requested","copied","refused"])

    def test_residuals_and_output_mutation(self):
        for text, value, span in [("violet violet","violet",[0,6]), ("café cafe\u0301","cafe\u0301",[5,10]),
                                  ("abcabc","abc",[0,3]), ("A 🧪 🧪","🧪",[2,3])]:
            with self.subTest(size=len(text)):
                _, key = self.preview(text, [value], [span])
                self.assertEqual(self.send("verify", **key)["status"], "mandatory_target_remains")
        with self.assertRaises(Refusal):
            check_edits("A violet B", ((2,8),), ("violet",), MASK+" B")
        self.assertEqual(occurrences("🧪 banana", ("ana",)), [(3,6,0),(5,8,0)])

    def test_malformed_and_overlapping(self):
        for inp, expected in [([[True,4]],"invalid_ranges"), ([[0,8]],"invalid_ranges"),
                              ([[0,3],[2,4]],"overlapping_ranges"), ([],"unsupported")]:
            self.assertEqual(self.send("preview", text="ananas", targets=[], ranges=inp)["status"], expected)
        self.assertEqual(self.send("matches", text="x"*260, targets=["x"])["status"], "too_many_matches")
        self.assertEqual(self.send("preview", text="\ud800", targets=[], ranges=[[0,1]])["status"], "unsupported")

    def test_policy_timeout_cancel_and_lost_scan(self):
        _, key = self.preview()
        self.policy = "changed"
        self.assertEqual(self.send("verify", **key)["status"], "policy_changed")
        _, key = self.preview()
        self.time += 301
        self.assertEqual(self.send("verify", **key)["status"], "stale")
        _, key = self.preview()
        self.send("cancel")
        self.assertEqual(self.send("verify", **key)["status"], "stale")
        _, key = self.preview()
        with patch.object(self.session, "scan", side_effect=Refusal("scan_incomplete")):
            self.assertEqual(self.send("verify", **key)["status"], "scan_incomplete")
        self.assertEqual(self.send("approve", acknowledge=True, **key)["status"], "stale")

    def test_additional_findings_and_handoff_failure(self):
        self.hits = [{"category":"password"}]
        _, key = self.preview()
        self.assertEqual(self.send("verify", **key)["findings"], self.hits)
        self.assertEqual(self.send("approve", acknowledge=False, **key)["status"], "additional_findings")
        _, key = self.preview()
        self.send("verify", **key)
        self.send("approve", acknowledge=True, **key)
        self.send("release", method="save", **key)
        self.assertEqual(self.send("result", method="save", success=False)["status"], "ok")
        self.assertIn("handoff_failed", self.events)

    def test_match_query_and_policy_change_during_release(self):
        _, key = self.preview()
        self.send("verify", **key)
        self.send("approve", acknowledge=True, **key)
        self.assertEqual(self.send("matches", text="another draft", targets=[])["status"], "ok")
        self.assertEqual(self.send("release", method="copy", **key)["status"], "stale")
        _, key = self.preview()
        self.send("verify", **key)
        self.send("approve", acknowledge=True, **key)

        def policy_flip(stage):
            self.events.append(stage)
            if stage == "handoff_requested":
                self.policy = "changed"

        with patch.object(self.session,"audit",side_effect=policy_flip):
            self.assertEqual(self.send("release", method="copy", **key)["status"], "policy_changed")
        self.assertNotIn("copied",self.events)

    def test_failed_handoff_audit_consumes_grant(self):
        _, key = self.preview()
        self.send("verify", **key)
        self.send("approve", acknowledge=True, **key)
        with patch.object(self.session,"audit",side_effect=sqlite3.OperationalError("locked")):
            locked = host.vault_dispatch(self.session,{"v":4,"request":"fixture",
                "body":dict(op="release", method="copy", **key)})
        self.assertEqual(locked["body"]["status"], "unavailable")
        self.assertEqual(self.send("release", method="copy", **key)["status"], "stale")
        _, key = self.preview()
        self.send("verify", **key)
        self.send("approve", acknowledge=True, **key)
        self.send("release", method="copy", **key)
        with patch.object(self.session,"audit",side_effect=sqlite3.OperationalError("locked")):
            locked = host.vault_dispatch(self.session,{"v":4,"request":"fixture",
                "body":dict(op="result", method="copy", success=True)})
        self.assertEqual(locked["body"]["status"], "unavailable")
        self.assertEqual(self.send("result",method="copy",success=True)["status"],"stale")

    def test_native_lanes_history_and_failed_store(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td)/"events.sqlite"
            incoming, outgoing = io.BytesIO(), io.BytesIO()
            for v, body in [(4,{"op":"open"}),(4,{"op":"preview","text":"violet","ranges":[[0,6]],"targets":["violet"]}),
                            (2,{"op":"history","origin":"local","id":str(uuid.uuid4())})]:
                host.write_message(incoming, dict(v=v,body=body,request=str(uuid.uuid4())))
            incoming.seek(0)
            host.serve(incoming,outgoing,"local",db)
            outgoing.seek(0)
            self.assertEqual(host.read_message(outgoing)["body"]["status"],"opened")
            self.assertEqual(host.read_message(outgoing)["body"]["status"],"candidate")
            self.assertFalse(outgoing.read())
            self.assertNotIn(b"violet",db.read_bytes())
            self.assertEqual(host.history(db,"history")["total"],2)
            self.assertEqual(host.history(db,"clear")["total"],0)
            with closing(sqlite3.connect(db)) as sql:
                sql.execute("BEGIN IMMEDIATE")
                vault = Session(lambda _: [], lambda stage: host.vault_event(db,stage), lambda:"policy")
                result = host.vault_dispatch(vault,{"body":{"op":"open"},"v":4,"request":"fixture"})
                self.assertEqual(result["body"]["status"],"unavailable")
                self.assertFalse(vault.opened)


if __name__ == "__main__":
    unittest.main()
