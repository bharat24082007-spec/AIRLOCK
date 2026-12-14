"""Exercise AIRLOCK's own v2 binaries over local pipes. No browser registration required."""
from pathlib import Path
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid
from unittest.mock import patch

ENGINE = Path(__file__).resolve().parents[1]/"engine"
sys.path.insert(0, str(ENGINE))
import host

origin = "https://chatgpt.com"
canary = "proto-canary@example.invalid"


def packet(op="history", **kwargs):
    return {"v":2, "request":str(uuid.uuid4()),
            "body":{"op":op,"origin":origin,"id":str(uuid.uuid4()), **kwargs}}


def frame(body):
    payload = json.dumps(body).encode() if not isinstance(body, bytes) else body
    return struct.pack("<I",len(payload))+payload


def run(folder, wire):
    result = subprocess.run([sys.executable,"-I","-S","-B",str(folder/"host.py"),host.CALLER],
                            input=wire, capture_output=True, timeout=28, check=True)
    assert not result.stderr and canary.encode() not in result.stdout
    replies = []
    buf = result.stdout
    while buf:
        length, = struct.unpack("<I",buf[:4])
        assert 0 < length <= host.FRAME_LIMIT
        replies.append(json.loads(buf[4:4+length]))
        buf = buf[4+length:]
    return replies


with patch.object(host.time, "monotonic", return_value=0):
    connection = host.Connection()
    for _ in range(96):
        assert connection.accept(packet())
    try:
        connection.accept(packet())
    except ValueError:
        print("PASS deterministic rate rejection at frame 97")
    else:
        raise AssertionError("missing rate limit")

with tempfile.TemporaryDirectory() as td:
    folder = Path(td)
    for f in [*ENGINE.glob("*.py"),ENGINE/"policy.json"]:
        shutil.copyfile(f, folder/f.name)
    (folder/"origin.txt").write_text(origin,encoding="ascii")
    cases = [b"\0"*4, b"\x01",struct.pack("<I",host.FRAME_LIMIT+1),frame(b'{'),frame(b'\xff'),
             frame(b'{"x":2,"x":1}'),frame(b'[]')[:-1],frame(b'NaN')]
    for wire in cases:
        assert run(folder,wire)==[]
    print("PASS invalid frame lengths, truncated header/body, JSON, duplicates, nonfinite and encoding",len(cases))
    bad = [[],{},packet() | {"v":3},packet() | {"request":True},packet() | {"body":False},
           packet("retain",limit=True),packet("scan",text=42),packet("scan",text="x"*16385),
           packet("scan",text="wrong",origin="https://chatgpt.com.invalid"),packet("scan",text="test",extra=1)]
    replies = run(folder,b"".join(map(frame,bad)))
    assert len(replies)==len(bad) and all(r.get("body",r)==host.ERROR for r in replies)
    print("PASS bad schemas, versions, origins, sizes and types", len(bad))
    first=packet("scan",text=canary)
    second=packet("scan",text="okay")
    invalid=packet("finish",outcome="inserted",id=first["body"]["id"])
    items=[first,second | {"request":first["request"]},invalid,packet("scan",text="\ud800"),
           packet("scan",text="🪴"*4097),packet("scan",text="hello नमस्ते"),packet("history")]
    answers=run(folder,b"".join(map(frame,items)))
    assert [r.get("body",r)["status"] for r in answers]==["block","error","error","error","error","allow","report"]
    assert answers[0]["body"]["verified"] and answers[-1]["body"]["total"]==4
    db=folder/"events.sqlite"
    assert canary.encode() not in db.read_bytes()
    print("PASS request replay, illegal transition, lone surrogate, UTF-8 cap, Unicode recovery and storage")
    burst=run(folder,b"".join(frame(packet("finish",outcome="stale")) for _ in range(300)))
    assert 1 <= len(burst) <= 300 and all(r.get("body",r)==host.ERROR for r in burst)
    print("PASS bounded burst 300 invalid receipts, responses",len(burst))
    assert run(folder,frame(packet("history")))[0]["body"]["total"]==4
    print("PASS new connection after EOF")
