"""Only run with the pinned file runtime. Uses a fresh temporary database and synthetic files."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"xray"))
import controller
from controller import Child, Inspector, history
from extract import Extraction
import win32job


def zipped(name,content):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:
        z.writestr(name,content)
    return stream.getvalue()


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.folder=Path(cls.temp.name)
        cls.db=cls.folder/"private"/"events.sqlite"
        cls.inspector=Inspector(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.inspector.close()
        cls.temp.cleanup()

    def inspect(self,data,name="example.txt",**options):
        path=self.folder/name
        path.write_bytes(data)
        return self.inspector.inspect(path,**options)

    def test_job(self):
        with contextlib.closing(Child("parse")) as child:
            cfg=win32job.QueryInformationJobObject(child.job,win32job.JobObjectExtendedLimitInformation)
            self.assertEqual(cfg["JobMemoryLimit"],640<<20)
            self.assertEqual(cfg["BasicLimitInformation"]["ActiveProcessLimit"],1)
            self.assertEqual(cfg["BasicLimitInformation"]["PerProcessUserTimeLimit"],200000000)
            self.assertEqual(win32job.QueryInformationJobObject(child.job,win32job.JobObjectBasicAccountingInformation)["ActiveProcesses"],1)

    def test_cancel(self):
        cancel=threading.Event()
        markers=[]
        def signal():
            markers.append(time.perf_counter())
            cancel.set()
        def update(p,stage):
            if p==20:
                threading.Timer(.025,signal).start()
        r=self.inspect(b"test",cancel=cancel,progress=update)
        self.assertEqual(r["status"],"cancelled")
        print("Cancellation ms",round((time.perf_counter()-markers[0])*1000,1))
        self.assertEqual(history(self.db,"history")["events"][0]["enforcement"],"cancelled")

    def test_failure_recovery(self):
        self.inspect(b"Warm up")
        exchange=Child.exchange
        def interrupt(child,data):
            if child.role=="parse":
                child.proc.kill()
            return exchange(child,data)
        with patch.object(Child,"exchange",interrupt):
            r=self.inspect(b"break a disposable process")
        self.assertEqual(r["status"],"parser_failure")
        self.assertEqual(r["integrity"],"verified")
        r=self.inspect(b"Real recovery")
        self.assertEqual(r["status"],"complete")
        print("First healthy retry ms",r["duration_ms"])

    def test_external_edit(self):
        def modify(p,stage):
            if p==20:
                (self.folder/"example.txt").write_bytes(b"changed by fixture owner")
        r=self.inspect(b"before",progress=modify)
        self.assertEqual(r["integrity"],"changed")
        self.assertEqual(r["status"],"partial")
        self.assertNotEqual(r["sha256"],r["after_sha256"])

    def test_retention(self):
        self.assertEqual(history(self.db,"retain",100)["retention"],100)
        def remove(p,stage):
            if p==20:
                history(self.db,"clear")
        r=self.inspect(b"never restore after clear",progress=remove)
        self.assertEqual(r["activity"],"removed")
        self.assertEqual(history(self.db,"history")["total"],0)

    def test_no_values(self):
        data=b"note\nmy password is UniqueCanaryNoService43!\nqa-case@lab.invalid"
        r=self.inspect(data,"draft & invalid-command.txt")
        self.assertEqual(r["integrity"],"verified")
        self.assertTrue(any(f["location"]["line"]==2 and f["category"]=="password" for f in r["findings"]))
        self.assertEqual({s["detector"] for s in r["engines"] if s["available"]},{"airlock","presidio","gitleaks"})
        for marker in (b"UniqueCanary",b"qa-case",b"invalid-command"):
            self.assertNotIn(marker,json.dumps(r).encode())
            self.assertNotIn(marker,self.db.read_bytes())

    def test_timeout(self):
        r=self.inspect(b"bounded",timeout=.001)
        self.assertEqual(r["status"],"limit")

    def test_untrusted_names(self):
        for name in ("../x","/x",r"C:\x",r"..\x","x:stream"):
            r=self.inspect(zipped(name,"hi"),"a.zip")
            self.assertIn("unsafe_member",r["issues"])
        self.assertFalse((self.folder/"x").exists())

    def test_encrypted_bit(self):
        # Check early refusal, not decryption. No cryptographic test data is needed.
        data=bytearray(zipped("secret","fixture"))
        for at in (6,data.index(b"PK\x01\x02")+8):
            data[at]|=1
        self.assertEqual(self.inspect(data,"guard.zip")["status"],"encrypted")

    def test_literal_ui_content(self):
        data=b"<script>not-a-command</script>\nmy password is NeverValid017!"
        r=self.inspect(data,"sample.txt")
        self.assertNotIn("<script>",json.dumps(r))
        self.assertNotIn("NeverValid",json.dumps(r))

    def test_zip_nested_line(self):
        data=zipped("keys.zip",zipped(".env","item\npassword=NoRealAccount88!"))
        r=self.inspect(data,"nested.zip")
        self.assertTrue(any(f["location"]=={"member":"1/1","line":2} for f in r["findings"]))
        self.assertFalse((self.folder/".env").exists())

    def test_xml(self):
        clean=self.inspect(b"<root>\n<!-- my password is InertExample902! -->\n</root>","example.xml")
        self.assertTrue(any(f["location"]=={"field":"xml-source","line":2} and
                            f["category"]=="password" for f in clean["findings"]))
        r=self.inspect(b'<!DOCTYPE root [<!ENTITY dummy "unused">]><root>&dummy;</root>',"b.xml")
        self.assertEqual(r["status"],"corrupt")
        self.assertFalse(r["engines"])

    def test_limits(self):
        r=self.inspect(zipped("part",b"0"*((8<<20)+1)),"part.zip")
        self.assertEqual(r["status"],"limit")
        self.assertEqual(r["integrity"],"verified")
        r=self.inspect(b"X"*(513*1024))
        self.assertEqual(r["status"],"limit")

    def test_no_parser_network(self):
        calls=[]
        def audit(event,args):
            if calls is not None and (event.startswith("socket.") or event=="subprocess.Popen"):
                calls.append(event)
                raise PermissionError
        sys.addaudithook(audit)
        try:
            scan=Extraction()
            scan.inspect(zipped("note.xml",'<note url="https://example.invalid/">documentation</note>'),"zip")
            self.assertEqual(scan.result()["status"],"complete")
            self.assertFalse(calls)
        finally:
            # The audit hook persists. Disable this test's interception after its scope.
            calls=None


if __name__=="__main__":
    unittest.main(verbosity=2)
