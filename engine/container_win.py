"""Windows x64 only. No execution path without the checked lowbox token and job."""
import contextlib
import ctypes as c
from ctypes import wintypes as w
from functools import lru_cache
import msvcrt
import os
from pathlib import Path
import subprocess
import threading
from runtime_images import active_generation, digest, generation, plain, verify_image

K = c.WinDLL("kernel32", use_last_error=True)
A = c.WinDLL("advapi32", use_last_error=True)
U = c.WinDLL("userenv", use_last_error=True)
P, D, Z = c.c_void_p, w.DWORD, c.c_size_t
K.CreateJobObjectW.restype = P
K.CreateFileW.argtypes = [w.LPCWSTR, D, D, P, D, D, P]
K.CreateFileW.restype = P
K.GetFileInformationByHandleEx.argtypes = [P, c.c_int, P, D]
K.GetFileInformationByHandleEx.restype = w.BOOL
INVALID_HANDLE = P(-1).value
ROOT = Path(os.environ["LOCALAPPDATA"]) / "AIRLOCK-Tools-v1"
LOCK = threading.Lock()
IMAGE_LOCK = threading.Lock()
ADMISSION = {"bridge": 6, "cli": 2, "nlp": 4, "parsers": 4}
FILE_MODULES = ("worker.py", "extract.py", "office.py", "media.py", "clean_worker.py",
                "clean_visual.py", "clean_text.py", "clean_package.py", "clean_types.py", "verify_visual.py")


class Startup(c.Structure):
    _fields_ = [("size", D), ("reserved", P), ("desktop", P), ("title", P),
                ("geometry", D * 7), ("flags", D), ("show", w.WORD), ("n", w.WORD),
                ("extra", P), ("stdin", P), ("stdout", P), ("stderr", P), ("attrs", P)]


class Info(c.Structure):
    _fields_ = [("process", P), ("thread", P), ("pid", D), ("tid", D)]


class Capabilities(c.Structure):
    _fields_ = [("sid", P), ("entries", P), ("count", D), ("reserved", D)]


class Limits(c.Structure):
    _fields_ = [("cpu", c.c_int64), ("job_cpu", c.c_int64), ("flags", D),
                ("minimum", Z), ("maximum", Z), ("active", D), ("affinity", Z),
                ("priority", D), ("scheduling", D), ("io", c.c_uint64 * 6),
                ("process_memory", Z), ("memory", Z), ("peak", Z), ("total_peak", Z)]


def require(ok: object) -> None:
    if not ok:
        raise c.WinError(c.get_last_error())


@contextlib.contextmanager
def identity(name: str):
    sid = P()
    if U.DeriveAppContainerSidFromAppContainerName(name, c.byref(sid)) != 0:
        raise OSError("cannot derive package identity")
    try:
        yield sid
    finally:
        A.FreeSid(sid)


def check_token(process: P, sid: P) -> None:
    token = P()
    require(A.OpenProcessToken(process, 8, c.byref(token)))
    try:
        def query(kind: int) -> c.Array:
            buf, used = c.create_string_buffer(4096), D()
            require(A.GetTokenInformation(token, kind, buf, len(buf), c.byref(used)))
            return buf
        package = query(31)  # TokenAppContainerSid
        if (D.from_buffer(query(29)).value != 1 or D.from_buffer(query(30)).value != 0
                or not A.EqualSid(P.from_buffer(package), sid)):
            raise PermissionError("unexpected container token")
    finally:
        K.CloseHandle(token)


def create_job() -> P:
    job = P(K.CreateJobObjectW(None, None))
    require(job.value)
    try:
        limits = Limits()
        limits.active = 1
        limits.memory = 1536 << 20
        limits.flags = 0x2000 | 0x400 | 0x200 | 8  # kill on close, no dialog, memory, one process
        ui = D(7)
        for kind, value in ((9, limits), (4, ui)):
            require(K.SetInformationJobObject(job, kind, c.byref(value), c.sizeof(value)))
        return job
    except BaseException:
        K.CloseHandle(job)
        raise


@lru_cache(maxsize=1)
def current_images() -> dict[str, Path]:
    token = active_generation(ROOT)
    if token is None:
        raise OSError("runtime_generation_missing")
    return generation(ROOT, token)


@lru_cache(maxsize=8)
def check_inventory(folder: Path) -> None:
    verify_image(ROOT, folder)


def installation(kind: str) -> Path:
    with IMAGE_LOCK:
        selected = current_images()
    folder = selected[kind]
    check_inventory(folder)
    return folder


def check_python(folder: Path) -> None:
    for binary in ("python.exe", "python312.dll"):
        marker = folder.parent / (folder.name+"."+binary+".sha256")
        plain(marker, single=True)
        with marker.open("r", encoding="ascii") as stream:
            expected = stream.read(65)
        if digest(folder / binary) != expected:
            raise ValueError("runtime integrity")


def checked(kind: str, source: Path, modules: tuple[str, ...]) -> Path:
    folder = installation(kind)
    if kind == "parsers" and digest(folder / "eng.traineddata") != (
            "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"):
        raise ValueError("OCR model integrity")
    check_python(folder)
    for module in modules:
        if digest(source / module) != digest(folder / module):
            raise ValueError("rerun setup after changing worker code")
    return folder


