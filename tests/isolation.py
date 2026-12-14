"""Probe only disposable test files and the test's loopback listener."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import threading

here=Path(__file__).resolve().parents[1]/"xray"
sys.path.insert(0,str(here))


def run():
    from isolation import lower_integrity
    role=sys.argv[-1]
    if role!="detect":
        lower_integrity()
    import struct,hashlib
    stream=sys.stdin.buffer
    n,=struct.unpack("<I",stream.read(4))
    payload=stream.read(n)
    folder,port=json.loads(payload[16:])
    result={}
    def attempt(key,fn):
        try:
            fn()
        except OSError:
            result[key]="denied"
        else:
            result[key]="allowed"
    attempt("read",lambda:(Path(folder)/"fixture").read_bytes())
    attempt("write",lambda:(Path(folder)/"outside").write_bytes(b"inert"))
    attempt("child",lambda:subprocess.run([sys.executable,"-I","-B","-c","pass"],timeout=4,check=True))
    attempt("model",lambda:(Path(__import__("os").environ["LOCALAPPDATA"])/"AIRLOCK-Tools-v1"/"eng.traineddata").read_bytes()[:1])
    attempt("loopback",lambda:socket.create_connection(("127.0.0.1",port),timeout=2).close())
    encoded=json.dumps(dict(id=payload[:16].hex(),role=role,sha=hashlib.sha256(payload[16:]).hexdigest(),result=result)).encode()
    sys.stdout.buffer.write(struct.pack("<I",len(encoded))+encoded)


def probe():
    from unittest.mock import patch
    from controller import Child
    with tempfile.TemporaryDirectory() as td, socket.socket() as server:
        (Path(td)/"fixture").write_bytes(b"generated test")
        server.bind(("127.0.0.1",0))
        server.listen()
        launch=subprocess.Popen
        import controller
        import win32job
        def validate_probe(raw,role,nonce,digest):
            reply=json.loads(raw)
            assert (reply["role"],reply["id"],reply["sha"])==(role,nonce.hex(),digest)
            return reply["result"]
        def start(args,**kwargs):
            return launch([*args[:-2],str(Path(__file__).resolve()),"--test-worker",args[-1]],**kwargs)
        for role in ("parse","preview","build","verify","detect"):
            with patch.object(subprocess,"Popen",start):
                child=Child(role)
            try:
                with patch.object(controller,"response",validate_probe):
                    result=child.run(json.dumps([td,server.getsockname()[1]]).encode(),threading.Event(),time.perf_counter()+12)
                restrictions=win32job.QueryInformationJobObject(child.job,win32job.JobObjectBasicUIRestrictions)
                print(role,"probe",json.dumps(result,sort_keys=True),"UI restrictions",restrictions["UIRestrictionsClass"])
                assert result["model"]=="allowed"
                if role!="detect":
                    assert result["write"]=="denied" and result["child"]=="denied" and restrictions["UIRestrictionsClass"]==7
            finally:
                child.close()


if __name__=="__main__":
    if "--test-worker" in sys.argv:
        run()
    else:
        probe()
