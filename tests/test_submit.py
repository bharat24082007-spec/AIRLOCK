"""Submission uses the same mandatory local engine policy and a distinct receipt."""
import sys
import tempfile
from pathlib import Path
import unittest
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"engine"))
import host
from pipeline import get_service

SITE="https://chatgpt.com"


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db=Path(folder.name)/"events.sqlite"
        self.key=str(uuid.uuid4())

    def send(self,op,origin=SITE,**body):
        return host.handle(dict(op=op,id=self.key,origin=origin,**body),origin,self.db)

    def test_release_identity(self):
        self.assertEqual(self.send("submit",text="Hello there")["status"],"allow")
        self.assertEqual(self.send("submit",text="changed"),host.ERROR)
        self.assertEqual(self.send("finish",outcome="inserted"),host.ERROR)
        for _ in range(2):
            self.assertEqual(self.send("finish",outcome="released")["status"],"ack")
        self.assertEqual(self.send("finish",outcome="cancelled"),host.ERROR)
        events=host.history(self.db,"history")["events"]
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]["action"],"submit")
        self.assertEqual(events[0]["enforcement"],"released")

    def test_scope_and_shape(self):
        for req in [dict(text=1),dict(text=""),dict(text="hi",extra="submit"),dict(text="x"*16385),
                    dict(text="hello",origin="https://mail.google.com")]:
            self.assertEqual(self.send("submit",**req),host.ERROR)
        self.assertFalse(self.db.exists())
        self.assertEqual(self.send("scan",text="draft")["status"],"allow")
        self.assertEqual(self.send("finish",outcome="released"),host.ERROR)

    def test_block_is_final_for_original(self):
        secret="Paper_Synthetic45!"
        result=self.send("submit",text="my password is "+secret)
        self.assertEqual(result["status"],"block")
        for outcome in ("released","allowed_once"):
            self.assertEqual(self.send("finish",outcome=outcome),host.ERROR)
        self.assertEqual(self.send("finish",outcome="sanitized")["status"],"ack")
        self.assertNotIn(secret.encode(),self.db.read_bytes())
        self.assertNotIn(secret,str(host.history(self.db,"history")))

    def test_previous_misses(self):
        for value,text in [("lab-code-660","Try signing in with lab-code-660 as the password"),
                           ("invalid blue lab moon","Temporary passphrase is invalid blue lab moon")]:
            result=get_service().scan(text,SITE,SITE,"submit")
            self.assertEqual(result.action,"BLOCK")
            self.assertEqual(result.verification,"verified")
            self.assertNotIn(value,result.replacement)

    def test_submit_incomplete(self):
        result=get_service().decide("hello",{"airlock":[],"presidio":[],"gitleaks":None},SITE,SITE,"submit")
        self.assertEqual(result.action,"UNABLE_TO_VERIFY")
        self.assertIsNone(result.replacement)
