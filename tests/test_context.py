from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"engine"))
from contextual import classify, disclosures, interpret
from model import Hit, policy_file
from pipeline import DEFAULT, get_service

SITE = "https://chatgpt.com"


class ContextTests(unittest.TestCase):
    def test_disclosures(self):
        service = get_service()
        for label in ["my password is", "temporary PIN is", "access code:", "api key is",
                      "recovery code is", "authentication token is", "connection string is",
                      "mera password hai", "मेरा पासवर्ड है", "पिन है"]:
            for value in ["LabNeverLive!7", "007134", "demo orchard phrase"]:
                result = service.scan("🌏 "+label+" "+value,SITE,SITE)
                self.assertEqual(result.action,"BLOCK",label)
                self.assertEqual(result.verification,"verified")
                self.assertNotIn(value, result.replacement)
                self.assertNotIn(value, result.explanation)

    def test_syntax_and_discussion(self):
        for text in ["password=os.getenv('PASS')","password == ''","apiKey=config.publicKey;",
                     "if (password === null) return", "secret_key=getSecret()",
                     "password={{ secrets.PASS }}", "api_key=<YOUR_API_KEY>",
                     "What is my password?", "My password is expired", "पासवर्ड क्या है?",
                     "your token is invalid", "how do I reset a PIN?"]:
            self.assertEqual(get_service().scan(text,SITE,SITE).action,"ALLOW",text)
        for text in ["# password='lab!demo'", 'setPassword("dummy!03")',
                     'password = "demo!3', "password=demo\nmy password is demo9X",
                     "api_key = " + "af6c"*16, "curl --password 'demo%13'"]:
            self.assertEqual(get_service().scan(text,SITE,SITE).action,"BLOCK",text)

    def test_phase6_disclosure_forms(self):
        cases=("Mot de passe : LabEmpty62!", "Mi contraseña es LabEmpty62!",
               "export PILOT_PWD='LabEmpty62!'", "[sandbox]\nmode=lab\nTOKEN=LabEmpty62!",
               "Authorization: Bearer SérieDemoLabEmpty62",
               "Set password to LabEmpty62!\nFallback factor: SecondUnused82")
        for body in cases:
            result=get_service().scan(body,SITE,SITE)
            self.assertEqual(result.action,"BLOCK",body.split()[0])
            if "mode=lab" in body:
                self.assertEqual(result.verification,"unsupported")
                self.assertIsNone(result.replacement)
                continue
            self.assertEqual(result.verification,"verified")
            self.assertNotIn("LabEmpty62",result.replacement)
            self.assertNotIn("SecondUnused82",result.replacement)

    def test_phase5_missed_drafts(self):
        for body in ("My password for the new workspace is DemoUnused28",
                     "export APP_PASSWORD='DemoUnused28'", "Our access phrase reads DemoUnused28",
                     "<password>DemoUnused28</password>", "[lab]\ntoken=DemoUnused28"):
            result=get_service().scan(body,SITE,SITE)
            self.assertEqual(result.action,"BLOCK")
            self.assertEqual(result.verification,"verified")
            self.assertNotIn("DemoUnused28",result.replacement)
        for body in ("const pin = form.querySelector('input');",
                     "session_id=056446da-68dd-4134-aeef-6d3cf424a56c",
                     "Ticket reference 8173352817", "Batch number 9420100782"):
            self.assertIn(get_service().scan(body,SITE,SITE).action,("ALLOW","WARN"))

    def test_phase4_missed_drafts(self):
        for text in ("Reply:\nUse OnlyInAFable!28 for your password.",
                     "The password for this lab is N0Site-Bear!37",
                     "They assigned no-login.apricot-89 as my password.",
                     "パスワード: TestNoAccess-7"):
            result=get_service().scan(text,SITE,SITE)
            self.assertEqual(result.action,"BLOCK")
            self.assertEqual(result.verification,"verified")

    def test_formats(self):
        for tag, text in [("json",'{"x":7}'),("source","def sample(): pass"),
                          ("comment","# demo"), ("example-credential","sample token"), ("yaml-like","name: value"),("toml-compatible",'name="dev"'),
                          ("shell","export A=2"),("documentation","README"),("log","ERROR"),
                          ("environment","$HOME"),("authentication","my PIN"),
                          ("public-identifier","trace ID"),("digest-like","b6"*32),
                          ("uuid","a"*8+"-0000-4444-bbbb-"+"0"*12),
                          ("placeholder","<password>"),("conversation","Hello")]:
            self.assertIn(tag,classify(text))
        self.assertTrue(classify("["*16384))
        with self.assertRaises(ValueError):
            disclosures("password is "+"x"*1025)

    def test_generic_exception_narrow(self):
        digest = "1af9"*16
        for key,rule,keep in [("cache_key","generic-api-key",False),
                              ("cache_key","provider",True),("api_key","generic-api-key",True)]:
            text=key+"="+digest
            hit=Hit("api_key","gitleaks","8",rule,len(key)+1,len(text),.91,"critical","vendor-rule")
            self.assertEqual(bool(interpret(text,[hit])),keep)

    def test_destination_integrity(self):
        service=get_service()
        for mode, action in [("strict","BLOCK"),("standard","WARN"),("sanitize","SANITIZE")]:
            cfg=service.cfg
            self.addCleanup(setattr,service,"cfg",cfg)
            service.cfg=cfg | {"destinations":{SITE:{"kind":"private","paste":mode}}}
            result=service.scan("order #8145345622",SITE,SITE)
            self.assertEqual(result.action,action)
            self.assertEqual(result.destination,"private")
            self.assertEqual(service.scan("my password is Fake456!",SITE,SITE).action,"BLOCK")
            self.assertEqual(service.scan("hello",SITE+".invalid",SITE).action,"UNABLE_TO_VERIFY")
            service.cfg=cfg

    def test_policy_corruption(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"policy"
            for text in ['{"timeout_ms":1,"timeout_ms":2}',"x"*65537,
                         json.dumps(policy_file(DEFAULT)|{"destinations":{"https://*.test":{"kind":"private","paste":"standard"}}})]:
                p.write_text(text)
                with self.assertRaises(ValueError):
                    policy_file(p)
