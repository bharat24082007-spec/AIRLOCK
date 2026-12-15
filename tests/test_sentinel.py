"""Safety regressions use only retired synthetic challenge data."""
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"engine"), str(ROOT/"benchmarks")]
from score8 import decode, SITE
from pipeline import get_service
from residual import designated, survives, verify


class Sentinel(unittest.TestCase):
    def test_retired_residuals(self):
        data = (ROOT/"benchmarks/blind8.jsonl").read_text("utf8").splitlines()
        for number in (10,81,87,114,121,239,390,566,592,863,924):
            with self.subTest(row=number):
                text, gold = decode(json.loads(data[number-1])["text"])
                self.assertTrue(gold)
                decision = get_service().scan(text,SITE,SITE)
                self.assertEqual(decision.action,"BLOCK")
                self.assertEqual(decision.health,"ok")
                self.assertIn(decision.verification,("unsupported","rejected"))
                self.assertIsNone(decision.replacement)

    def test_alternates_and_fragments(self):
        for other in ("Orchard!9", "orchard%219", "Ｏrchard!9", "Orch\u200bard!9",
                      "T3JjaGFyZCE5", "rchard"):
            self.assertTrue(survives("Orchard!9",other))
        self.assertTrue(survives("café","cafe\u0301"))
        self.assertTrue(survives("café","cafe\u200b\u0301"))
        self.assertTrue(survives("apple%21","apple!"))
        self.assertFalse(survives("Orchard!9","[REDACTED]"))

    def test_replay_and_boundaries(self):
        text = "password=Orchard!9"
        result = get_service().scan(text,SITE,SITE)
        self.assertEqual(result.replacement,"password=[REDACTED]")
        f, = result.findings
        for candidate in ("[REDACTED]", "password=[REDACTED]9", text, "password="):
            self.assertEqual(verify(text,(f,),candidate),"rejected")
        shortened = replace(f,end=f.end-1,provenance=tuple(replace(h,end=f.end-1) for h in f.provenance))
        self.assertEqual(verify(text,(shortened,),"password=[REDACTED]9"),"unsupported")
        for extra in (" Orchard!9", " rchard", " T3JjaGFyZCE5", " Orchard%219", " password other"):
            self.assertNotEqual(verify(text+extra,(f,),result.replacement+extra),"verified")
        for extra in ("; token violet; b@example.invalid", "; passcode violet"):
            self.assertIsNone(get_service().scan(text+extra,SITE,SITE).replacement)
        pair = "a@example.invalid b@example.invalid"
        for mixed in ("otp violet "+pair, pair+" otp violet"):
            self.assertIsNone(get_service().scan(mixed,SITE,SITE).replacement)
        with patch("pipeline.redact",return_value="different=[REDACTED]"):
            self.assertIsNone(get_service().scan(text,SITE,SITE).replacement)

    def test_missing_engine_and_multiple(self):
        text = "password=Orchard!9\ntoken=Maple!17"
        service = get_service()
        result = service.scan(text,SITE,SITE)
        self.assertEqual(result.replacement,"password=[REDACTED]\ntoken=[REDACTED]")
        parts = service.detect(text)
        with patch.object(service,"detect",return_value={"airlock":[],"gitleaks":[]}):
            decision = service.decide(text,parts,SITE,SITE)
            self.assertEqual(decision.verification,"incomplete")
            self.assertIsNone(decision.replacement)

    def test_explicit_selection(self):
        self.assertEqual(designated("🪴 café café","café"),((2,6),(7,11)))
        for text,target in [("aaaa","aaa"),("abc",""),("bad\0","bad"),("x"*260,"x")]:
            with self.assertRaises(ValueError):
                designated(text,target)
