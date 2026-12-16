"""Exercise actual launcher identities with a private, test-only Windows probe binary."""
from contextlib import ExitStack, closing
import ctypes as c
import ipaddress
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"xray"))
import controller
from container_win import A, K, ROOT, Process, identity, installation, require


def endpoint(stack: ExitStack, addr: str) -> str:
    server = stack.enter_context(socket.socket())
    server.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    server.bind((addr, 0))
    server.listen(16)
    return f"{addr}:{server.getsockname()[1]}"


def grant(binary: Path, profile: str) -> None:
    with identity(profile) as sid:
        name = c.c_wchar_p()
        require(A.ConvertSidToStringSidW(sid, c.byref(name)))
        try:
            cmd = Path(os.environ["SYSTEMROOT"])/"System32"/"icacls.exe"
            subprocess.run([str(cmd), str(binary), "/grant:r", "*" + name.value + ":RX"],
                           check=True, stdout=subprocess.DEVNULL)
        finally:
            K.LocalFree(name)


def probe(binary: Path, folder: Path, data: bytes, role: str) -> dict:
    def launch(root, args, *, job, role):
        assert args[-1] == role and root == folder
        return Process(root, [str(binary)], job=job, role=role)

    start = time.monotonic()
    with ExitStack() as stack:
        if role in ("gitleaks", "presidio", "cli"):
            proc = stack.enter_context(closing(Process(folder, [str(binary)])))
        else:
            with patch.object(controller, "Process", launch):
                child = stack.enter_context(closing(controller.Child(role)))
            proc = child.proc
        init_ms = round((time.monotonic()-start)*1000, 2)
        proc.stdin.write(data)
        proc.stdin.close()
        proc.wait(12)
        result = json.loads(proc.stdout.read(1024))
        print(role, "init_ms", init_ms, json.dumps(result, sort_keys=True), flush=True)
        return result


def protocol() -> None:
    from io import BytesIO
    from types import SimpleNamespace
    import struct
    from clean_types import check, Residual
    from adapters import Worker
    for role in ("parse", "preview", "build", "verify"):
        for frame in [b"\x00", struct.pack("<I", 7<<20), struct.pack("<I", 5)+b"{}",
                      struct.pack("<I", 2)+b"{}", struct.pack("<I", 1)+b"!"]:
            stub = SimpleNamespace(role=role, proc=SimpleNamespace(stdin=BytesIO(),stdout=BytesIO(frame)))
            try:
                controller.Child.exchange(stub, b"generated")
            except (ValueError, Residual, controller.Budget, struct.error, RuntimeError):
                continue
            raise AssertionError("invalid response accepted")
    for frame in (b'{"ID":0,"ID":1}\n', b"!\n", b"{}", b"x"*131072+b"\n"):
        stub = SimpleNamespace(child=SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(frame)))
        try:
            Worker.exchange(stub, None, 1)
        except ValueError:
            continue
        raise AssertionError("invalid detector frame accepted")
    print("PASS four file role decoders and common detector transport reject invalid frames")
    cancel = threading.Event()
    with closing(controller.Child("parse")) as child:
        try:
            child.run(b"txt\nGenerated", cancel, time.perf_counter()-1)
        except controller.Budget:
            pass
        else:
            raise AssertionError("deadline")
    start = time.perf_counter()
    with closing(controller.Child("parse")) as child:
        check(child.run(b"txt\nGenerated", cancel, start+10)["status"] == "complete")
    print("PASS malformed, oversized, deadline, termination and recovery ms", round(1000*(time.perf_counter()-start),2))


