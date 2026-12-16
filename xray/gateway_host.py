"""Separate Native Messaging endpoint. No socket, path input or destination I/O."""
import json
from pathlib import Path
import re
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from gatekeeper import Session, PROTOCOL, KNOWN, require, Rejected, ID
from install_paths import DATA, INSTALLED

CALLER="chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/"
MAX_FRAME=144 << 10
MAX_STEPS=512


def unique(pairs):
    require(len(dict(pairs))==len(pairs))
    return dict(pairs)


def main():
    if sys.argv[1:2]!=[CALLER]:
        return 1
    root=DATA if INSTALLED else HERE.parent
    with (root/"origin.txt").open("rb") as configured:
        origin=configured.read(257).decode("ascii").strip()
    require(len(origin)<=256)
    fixture=bool(re.fullmatch(r"AIRLOCK-test-[a-f0-9]{16}",root.name) and re.fullmatch(r"http://127\.0\.0\.1:\d{4,5}",origin))
    if origin not in KNOWN and not fixture:
        return 1
    session=Session(root,origin,fixture)
    seen_request_ids=set()
    try:
        for _ in range(MAX_STEPS):
            prefix=sys.stdin.buffer.read(4)
            if not prefix:
                return 0
            n,=struct.unpack("<I",prefix)
            require(0<n<=MAX_FRAME)
            body=sys.stdin.buffer.read(n)
            require(len(body)==n)
            frame=json.loads(body,object_pairs_hook=unique,parse_constant=lambda _:require(False))
            require(type(frame) is dict and set(frame)=={"v","request","body"} and type(frame["v"]) is int and frame["v"]==PROTOCOL)
            request=frame["request"]
            require(type(request) is str and ID.fullmatch(request) and request not in seen_request_ids)
            seen_request_ids.add(request)
            try:
                result=session.handle(frame["body"])
                response={"ok":True,"result":result}
            except Exception:
                response={"ok":False,"result":{}}
            answer=json.dumps({"v":PROTOCOL,"request":frame["request"],**response},separators=(",",":"),allow_nan=False).encode()
            require(0<len(answer)<=MAX_FRAME)
            sys.stdout.buffer.write(struct.pack("<I",len(answer))+answer)
            sys.stdout.buffer.flush()
            if not response["ok"] or session.cancel.is_set():
                return 0
    except Exception:
        return 1
    finally:
        session.close()
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(1)
