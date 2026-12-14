"""Fixed length-prefixed private pipes. Started only by the Windows job controller."""
import json
import hashlib
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "packages")]

def read() -> bytes:
    global identity
    header=sys.stdin.buffer.read(4)
    if not header:
        raise EOFError
    n,=struct.unpack("<I",header)
    if n>17*1024*1024:
        raise ValueError
    data=sys.stdin.buffer.read(n)
    if len(data)!=n:
        raise EOFError
    identity=dict(role=sys.argv[1],id=data[:16].hex(),sha=hashlib.sha256(data[16:]).hexdigest())
    return data[16:]


def send(value):
    encoded=json.dumps(identity | {'result':value},ensure_ascii=False,allow_nan=False).encode("utf8")
    sys.stdout.buffer.write(struct.pack("<I",len(encoded))+encoded)
    sys.stdout.buffer.flush()


def main():
    if sys.argv[1:]==["parse"]:
        data=read()
        from extract import Extraction
        ext,body=data.split(b"\n",1)
        state=Extraction()
        state.inspect(body,ext.decode("ascii"))
        send(state.result())
    elif sys.argv[1] in ("build","verify","preview"):
        from clean_worker import run
        send(run(sys.argv[1],read()))


if __name__=="__main__":
    main()
