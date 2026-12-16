"""Volatile, same-session observation of a verified clipboard native port."""
import ctypes
from ctypes import wintypes as w
import hashlib
import os
from pathlib import Path
import time
import uuid

BROWSERS = ("Chrome", "Edge", "Chromium")
OBSERVATION_SECONDS = 60


def object_name(root: Path, version: str, browser: str) -> str:
    installation = os.path.normcase(os.path.abspath(root))
    scope = hashlib.sha256(installation.encode("utf-8")).hexdigest()
    return f"Local\\AIRLOCK.Clipboard.{scope}.{version}.{browser}"


def kernel():
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CreateEventW.argtypes = [ctypes.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR]
    api.CreateEventW.restype = w.HANDLE
    api.OpenEventW.argtypes = [w.DWORD, w.BOOL, w.LPCWSTR]
    api.OpenEventW.restype = w.HANDLE
    api.CloseHandle.argtypes = [w.HANDLE]
    api.CloseHandle.restype = w.BOOL
    return api


def active(root: Path, version: str, browser: str) -> bool:
    api = kernel()
    handle = api.OpenEventW(0x00100000, False, object_name(root, version, browser))
    if not handle:
        return False
    api.CloseHandle(handle)
    return True


class PortProof:
    def __init__(self, root: Path, version: str) -> None:
        self.root = root
        self.version = version
        self.offer: tuple[str, str, float] | None = None
        self.handle: int | None = None

    def close(self) -> None:
        if self.handle:
            kernel().CloseHandle(self.handle)
            self.handle = None
        self.offer = None

    def handle_request(self, request: dict) -> dict:
        op, browser = request["op"], request.get("browser")
        now = time.monotonic()
        if self.handle or type(browser) is not str or browser not in BROWSERS:
            return {"status": "error"}
        fields = {"op", "id", "origin", "browser"}
        proof = {"id": request["id"], "version": self.version}
        if op == "link_probe" and set(request) == fields:
            challenge = uuid.uuid4().hex
            self.offer = (browser, challenge, now + 5)
            return proof | {"status": "link_challenge", "challenge": challenge}
        offer, self.offer = self.offer, None
        if (op != "link_confirm" or set(request) != fields | {"challenge"} or not offer
                or (browser, request["challenge"]) != offer[:2] or now >= offer[2]):
            return {"status": "error"}
        self.handle = kernel().CreateEventW(None, True, False, object_name(self.root, self.version, browser))
        return proof | {"status": "link_verified"} if self.handle else {"status": "error"}