def memory_control() -> None:
    # Charge private commit without touching data pages. Mapped sections can
    # exceed a private memory limit, so test these two allocations separately.
    snippet = """
import ctypes as c
import mmap
k = c.WinDLL("kernel32", use_last_error=True)
k.VirtualAlloc.restype = c.c_void_p
def charge(size):
    p = k.VirtualAlloc(None, c.c_size_t(size), 0x3000, 4)
    if not p:
        return c.get_last_error()
    assert k.VirtualFree(c.c_void_p(p), 0, 0x8000)
    return 0
assert charge(65536) == 0
print(charge(1537 << 20))
try:
    with mmap.mmap(-1, 1537 << 20):
        print("mapped")
except OSError:
    print("refused")
"""
    args = ["-I", "-B", "-S", "-c", snippet]
    assert int(subprocess.check_output([sys.executable, *args], timeout=12).split()[0]) == 0
    print("PASS unrestricted small and over-budget private commit")
    for role in ("parse", "preview", "build", "verify", "presidio"):
        folder = installation("nlp" if role == "presidio" else "parsers")
        command = [str(folder/"python.exe"), *args]
        with ExitStack() as stack:
            if role == "presidio":
                proc = stack.enter_context(closing(Process(folder, command)))
            else:
                def launch(root, args, *, job, role):
                    return Process(root, command, job=job, role=role)
                with patch.object(controller, "Process", launch):
                    child = stack.enter_context(closing(controller.Child(role)))
                proc = child.proc
            proc.wait(12)
            # ERROR_NOT_ENOUGH_MEMORY, ERROR_OUTOFMEMORY or ERROR_COMMITMENT_LIMIT
            reply, mapped = proc.stdout.read(64).split()
            code = int(reply)
            assert proc.poll() == 0 and code in (8, 14, 1455), code
            print("PASS private commit refused above budget", role, code, "shared section", mapped.decode())


def main() -> None:
    args = sys.argv[1:]
    access_only = "--access-only" in args
    addresses = [arg for arg in args if arg != "--access-only"]
    if len(addresses) > 1:
        raise ValueError("expected one controlled interface address")
    if not access_only:
        import win32api
        if win32api.GlobalMemoryStatusEx()["AvailPageFile"] < (4 << 30):
            raise RuntimeError("insufficient spare commit for the memory control")
        memory_control()
    protocol()
    failed = []
    with ExitStack() as stack:
        base = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        folder = base/"generated"
        folder.mkdir()
        (folder/"unrelated").mkdir()
        binary = base/"probe.exe"
        subprocess.run([str(ROOT/"go/bin/go.exe"), "build", "-trimpath", "-o", str(binary),
                        str(HERE/"probe_windows.go")], check=True)
        local = endpoint(stack, "127.0.0.1")
        interface = ""
        if addresses:
            addr = ipaddress.IPv4Address(addresses[0])
            assert not addr.is_loopback and addr.is_private and not addr.is_unspecified
            # bind must succeed on this same computer. No remote listener or data.
            interface = endpoint(stack, str(addr))
        resources = {"bridge":"bridge.exe", "nlp":"pii.py", "parsers":"eng.traineddata", "cli":"gitleaks-cli.exe"}
        for kind in resources:
            for suffix in (("-parse","-preview","-build","-verify") if kind=="parsers" else ("",)):
                grant(binary, installation(kind).name + suffix)
        for role in ("parse","preview","build","verify","gitleaks","presidio","cli"):
            kind = {"gitleaks":"bridge","presidio":"nlp","cli":"cli"}.get(role,"parsers")
            image = installation(kind)
            data = json.dumps(dict(Dir=str(folder), Resource=str(image/resources[kind]),
                                   Local=local, Interface=interface)).encode()
            original = folder/"fixture"
            original.write_bytes(b"generated")
            control = json.loads(subprocess.check_output([str(binary)], input=data, timeout=12))
            print(role,"unrestricted control",json.dumps(control,sort_keys=True))
            assert all(control.values()) and original.read_bytes() == b"changed"
            (folder/"new").unlink()
            original.write_bytes(b"generated")
            checks = probe(binary, image, data, role)
            if (checks != {k:k=="dependency" for k in control} or original.read_bytes()!=b"generated"
                    or (folder/"new").exists() or not interface):
                failed.append(role)
    if failed:
        raise AssertionError(f"unverified or permitted access: {failed}")


if __name__ == "__main__":
    main()
