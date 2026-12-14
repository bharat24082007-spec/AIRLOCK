"""Smoke test of the real UI and detector pipeline, using generated data in a private folder."""
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"xray"))
from app import Viewer, TkinterDnD
from controller import history

with tempfile.TemporaryDirectory() as td:
    folder=Path(td)
    example=folder/"Demo notes.txt"
    example.write_text("Test draft\nmy password is Offline_Test43!",encoding="utf8")
    invalid=folder/"Broken sample.pdf"
    invalid.write_bytes(b"%PDF-broken")
    db=folder/"events.sqlite"
    root=TkinterDnD.Tk()
    app=Viewer(root,db)
    root.update()
    assert not app.reports and not db.exists()
    print("PASS empty view, no synthetic historical rows")
    app.start([str(example),str(invalid)])
    deadline=time.monotonic()+40
    while app.active and time.monotonic()<deadline:
        root.update()
        time.sleep(.02)
    assert not app.active and len(app.reports)==2
    app.list.selection_set("0")
    root.update()
    text=app.panes["Findings"].get("1.0","end")
    assert "Password" in text and "line 2" in text and "direct-disclosure" in text
    assert "Offline_Test" not in text and b"Offline_Test" not in db.read_bytes()
    assert app.reports["1"]["status"]=="corrupt"
    assert history(db,"history")["total"]==2
    print("PASS real multiple file results, masked category, rule, source line and corrupt status")
    if len(sys.argv)>1:
        # PrintWindow targets this test HWND only. Never capture the desktop.
        import win32gui,win32ui,ctypes
        from PIL import Image
        hwnd=win32gui.GetParent(root.winfo_id())
        left,top,right,bottom=win32gui.GetWindowRect(hwnd)
        w,h=right-left,bottom-top
        src=win32gui.GetWindowDC(hwnd)
        dc=win32ui.CreateDCFromHandle(src)
        dst=dc.CreateCompatibleDC()
        bitmap=win32ui.CreateBitmap()
        bitmap.CreateCompatibleBitmap(dc,w,h)
        dst.SelectObject(bitmap)
        assert ctypes.windll.user32.PrintWindow(hwnd,dst.GetSafeHdc(),2)
        Image.frombuffer("RGB",(w,h),bitmap.GetBitmapBits(True),"raw","BGRX",0,1).save(sys.argv[1])
        win32gui.DeleteObject(bitmap.GetHandle())
        dst.DeleteDC()
        dc.DeleteDC()
        win32gui.ReleaseDC(hwnd,src)
    app.reset()
    assert not app.reports
    app.close()
    print("PASS clear view and shutdown")
