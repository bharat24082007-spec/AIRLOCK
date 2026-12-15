"""Synthetic development cases only. Never import the fresh challenge here."""
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"engine"))
from aegis import classify_value, generate
from model import SECRET
from pipeline import get_service, Pipeline

SITE = "https://chatgpt.com"


class AegisTests(TestCase):
    def scan(self, text, action="paste"):
        return get_service().scan(text, SITE, SITE, action)

    def test_offsets(self):
        for text, expected in (
            ("🌸 loginPassword='Inert#π'", ["Inert#π"]),
            ("vault.save_password('Nova!only')", ["Nova!only"]),
            ('{"db":{"apiKey":"faux\\"clé"}}', ['faux\\"clé']),
            ("[local]\nTOKEN=Dry#Téa", ["Dry#Téa"]),
            ('{"env":[{"name":"DB_PASSWORD","value":"River7!"}]}', ["River7!"]),
            ('password="""no\naccount"""', ["no\naccount"]),
            ("password=<violet>blue", ["<violet>blue"]),
            ("password=violet>blue", ["violet>blue"]),
            ("La clave es Nube!0", ["Nube!0"]),
            ("Le mot de passe est Papier@0", ["Papier@0"]),
            ("పిన్ ఇది 003412", ["003412"]),
            ("👀 password='Pond!6' token='Pond!6'", ["Pond!6", "Pond!6"]),
            ('password, token = "Papier4!", "Zinnia3!"', ["Papier4!", "Zinnia3!"]),
        ):
            with self.subTest(text=text):
                result = self.scan(text)
                self.assertEqual(result.action, "BLOCK")
                self.assertEqual([text[f.start:f.end] for f in result.findings if f.category in SECRET], expected)
                if text.startswith(("{", 'password="""')):
                    self.assertEqual(result.verification, "unsupported")
                    self.assertIsNone(result.replacement)
                    continue
                self.assertEqual(result.verification, "verified")
                for value in expected:
                    self.assertNotIn(value, result.replacement)

    def test_uncertain_ranges_not_released(self):
        for text in ['password="never" + "issued"', "password: Violet Blue", "password=violet}blue",
                     'password="unterminated']:
            decision = self.scan(text)
            self.assertEqual(decision.action, "BLOCK")
            self.assertIsNone(decision.replacement)
        for text in ['name="unclosed', "id=O'Neil"]:
            self.assertEqual(self.scan(text).action, "ALLOW")

    def test_references_and_literals(self):
        for text, expected in [('password=$PILOT', 'reference'), ('password="$PILOT"', 'literal'),
                               ('request_id=abc', 'public'), ('password=example', 'example')]:
            self.assertEqual(classify_value(text, next(generate(text))), expected)
        self.assertEqual(self.scan('password="$PILOT"').action, "BLOCK")

    def test_identifier_scope_and_evidence(self):
        text = "Job ID 8123456789"
        decision = self.scan(text)
        self.assertEqual(decision.action, "ALLOW")
        self.assertTrue(decision.detectors)
        for action in ("submit", "inspect"):
            self.assertNotEqual(self.scan(text, action).action, "ALLOW")
        self.assertEqual(self.scan("password=8123456789").action, "BLOCK")

    def test_no_fallback(self):
        service = Pipeline()
        self.addCleanup(service.close)
        with patch("adapters.Process", side_effect=PermissionError("unavailable")):
            decision = service.scan("public synthetic", SITE, SITE)
            self.assertEqual(decision.action, "UNABLE_TO_VERIFY")
            self.assertFalse(any(w.state.isolated for w in service.workers))

    def test_stale_and_unknown_worker_evidence(self):
        worker = get_service().workers[0]
        for bad in ("stale", "unknown", "boolean"):
            def reply(data, _):
                return {"ID": "" if bad=="stale" else data["ID"],
                        "Hits": [{"Start": False if bad=="boolean" else 0, "End": 1,
                                  "Rule": "untrusted" if bad=="unknown" else "github-pat"}]}
            if worker.child is None:
                worker.start()
            with patch.object(worker, "exchange", reply):
                self.assertIsNone(worker.scan("generated"))
                self.assertFalse(worker.state.initialized)
