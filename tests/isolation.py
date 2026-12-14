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
    attempt("loopback",lambda:socket.create_connection(("127.0.0.1",port),timeout=2).close())
    encoded=json.dumps(dict(id=payload[:16].hex(),role="verify",sha=hashlib.sha256(payload[16:]).hexdigest(),result=result)).encode()
    sys.stdout.buffer.write(struct.pack("<I",len(encoded))+encoded)


def probe():
    from unittest.mock import patch
    from controller import Child
    with tempfile.TemporaryDirectory() as td, socket.socket() as server:
        (Path(td)/"fixture").write_bytes(b"generated test")
        server.bind(("127.0.0.1",0))
        server.listen()
        launch=subprocess.Popen
        def start(args,**kwargs):
            return launch([*args[:-2],str(Path(__file__).resolve()),"--test-worker"],**kwargs)
        with patch.object(subprocess,"Popen",start):
            child=Child("verify")
        try:
            result=child.run(json.dumps([td,server.getsockname()[1]]).encode(),threading.Event(),time.perf_counter()+12)
            print("Low integrity test worker in production job",result)
            assert result["write"]=="denied" and result["child"]=="denied"
        finally:
            child.close()


if __name__=="__main__":
    if "--test-worker" in sys.argv:
        run()
    else:
        probe()
