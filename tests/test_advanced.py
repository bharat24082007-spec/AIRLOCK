import io
import json
from pathlib import Path
import sqlite3
import struct
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "benchmarks")]
import host
from adapters import cli
from corpus import cases, checksum
from model import Hit, correlate, policy, policy_file, redact
from pipeline import DEFAULT, Pipeline, get_service
from rules import aadhaar, build, recognize

ORIGIN = "https://chatgpt.com"
TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9"*2
MARK = "test-private-04@example.invalid"


class LocalTests(unittest.TestCase):
    def setUp(self):
        self.cfg = policy_file(DEFAULT)

    def test_country_rules(self):
        stem = "20000003100"
        value = stem + checksum(stem)
        self.assertTrue(aadhaar(value))
        self.assertFalse(aadhaar(value[:-1] + str((int(value[-1])+1)%10)))
        self.assertFalse(aadhaar("1"+value[1:]))
        for category, text in [("aadhaar", value), ("ifsc", "ZZZZ0XX0015"),
                               ("upi", "fixture@ybl"), ("phone", "+91 90000 10002"),
                               ("bank_account", "account: 000000007100"), ("pan", "XXXPX0000X"),
                               ("organization", "ORGX7210"), ("college", "DEMO-12345")]:
            found = recognize(text, build(policy_file(ROOT/"benchmarks/policy.json")))
            self.assertIn(category, [h.category for h in found])
        self.assertFalse(recognize("000000007100", build(self.cfg)))

    def test_context_and_entropy(self):
        rules = build(self.cfg)
        for value in ("token="+"X"*25, "password=$ENV", "password=os.environ['PWD']",
                      "password=getenv('PWD')", "password: null"):
            self.assertEqual(recognize(value, rules), [])
        self.assertTrue(recognize('password="null"', rules))
        self.assertTrue(recognize("token="+TOKEN, rules))

    def test_resource_bounds(self):
        start = time.monotonic()
        for value in ("x"*16384, "."*16384, "password='" + "\\"*16000, "1-"*8192):
            recognize(value, build(self.cfg))
        self.assertLess(time.monotonic()-start, 2)
        with self.assertRaises(ValueError):
            recognize("a@b.test "*500, build(self.cfg))
        for value in [b'{"a":1,"a":2}', b'\xff', b'{}'*4]:
            with self.assertRaises(ValueError):
                host.read_message(io.BytesIO(struct.pack("<I", len(value))+value))

    def test_policy_and_overlap(self):
        a = Hit("email","a","1","alpha",1,5,.80,"medium","structure")
        b = Hit("api_key","b","1","beta",4,8,.68,"critical","context")
        text = "🌙ABCDEFG🚀"
        findings = correlate(text, [a,b,a], self.cfg, ORIGIN)
        self.assertEqual(len(findings), 1)
        f = findings[0]
        self.assertEqual((f.start,f.end,len(f.provenance),f.confidence),(1,8,2,.68))
        self.assertEqual(redact(text, findings, self.cfg), "🌙[REDACTED]🚀")
        self.assertEqual(policy(findings,"paste",ORIGIN,ORIGIN,True),"BLOCK")
        self.assertEqual(policy([], "paste", ORIGIN,ORIGIN,True),"ALLOW")
        for action, origin, complete in [("upload", ORIGIN,True), ("paste","other", True), ("paste",ORIGIN,False)]:
            self.assertEqual(policy([], action, origin, ORIGIN,complete),"UNABLE_TO_VERIFY")
        self.assertEqual(correlate(text,[a],self.cfg,ORIGIN)[0].recommended_action,"WARN")
        self.cfg["sanitize_origins"] = [ORIGIN]
        self.assertEqual(correlate(text,[a],self.cfg,ORIGIN)[0].recommended_action,"SANITIZE")

    def test_policy_validation(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"cfg"
            for update in [{"thresholds":{"email":2}}, {"timeout_ms":0},
                           {"identifiers":[{"prefix":"(a+)+","digits":4,"category":"college"}]}]:
                path.write_text(json.dumps(self.cfg | update))
                with self.assertRaises(ValueError):
                    policy_file(path)

    def test_selective_masking(self):
        value = "💬 Call +919000010002 now"
        f = correlate(value, recognize(value, build(self.cfg)), self.cfg, ORIGIN)
        for mode, target in [("full","[REDACTED]"),("partial","••••02"),("remove",""),
                             ("placeholder","[PHONE]")]:
            self.cfg["mask"]["phone"] = mode
            self.assertEqual(redact(value, f, self.cfg), "💬 Call "+target+" now")

    def test_corpus_partition(self):
        data = list(cases())
        self.assertGreaterEqual(len(data),2000)
        self.assertEqual(len(data),len({c.text for c in data}))
        self.assertTrue(all(len(c.text.encode()) <= 16384 for c in data))


class IntegrationTests(unittest.TestCase):
    def test_actual_gitleaks_cli(self):
        self.assertEqual(cli("normal greeting")["status"], "clean")
        result = cli(TOKEN)
        self.assertEqual(result["version"], "8.30.1")
        self.assertEqual(result["status"], "findings")
        self.assertIn("github-pat", [r["rule"] for r in result["rules"]])
        self.assertNotIn(TOKEN, json.dumps(result))
        self.assertEqual(cli(TOKEN, timeout=.00001)["status"], "timeout")
        self.assertEqual(cli(TOKEN, executable=ROOT/"README.md")["status"], "error")

    def test_warm_workers_unicode_and_model_reuse(self):
        service = get_service()
        text = "👨🏽‍💻 e\u0301 " + TOKEN + " " + MARK + " नमस्ते"
        d = service.scan(text, ORIGIN, ORIGIN)
        self.assertEqual(d.action, "BLOCK")
        self.assertEqual(d.replacement, "👨🏽‍💻 e\u0301 [REDACTED] [REDACTED] नमस्ते")
        self.assertEqual(d.verification, "verified")
        self.assertEqual(len(d.findings), 2)
        self.assertEqual({h.detector for f in d.findings for h in f.provenance},
                         {"airlock", "presidio", "gitleaks"})
        exported = json.dumps([f.export() for f in d.findings])
        for raw in (TOKEN, MARK):
            self.assertNotIn(raw, exported)
        workers = [w.child.pid for w in service.workers]
        self.assertEqual(service.scan("ordinary", ORIGIN, ORIGIN).action,"ALLOW")
        self.assertEqual(workers, [w.child.pid for w in service.workers])

    def test_real_partial_and_recovery(self):
        service = get_service()
        service.scan("warm", ORIGIN, ORIGIN)
        service.workers[0].child.kill()
        d = service.scan("a benign paste", ORIGIN, ORIGIN)
        self.assertEqual(d.action, "UNABLE_TO_VERIFY")
        self.assertIsNone(d.replacement)
        self.assertGreater(service.status()[1]["failures"],0)
        self.assertEqual(service.scan("ordinary", ORIGIN, ORIGIN).action,"ALLOW")

    def test_verification_failure_refuses_candidate(self):
        service = get_service()
        parts = service.detect(MARK)
        service.workers[0].child.kill()
        decision = service.decide(MARK, parts, ORIGIN, ORIGIN)
        self.assertEqual(decision.verification,"incomplete")
        self.assertEqual(decision.action,"UNABLE_TO_VERIFY")
        self.assertIsNone(decision.replacement)
        self.assertEqual(service.scan(MARK, ORIGIN, ORIGIN).verification, "verified")

    def test_sanitizer_rejects_new_matches(self):
        service = Pipeline()
        try:
            service.cfg["mask"]["email"] = "remove"
            # Removing the email creates a recognizable secret assignment.
            text = "password" + MARK + "=dummy"
            start = text.index(MARK)
            hit = Hit("email","test","1","span",start,start+len(MARK),.9,"high","structure")
            parts = {"airlock":[hit], "gitleaks":[], "presidio":[]}
            d = service.decide(text, parts, ORIGIN, ORIGIN)
            self.assertIsNone(d.replacement)
            self.assertEqual(d.verification, "rejected")
        finally:
            service.close()

    def test_tool_status_and_storage_no_raw(self):
        import uuid
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/"audit"
            req = {"op":"scan", "text":TOKEN+" "+MARK, "origin":ORIGIN, "id":str(uuid.uuid4())}
            answer = host.handle(req,ORIGIN,db)
            self.assertEqual(answer["status"],"block")
            self.assertTrue(answer["verified"])
            for item in (TOKEN, MARK):
                self.assertNotIn(item.encode(), db.read_bytes())
                self.assertNotIn(item, json.dumps(get_service().status()))
                self.assertNotIn(item, json.dumps(answer))
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT verification FROM checks").fetchone()[0], "verified")
            conn.close()
