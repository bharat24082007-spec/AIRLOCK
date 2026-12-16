"""Windows safety tests. Every file and destination is generated under our private test folder."""
import base64
from contextlib import closing
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import threading
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"xray"))
from controller import Inspector,Child,history,Stop
from purify import Operation,VERIFIED,choices
from publish import publish,locked
from clean_types import Refuse,Residual,digest,MAX
from wire import response,validate_reply
from clean_package import unpack,pack
from clean_text import verify_edit


class Safety(unittest.TestCase):
    def assert_cleanup(self):
        # A delete-pending entry can outlive the app handle on Windows. Never
        # remove the file from the harness. Fail if it persists past the bound.
        start = time.monotonic()
        pending = list(self.folder.glob("*.tmp"))
        if pending:
            while pending and time.monotonic()-start < .5:
                time.sleep(.005)
                pending = list(self.folder.glob("*.tmp"))
            print("Transient cleanup ms", round((time.monotonic()-start)*1000, 2))
        self.assertFalse(pending)

    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.folder=Path(cls.tmp.name)
        cls.db=cls.folder/"private"/"events.sqlite"
        cls.service=Inspector(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.service.close()
        cls.tmp.cleanup()

    def operation(self,body="password='Unused_Test_41!'\nKeep this.\n"):
        path=self.folder/"source & test.txt"
        path.write_text(body,encoding="utf8")
        op=Operation(self.service,path,self.service.inspect(path))
        p=op.plan.copy()
        p["edits"]=[choices(op.report)[0][0]]
        return op,p

    def test_complete(self):
        op,p=self.operation()
        original=op.path.read_bytes()
        self.assertEqual(op.run(p),VERIFIED)
        dest=self.folder/"ok.txt"
        self.assertTrue(op.export(dest))
        self.assertEqual(op.path.read_bytes(),original)
        self.assertEqual(dest.read_bytes(),b"password='AIRLOCK_REMOVED'\r\nKeep this.\r\n")
        for ext in ("txt","json"):
            receipt=self.folder/("proof."+ext)
            op.save_receipt(receipt)
            for marker in (b"Unused_Test",b"source & test",str(self.folder).encode()):
                self.assertNotIn(marker,receipt.read_bytes())
                self.assertNotIn(marker,self.db.read_bytes())
        self.assertRaises(Residual,op.export,self.folder/"again.txt")
        stages=[row["enforcement"] for row in history(self.db,"history")["events"] if row["id"].startswith(op.uid)]
        self.assertEqual(stages[::-1],["requested","approved","transformation_started","candidate_generated",
            "verification_started","original_verified","verification_passed","export_requested","output_exported"])

    def test_residual(self):
        op,p=self.operation("password='Unused_Test_41!'\nbackup password='Unused_Test_41!'\n")
        self.assertEqual(op.run(p),"FAILED")
        self.assertFalse(op.blob)
        self.assertRaises(Residual,op.export,self.folder/"leak.txt")
        self.assertRaises(Residual,verify_edit,b"keep X",b"lost AIRLOCK_REMOVED","txt",[[0,5,6]])

    def test_change_and_tampering(self):
        op,p=self.operation()
        op.path.write_bytes(b"external edit")
        self.assertEqual(op.run(p),"UNSUPPORTED")
        self.assertEqual(op.reason,"original_changed")
        for action in ("edit","blob","plan"):
            op,p=self.operation()
            self.assertEqual(op.run(p),VERIFIED)
            if action=="edit":
                op.path.write_bytes(b"external edit after check")
            elif action=="blob":
                op.blob+=b"revision"
            else:
                op.plan["edits"]=[]
            dest=self.folder/"bad.txt"
            self.assertFalse(op.export(dest))
            self.assertFalse(dest.exists())

    def test_paths(self):
        path=self.folder/"exists.txt"
        path.write_bytes(b"existing")
        link=self.folder/"alias.txt"
        os.link(path,link)
        for p in (path,link,Path(str(path)+":x.txt"),self.folder/"NUL.txt",self.folder/".."/"outside.txt"):
            self.assertRaises(Refuse,publish,p,b"unsafe","txt",lambda _:None)
        self.assertEqual(path.read_bytes(),b"existing")
        for alias in (path, link):
            with self.assertRaisesRegex(Refuse, "multiple_links"), locked(alias, source=True):
                self.fail("multiply linked original opened")
        link.unlink()
        with locked(path,True):
            self.assertRaises(OSError,path.write_bytes,b"external")

    def test_junction(self):
        import _winapi
        alias=self.folder/"junction"
        _winapi.CreateJunction(str(self.folder),str(alias))
        try:
            self.assertRaises(Refuse,publish,alias/"bad.txt",b"unsafe","txt",lambda _:None)
        finally:
            alias.rmdir()

    def test_race_and_cleanup(self):
        dest=self.folder/"race.txt"
        def race(_):
            dest.write_bytes(b"other")
        self.assertRaises(OSError,publish,dest,b"test","txt",race)
        self.assertEqual(dest.read_bytes(),b"other")
        def cancel(_):
            raise Stop
        self.assertRaises(Stop,publish,self.folder/"cancel.txt",b"cancel","txt",cancel)
        self.assertFalse((self.folder/"cancel.txt").exists())
        self.assert_cleanup()

    def test_interrupted_stage(self):
        import subprocess
        program="""import sys,os
from pathlib import Path
sys.path.insert(0,'xray')
from publish import publish
publish(Path(sys.argv[1]),b'test','txt',lambda b:os._exit(61))
"""
        dest=self.folder/"interrupted.txt"
        result=subprocess.run([sys.executable,"-I","-B","-c",program,str(dest)],timeout=15)
        self.assertEqual(result.returncode,61)
        self.assertFalse(dest.exists())
        self.assert_cleanup()

    def test_transparency_and_ocr(self):
        from PIL import Image,ImageDraw,ImageFont
        pic=Image.new("RGBA",(800,260),"white")
        pic.putpixel((770,80),(32,75,119,130))
        draw=ImageDraw.Draw(pic)
        for y,label in ((18,"MARKER"),(142,"Keep these words")):
            draw.text((50,y),label,fill="black",font=ImageFont.truetype("arial.ttf",52))
        original=self.folder/"alpha.png"
        pic.save(original)
        report=self.service.inspect(original)
        for box,expected in (([1,640,0,730,90],"FAILED"),([1,0,0,520,110],VERIFIED)):
            op=Operation(self.service,original,report)
            p=op.plan.copy()
            p.update(boxes=[box],targets=["marker"])
            self.assertEqual(op.run(p),expected)
            if expected==VERIFIED:
                dest=self.folder/"alpha-out.png"
                self.assertTrue(op.export(dest))
                with Image.open(dest) as result:
                    self.assertEqual(result.getpixel((770,80)),(32,75,119,130))
                    self.assertEqual(result.getpixel((50,50)),(0,0,0,255))
            else:
                self.assertFalse(op.blob)

    def test_partial_and_signed(self):
        from PIL import Image
        import pikepdf as q
        blank=self.folder/"blank.png"
        Image.new("RGB",(160,120),"white").save(blank)
        op=Operation(self.service,blank,self.service.inspect(blank))
        self.assertEqual(op.run(op.plan),"PARTIALLY_VERIFIED")
        self.assertFalse(op.blob)
        src=self.folder/"placeholder.pdf"
        with q.new() as pdf:
            pdf.add_blank_page()
            pdf.Root.Perms=q.Dictionary()
            pdf.save(src)
        op=Operation(self.service,src,self.service.inspect(src))
        self.assertEqual(op.run(op.plan),"UNSUPPORTED")

    def test_skip_flagged_member(self):
        import zipfile,io
        z=bytearray(pack({"note.txt":b"retain data","unknown.bin":b"blocked"}))
        for off in (z.index(b"PK\x03\x04",1)+6,z.index(b"PK\x01\x02",z.index(b"PK\x01\x02")+1)+8):
            z[off]|=1
        path=self.folder/"flagged.zip"
        path.write_bytes(z)
        op=Operation(self.service,path,self.service.inspect(path))
        plan=op.plan.copy()
        plan["omit"]=[2]
        self.assertEqual(op.run(plan),VERIFIED)
        with zipfile.ZipFile(io.BytesIO(op.blob)) as out:
            self.assertEqual(out.namelist(),["note.txt"])

    def test_worker_loss(self):
        op,p=self.operation()
        normal=Child.exchange
        def kill(child,data):
            if child.role=="build":
                child.proc.kill()
            return normal(child,data)
        with patch.object(Child,"exchange",kill):
            self.assertEqual(op.run(p),"FAILED")
        t=time.perf_counter()
        op,p=self.operation()
        self.assertEqual(op.run(p),VERIFIED)
        print("Transform recovery including reinspection ms",round(1000*(time.perf_counter()-t),2))

    def test_inflight_cancel(self):
        op,p=self.operation()
        marks=[]
        def cancel():
            marks.append(time.perf_counter())
            op.cancel.set()
        threading.Timer(.08,cancel).start()
        self.assertEqual(op.run(p),"CANCELLED")
        print("In-flight cancellation ms",round(1000*(time.perf_counter()-marks[0]),2))
        self.assertFalse(op.blob)

    def test_wire(self):
        nonce=os.urandom(16)
        sha=digest(b"test")
        envelope=dict(role="verify",id=nonce.hex(),sha=sha,result={})
        for change in (dict(role="build"),dict(id="stale"),dict(sha="stale"),dict(extra=1),dict(result=[])):
            self.assertRaises(Residual,response,json.dumps(envelope|change).encode(),"verify",nonce,sha)
        invalid={"format":"png","status":"complete","items":[{"member":"","format":"png","status":"complete","size":6}],
                 "notes":[],"issues":[],"parts":[],"versions":{},"times":{},"ocr":[]}
        self.assertRaises(Residual,response,json.dumps(envelope|dict(role="parse",result=invalid)).encode(),"parse",nonce,sha)
        for data in (b"{}",b"[]",b'{"x":1,"x":1}',b'{"x":NaN}'):
            self.assertRaises(Residual,response,data,"verify",nonce,sha)
        op,p=self.operation()
        for result in (dict(checks=[],count=1,pages=1,confidence=[],sha=sha),
                       dict(count=0),dict(count=1,blob="x",sha=sha,status="exported")):
            self.assertRaises(Residual,validate_reply,result,"verify",p,b"test")
        payload=dict(count=1,blob=base64.b64encode(b"x"*(MAX+1)).decode(),sha=sha)
        self.assertRaises(Residual,validate_reply,payload,"build",p)
        self.assertRaises(Refuse,unpack,pack({"../escape":b"hello"}))
        self.assertRaises(Refuse,unpack,pack({"A.txt":b"1","a.txt":b"2"}))

    def test_cancelled_or_partial_cannot_publish(self):
        op,p=self.operation()
        op.cancel.set()
        self.assertEqual(op.run(p),"CANCELLED")
        self.assertRaises(Residual,op.export,self.folder/"no.txt")
        self.assertRaises(Residual,op.run,p)


if __name__=="__main__":
    unittest.main(verbosity=2)
