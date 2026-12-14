"""Run with the installed X-Ray Python. Only temporary generated fixtures."""
from pathlib import Path
import base64
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"xray"))
from gatekeeper import Session, Rejected, MAX_CHUNK, MAX_FILE, sha


class Wire(unittest.TestCase):
    def setUp(self):
        self.root=tempfile.TemporaryDirectory()
        self.folder=Path(self.root.name)
        self.operation=uuid4().hex
        self.transfer=uuid4().hex
        self.session=Session(self.folder,"https://chatgpt.com",True)
        self.message("open")

    def tearDown(self):
        self.session.close()
        self.root.cleanup()

    def message(self,op,**fields):
        return self.session.handle(dict(op=op,operation=self.operation,**fields))

    def begin(self,body,ext="txt"):
        self.message("begin",file=self.transfer,sha=sha(body),size=len(body),ext=ext)

    def piece(self,body,seq=0):
        return self.message("chunk",file=self.transfer,length=len(body),seq=seq,data=base64.b64encode(body).decode())

    def test_identity_and_sequence(self):
        content=b"x"*MAX_CHUNK+b"test"
        self.begin(content)
        with self.assertRaises(Rejected):
            self.piece(content[-4:],1)
        self.assertEqual(self.piece(content[:MAX_CHUNK])["bytes"],MAX_CHUNK)
        with self.assertRaises(Rejected):
            self.piece(content[:MAX_CHUNK])
        with self.assertRaises(Rejected):
            self.message("inspect",file=self.transfer)
        self.piece(b"nope",1)
        with self.assertRaises(Rejected):
            self.message("inspect",file=self.transfer)

    def test_invalid_encoding_and_limits(self):
        self.begin(b"A")
        for data in ("QQ", "QZ==","QQ==\n"):
            with self.assertRaises(Rejected):
                self.message("chunk",file=self.transfer,seq=0,length=1,data=data)
        with self.assertRaises(Rejected):
            self.message("begin",file=uuid4().hex,sha="a"*64,size=MAX_FILE+1,ext="pdf")
        with self.assertRaises(Rejected):
            self.message("begin",file=self.transfer,sha="a"*64,size=17,ext="txt")
        with self.assertRaises(Rejected):
            self.session.handle({"op":"remove","operation":uuid4().hex,"file":self.transfer})
        self.message("remove",file=self.transfer)
        with self.assertRaises(Rejected):
            self.begin(b"A")

    def test_policy_revocation_and_exact_grant(self):
        safe=b"Local public evaluation notes"
        self.begin(safe)
        self.piece(safe)
        actual=self.message("inspect",file=self.transfer)
        self.assertEqual(actual["policy"],"ALLOW")
        row={"file":self.transfer,"sha":sha(safe),"output":False,"override":False}
        policy=self.session.policy_id
        for rows in ([row,row],[row|{"sha":"a"*64}],[row|{"output":True}]):
            with self.assertRaises(Rejected):
                self.message("approve",action="attach",selection=rows,policy=policy)
        self.message("approve",action="attach",selection=[row],policy=policy)
        (self.folder/"upload-policy.json").write_text('{"https://chatgpt.com":"deny"}')
        with self.assertRaises(Rejected):
            self.message("consume")
        with self.assertRaises(Rejected):
            self.message("released")

    def test_cancel_and_sensitive(self):
        data=b"my password is GatekeeperNeverIssued48!"
        self.begin(data)
        self.piece(data)
        r=self.message("inspect",file=self.transfer)
        self.assertEqual(r["policy"],"SANITIZE_REQUIRED")
        self.assertIn("gitleaks",{e["detector"] for e in r["engines"]})
        self.assertNotIn("GatekeeperNeverIssued",json.dumps(r))
        with self.assertRaises(Rejected):
            self.message("approve",action="attach",policy=self.session.policy_id,
                selection=[{"file":self.transfer,"sha":sha(data),"output":False,"override":True}])
        self.message("cancel")
        with self.assertRaises(Rejected):
            self.message("remove",file=self.transfer)
        self.assertNotIn(b"GatekeeperNeverIssued",(self.folder/"events.sqlite").read_bytes())

    def test_expiry_and_snapshot_revalidation(self):
        data = b"Harmless published notes"
        self.begin(data)
        self.piece(data)
        self.message("inspect",file=self.transfer)
        row = {"file":self.transfer, "sha":sha(data), "output":False, "override":False}
        self.session.files[self.transfer].chunks[0] ^= 1
        with self.assertRaises(Rejected):
            self.message("approve",action="attach",selection=[row],policy=self.session.policy_id)
        self.session.files[self.transfer].chunks[0] ^= 1
        self.session.start -= 301
        with self.assertRaises(Rejected):
            self.message("approve",action="attach",selection=[row],policy=self.session.policy_id)

    def test_changed_effective_policy_and_duplicate_origin(self):
        from unittest.mock import patch
        import gatekeeper
        with patch.object(gatekeeper,"policy_file", return_value={"changed":True}):
            self.assertNotEqual(self.session.policy_stamp()[0], self.session.policy_id)
        self.session.rules.write_text('{"https://chatgpt.com":"deny","https://chatgpt.com":"standard"}')
        with self.assertRaises(ValueError):
            self.session.policy_stamp()

    def test_missing_output_and_single_use(self):
        safe=b"Synthetic lab instructions"
        self.begin(safe)
        self.piece(safe)
        self.message("inspect",file=self.transfer)
        with self.assertRaises(Rejected):
            self.message("read",file=self.transfer,seq=0)
        self.message("approve",action="attach",policy=self.session.policy_id,
            selection=[{"file":self.transfer,"sha":sha(safe),"output":False,"override":False}])
        self.message("consume")
        with self.assertRaises(Rejected):
            self.message("consume")
        self.message("released")
        with self.assertRaises(Rejected):
            self.message("released")

    def test_verified_text_copy_and_repeated_secret(self):
        from unittest.mock import patch
        secret=b"GatekeeperNeverIssued93!"
        body=b"APP_PASSWORD="+secret+b"\nMODE=lab"
        self.begin(body,"env")
        self.piece(body)
        result=self.message("inspect",file=self.transfer)
        self.assertEqual(result["policy"],"SANITIZE_REQUIRED")
        emit=self.session.event
        def broken_audit(stage, state):
            if stage=="verification_passed":
                raise OSError("generated audit failure")
            emit(stage, state)
        with patch.object(self.session,"event",broken_audit):
            bad=self.message("sanitize",file=self.transfer,edits=[0],boxes=[],omit=[],comments=False)
            self.assertFalse(bad["verified"])
        with self.assertRaises(Rejected):
            self.message("read",file=self.transfer,seq=0)
        with self.assertRaises(Rejected):
            self.message("approve",action="attach",policy=self.session.policy_id,
                selection=[{"file":self.transfer,"sha":sha(b"APP_PASSWORD=AIRLOCK_REMOVED\nMODE=lab"),
                            "output":True,"override":False}])
        copy=self.message("sanitize",file=self.transfer,edits=[0],boxes=[],omit=[],comments=False)
        self.assertTrue(copy["verified"])
        encoded=self.message("read",file=self.transfer,seq=0)["data"]
        actual=base64.b64decode(encoded)
        self.assertEqual(actual,b"APP_PASSWORD=AIRLOCK_REMOVED\nMODE=lab")
        self.assertEqual(sha(actual),copy["sha"])
        self.message("remove",file=self.transfer)
        self.transfer=uuid4().hex
        duplicate=body+b"\nBACKUP_PASSWORD="+secret
        self.begin(duplicate,"env")
        self.piece(duplicate)
        self.message("inspect",file=self.transfer)
        bad=self.message("sanitize",file=self.transfer,edits=[0],boxes=[],omit=[],comments=False)
        self.assertFalse(bad["verified"])

    def test_warning_requires_an_approved_override(self):
        original=b"Contact reviewer at lab@example.invalid."
        self.begin(original)
        self.piece(original)
        report=self.message("inspect",file=self.transfer)
        self.assertEqual(report["policy"],"WARN")
        selection={"file":self.transfer,"sha":sha(original),"output":False,"override":False}
        with self.assertRaises(Rejected):
            self.message("approve",action="attach",selection=[selection],policy=self.session.policy_id)
        self.message("approve",action="attach",selection=[selection|{"override":True}],policy=self.session.policy_id)
        self.message("consume")
        self.message("released")

    def test_protocol_frame_and_os_caller(self):
        # Copy only public application modules to a temporary host namespace.
        repo=Path(__file__).resolve().parents[1]
        shutil.copytree(repo/"xray",self.folder/"xray",ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(repo/"engine",self.folder/"engine",ignore=shutil.ignore_patterns("__pycache__"))
        (self.folder/"origin.txt").write_text("https://chatgpt.com")
        command=[sys.executable,"-I","-B",str(self.folder/"xray"/"gateway_host.py")]
        caller="chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/"
        valid=json.dumps(dict(v=3,request=uuid4().hex,body={"op":"open","operation":uuid4().hex})).encode()
        frame=struct.pack("<I",len(valid))+valid
        for broken in (b"\xf0",struct.pack("<I",200000),frame[:-1],b"\x03\x00\x00\x00Bad"):
            result=subprocess.run([*command,caller],input=broken,capture_output=True,timeout=10)
            self.assertEqual(result.stdout,b"")
            self.assertNotEqual(result.returncode,0)
        repeated=subprocess.run([*command,caller],input=frame+frame,capture_output=True,timeout=10)
        self.assertNotEqual(repeated.returncode,0)
        self.assertTrue(repeated.stdout)
        reject=subprocess.run([*command,"chrome-extension://invalid/"],input=frame,capture_output=True,timeout=10)
        self.assertNotEqual(reject.returncode,0)
        self.assertEqual(reject.stdout,b"")


if __name__=="__main__":
    unittest.main(verbosity=2)
