"""Atomic Windows publication on a fixed local volume with no replace flag."""
from contextlib import ExitStack, contextmanager
import ctypes
import os
from pathlib import Path
import re
import stat
import uuid
import win32file
import win32security
import pywintypes
from clean_types import need,check,MAX


@contextmanager
def locked(path: Path, source=False):
    need(path.is_absolute() and not path.drive.startswith("\\") and win32file.GetDriveType(path.anchor)==3
         and ":" not in str(path)[2:] and ".." not in path.parts, "unsafe_path")
    with ExitStack() as stack:
        for folder in reversed(path.parents):
            need(not folder.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,"reparse_point")
            h=win32file.CreateFile(str(folder),0,3,None,3,0x02200000,None)
            stack.callback(h.Close)
            need(not win32file.GetFileInformationByHandle(h)[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT,"reparse_point")
        handle = None
        if source:
            h=win32file.CreateFile(str(path),0x80000000,1,None,3,0x00200000,None)
            stack.callback(h.Close)
            info = win32file.GetFileInformationByHandle(h)
            need(not info[0] & (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_DIRECTORY), "unsafe_path")
            need(info[7] == 1, "multiple_links")
            handle = h
        yield handle


def set_info(handle,kind:int,data) -> None:
    api=ctypes.WinDLL("kernel32",use_last_error=True).SetFileInformationByHandle
    api.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_uint]
    if not api(int(handle),kind,ctypes.byref(data),ctypes.sizeof(data)):
        raise ctypes.WinError(ctypes.get_last_error())


def publish(path: Path, blob: bytes, ext: str, inspect) -> None:
    need(path.suffix.casefold()=="."+ext and 0<len(blob)<=MAX and not re.match(
        r"(?i)^(?:nul|aux|con|prn|lpt\d|com\d)(?:\.|$)",path.name),"wrong_output_type")
    with locked(path):
        need(not os.path.lexists(path),"existing_output")
        temp=path.with_name(".airlock-"+uuid.uuid4().hex+".tmp")
        sa=pywintypes.SECURITY_ATTRIBUTES()
        sa.SECURITY_DESCRIPTOR=win32security.ConvertStringSecurityDescriptorToSecurityDescriptor(
            "D:P(A;;FA;;;OW)(A;;FA;;;SY)(A;;FA;;;BA)",1)
        # Read, write and DELETE. CREATE_NEW, allow a read-only reopen for verification.
        h=win32file.CreateFile(str(temp),0xc0010000,1,sa,1,0x80,None)
        committed=False
        try:
            check(win32file.GetFileInformationByHandle(h)[7]==1)
            set_info(h,4,ctypes.c_ubyte(1))
            check(win32file.WriteFile(h,blob)[1]==len(blob))
            win32file.FlushFileBuffers(h)
            win32file.SetFilePointer(h,0,0)
            actual=win32file.ReadFile(h,len(blob)+1)[1]
            check(actual==blob)
            name=str(path).encode("utf-16-le")
            # Windows x64 FILE_RENAME_INFO. RootDirectory NULL, ReplaceIfExists FALSE.
            check(ctypes.sizeof(ctypes.c_void_p)==8)
            info=ctypes.create_string_buffer(16*bytes(1)+len(name).to_bytes(4,"little")+name+bytes(4))
            set_info(h,4,ctypes.c_ubyte(0))
            check(win32file.GetFileInformationByHandle(h)[7]==1)
            reader=win32file.CreateFile(str(temp),0x80000000,7,None,3,0x00200000,None)
            try:
                check(win32file.GetFileInformationByHandle(reader)[4:]==win32file.GetFileInformationByHandle(h)[4:])
                set_info(h,4,ctypes.c_ubyte(1))
                reopened=win32file.ReadFile(reader,len(blob)+1)[1]
                check(reopened==blob)
                inspect(reopened)
            finally:
                reader.Close()
            set_info(h,4,ctypes.c_ubyte(0))
            check(win32file.GetFileInformationByHandle(h)[7]==1)
            set_info(h,3,info)
            committed=True
        finally:
            try:
                if not committed:
                    set_info(h,4,ctypes.c_ubyte(1))
            finally:
                h.Close()
