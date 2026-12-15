"""Test launcher roles using generated files only. Stop if host commit headroom is low."""
from contextlib import ExitStack, closing
import ctypes as c
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid
import msvcrt
import win32api

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from isolation import installation, Process, K, A, identity, require
sys.path.insert(0,str(HERE.parent/"scripts"))
from stage import copy

PROBE = """
import ctypes as c, json, mmap, pathlib, sys, time
request = json.loads(sys.stdin.buffer.readline())
k = c.WinDLL("kernel32",use_last_error=True)
path = pathlib.Path(request["Path"])
if request.get("Mode") == "spin":
    print("running",flush=True)
    end = time.monotonic()+1.5
    while time.monotonic()<end:
        pass
elif request.get("Mode") == "recover":
    try:
        state = path.read_bytes()==b"synthetic"
    except OSError:
        state = False
    print(json.dumps(dict(state=state)))
else:
    k.VirtualAlloc.restype=c.c_void_p
    def charge(n):
        address = k.VirtualAlloc(None,c.c_size_t(n),0x3000,4)
        if not address:
            return c.get_last_error()
        if not k.VirtualFree(c.c_void_p(address),0,0x8000):
            raise OSError()
        return 0
    small = charge(65536)
    large = charge(1537<<20)
    try:
        with mmap.mmap(-1,1537<<20):
            mapped = True
    except OSError:
        mapped = False
    handle = c.c_void_p(request["Sentinel"])
    try:
        size = c.c_longlong()
        inherited = bool(k.GetFileSizeEx(handle,c.byref(size))) and size.value == 73727
    except OSError as exc:
        if exc.winerror not in (6,-1073741816):
            raise
        inherited = False
    try:
        with path.open("xb") as out:
            out.write(b"synthetic")
        created = True
    except OSError:
        created = False
    print(json.dumps(dict(fileInherited=inherited,small=small==0,privateDenied=large in (8,14,1455),
                          mapped=mapped,created=created)))
"""


def interpreter(folder: Path, roles: list) -> list:
    # Disposable copy. No added grants on actual worker images.
    folder.mkdir()
    cmd = [str(Path(os.environ["SYSTEMROOT"])/"System32"/"icacls.exe"),str(folder),"/grant:r"]
    for kind,role in roles:
        with identity(installation(kind).name+("-"+role if role else "")) as sid:
            name = c.c_wchar_p()
            require(A.ConvertSidToStringSidW(sid,c.byref(name)))
            try:
                cmd.append("*"+name.value+":(OI)(CI)RX")
            finally:
                K.LocalFree(name)
    subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    root = Path(sys.base_prefix)
    for item in ("python.exe","DLLs","Lib",*[p.name for p in root.glob("*.dll")]):
        copy(root/item,folder/item)
    return [str(folder/"python.exe"),"-I","-B","-S","-c","import sys;sys.stderr=sys.stdout;"+PROBE]



def main() -> None:
    roles = [(kind,"") for kind in ("bridge","cli","nlp")]
    roles += [("parsers",role) for role in ("parse","build","verify","preview")]
    with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
        command = interpreter(Path(td)/"runtime",roles)
        marker = stack.enter_context((Path(td)/"sentinel").open("xb"))
        marker.write(bytes(73727))
        marker.flush()
        sentinel = msvcrt.get_osfhandle(marker.fileno())
        os.set_handle_inheritable(sentinel,True)
        # Positive control for the deliberately inheritable sentinel.
        startup = subprocess.STARTUPINFO(lpAttributeList={"handle_list":[sentinel]})
        positive = subprocess.check_output(command,input=json.dumps(
            dict(Sentinel=sentinel,Path=str(Path(td)/"lab"))).encode(),startupinfo=startup,timeout=12,
            creationflags=subprocess.CREATE_NO_WINDOW) if win32api.GlobalMemoryStatusEx()["AvailPageFile"] >= 4<<30 else None
        if not positive:
            raise RuntimeError("insufficient commit headroom")
        check = json.loads(positive)
        assert check["fileInherited"] and check["mapped"] and not check["privateDenied"]
        for kind,role in roles:
            if win32api.GlobalMemoryStatusEx()["AvailPageFile"] < 4<<30:
                raise RuntimeError("insufficient commit headroom")
            folder = installation(kind)
            profile = folder.name + ("-"+role if role else "")
            path = Path(os.environ["LOCALAPPDATA"])/"Packages"/profile/"AC"/uuid.uuid4().hex

            if not path.parent.is_dir():
                raise FileNotFoundError("package state")

            def launch(mode: str) -> Process:
                p = Process(folder,command,role=role)
                p.stdin.write(json.dumps(dict(Mode=mode,Path=str(path),Sentinel=sentinel)).encode()+b"\n")
                p.stdin.close()
                return p

            def run(mode: str) -> dict:
                with closing(launch(mode)) as p:
                    p.wait(12)
                    assert p.poll() == 0, (kind, mode, p.poll(), p.stdout.read(120))
                    return json.loads(p.stdout.read(1024))

            try:
                result = run("commit")
                assert result["privateDenied"] and result["small"] and not result["fileInherited"], result
                with closing(launch("spin")) as a, closing(launch("spin")) as b:
                    time.sleep(.5)
                    assert a.poll() is None and b.poll() is None
                    for p in (a,b):
                        p.kill()
                        p.wait(3)
                        assert p.poll() == 1
                        assert p.stdout.readline().strip() == b"running"
                recovered = run("recover")
                print(role or kind, json.dumps(result,sort_keys=True), "reopened",recovered["state"])
            finally:
                if path.exists() and path.read_bytes() == b"synthetic":
                    path.unlink()


if __name__ == "__main__":
    main()
