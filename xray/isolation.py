"""Drop the current disposable worker to Windows Low integrity before reading a frame."""
import ctypes
from ctypes import wintypes as w


def lower_integrity() -> None:
    kernel = ctypes.WinDLL("kernel32",use_last_error=True)
    adv = ctypes.WinDLL("advapi32",use_last_error=True)
    token, sid = w.HANDLE(), ctypes.c_void_p()

    class Label(ctypes.Structure):
        _fields_=[("sid",ctypes.c_void_p),("attributes",w.DWORD)]

    def require(ok):
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())

    require(adv.OpenProcessToken(w.HANDLE(-1),0x0080|0x0008|0x0020,ctypes.byref(token)))
    try:
        require(adv.AdjustTokenPrivileges(token,True,None,0,None,None))
        require(adv.ConvertStringSidToSidW("S-1-16-4096",ctypes.byref(sid)))
        item=Label(sid,0x20)
        require(adv.SetTokenInformation(token,25,ctypes.byref(item),ctypes.sizeof(item)+adv.GetLengthSid(sid)))
        buffer=ctypes.create_string_buffer(128)
        used=w.DWORD()
        require(adv.GetTokenInformation(token,25,buffer,len(buffer),ctypes.byref(used)))
        current=Label.from_buffer(buffer)
        require(adv.EqualSid(sid,ctypes.c_void_p(current.sid)))
    finally:
        if sid.value:
            kernel.LocalFree(sid)
        kernel.CloseHandle(token)