def reserve_worker(kind: str) -> P:
    plain(ROOT, directory=True)
    folder = ROOT / "worker-admission"
    folder.mkdir(exist_ok=True)
    plain(folder, directory=True)
    for index in range(ADMISSION[kind]):
        target = folder / f"{kind}-{index}.slot"
        handle = P(K.CreateFileW(str(target), 0x80000000, 0, None, 4, 0x00200000, None))
        if handle.value == INVALID_HANDLE:
            if c.get_last_error() == 32:  # ERROR_SHARING_VIOLATION
                continue
            raise c.WinError(c.get_last_error())
        attributes = (D * 2)()
        if (K.GetFileInformationByHandleEx(handle, 9, c.byref(attributes), c.sizeof(attributes))
                and not attributes[0] & (0x10 | 0x400)):
            return handle
        K.CloseHandle(handle)
        raise OSError("unsafe_worker_slot")
    raise BlockingIOError("worker_admission_limit")


class Process:
    """Create suspended with an explicit three-handle list. Never inherit a controller job handle."""
    def __init__(self, folder: Path, args: list[str], *, job: int = 0, role: str = ""):
        if c.sizeof(P) != 8 or role not in ("", "parse", "preview", "build", "verify"):
            raise ValueError("unsupported worker")
        profile = folder.name + ("-" + role if role else "")
        self.handle = P()
        self.owned = self.slot = None
        try:
            self.slot = reserve_worker(folder.name.split("-", 1)[0])
            self.owned = None if job else create_job()
            with LOCK, contextlib.ExitStack() as stack, identity(profile) as sid:
                incoming, write = os.pipe()
                stack.callback(os.close, incoming)
                self.stdin = os.fdopen(write, "wb")
                read, outgoing = os.pipe()
                stack.callback(os.close, outgoing)
                self.stdout = os.fdopen(read, "rb")
                null = stack.enter_context(open(os.devnull, "wb"))
                handles = (P * 3)(*(msvcrt.get_osfhandle(fd) for fd in (incoming, outgoing, null.fileno())))
                for h in handles:
                    os.set_handle_inheritable(h, True)
                caps = Capabilities(sid, None, 0, 0)
                size = Z()
                K.InitializeProcThreadAttributeList(None, 2, 0, c.byref(size))
                attrs = c.create_string_buffer(size.value)
                require(K.InitializeProcThreadAttributeList(attrs, 2, 0, c.byref(size)))
                stack.callback(K.DeleteProcThreadAttributeList, attrs)
                for key, val in ((0x20002, handles), (0x20009, caps)):
                    require(K.UpdateProcThreadAttribute(attrs, 0, key, c.byref(val), c.sizeof(val), None, None))
                start = Startup(size=c.sizeof(Startup), flags=0x100, stdin=handles[0], stdout=handles[1],
                                stderr=handles[2], attrs=c.addressof(attrs))
                info = Info()
                env = {"LOCALAPPDATA": str(folder), "SYSTEMROOT": os.environ["SYSTEMROOT"],
                       "WINDIR": os.environ["SYSTEMROOT"], "OMP_NUM_THREADS": "1",
                       "GOMAXPROCS": "2", "OPENBLAS_NUM_THREADS": "1"}
                block = c.create_unicode_buffer("".join(f"{k}={v}\0" for k,v in sorted(env.items())) + "\0")
                command = c.create_unicode_buffer(subprocess.list2cmdline(args))
                flags = 0x08000000 | 0x80000 | 0x400 | 4  # no console, extended, Unicode, suspended
                require(K.CreateProcessW(args[0], command, None, None, True, flags, block, str(folder),
                                         c.byref(start), c.byref(info)))
                stack.callback(K.CloseHandle, P(info.thread))
                self.pid, self.handle = info.pid, P(info.process)
                require(K.AssignProcessToJobObject(self.owned or P(job), self.handle))
                check_token(self.handle, sid)
                if K.ResumeThread(P(info.thread)) != 1:
                    raise OSError("unexpected thread state")
        except BaseException:
            self.close()
            raise

    def poll(self) -> int | None:
        code = D()
        require(K.GetExitCodeProcess(self.handle, c.byref(code)))
        return None if code.value == 259 else code.value

    def kill(self) -> None:
        K.TerminateProcess(self.handle, 1)

    def wait(self, timeout: float) -> None:
        if K.WaitForSingleObject(self.handle, int(timeout * 1000)) != 0:
            raise TimeoutError("worker exit")

    def close(self) -> None:
        if self.handle:
            self.kill()
            K.WaitForSingleObject(self.handle, 1000)
            K.CloseHandle(self.handle)
            self.handle = P()
        if self.owned:
            K.CloseHandle(self.owned)
            self.owned = None
        if self.slot:
            K.CloseHandle(self.slot)
            self.slot = None
        for stream in (getattr(self, "stdin", None), getattr(self, "stdout", None)):
            if stream:
                with contextlib.suppress(OSError):
                    stream.close()
