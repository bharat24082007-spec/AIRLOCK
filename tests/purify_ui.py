"""Drive the actual Tk widgets over a generated image. Substitute only human dialog choices."""
from pathlib import Path
import tempfile
import time
import sys
from unittest.mock import patch
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"xray"))
from app import Viewer,TkinterDnD
from purify_ui import Workspace
from purify import VERIFIED


def wait_for(test):
    deadline=time.monotonic()+90
    while not test() and time.monotonic()<deadline:
        root.update()
        time.sleep(.02)
    root.update()
    assert test()


with tempfile.TemporaryDirectory() as td:
    folder=Path(td)
    sample=folder/"Generated.png"
    pic=Image.new("RGB",(840,640),"#f6faf9")
    draw=ImageDraw.Draw(pic)
    def label(x,y,text,size,color):
        draw.text((x,y),text,font=ImageFont.truetype("arial.ttf",size),fill=color)
    draw.rectangle((0,0,840,126),fill="#164541")
    label(39,35,"LAB   /   Synthetic record",46,"white")
    label(40,183,"Reference for removal",31,"#145d51")
    label(40,257,"PrivateDemo84",56,"#703219")
    draw.line((40,385,780,385),fill="#82b6b2",width=3)
    label(40,440,"Retain this visible line",42,"#184047")
    label(40,530,"Local review only",32,"#145d51")
    pic.save(sample)
    root=TkinterDnD.Tk()
    viewer=Viewer(root,folder/"events.sqlite")
    viewer.start([str(sample)])
    wait_for(lambda:not viewer.active)
    viewer.purify.invoke()
    box=viewer.workspace
    assert isinstance(box,Workspace)
    wait_for(lambda:bool(box.views))
    assert box.views[0]["boxes"]
    box.coords.insert(0,"20,240,590,350")
    box.adjust()
    box.undo()
    assert not box.p["boxes"]
    box.adjust()
    box.resize(1.1)
    box.resize(1/1.1)
    box.target.insert(0,"PrivateDemo84")
    with patch("purify_ui.messagebox.askyesno",return_value=True):
        box.approve()
    wait_for(lambda:not box.busy)
    assert box.op.state==VERIFIED, (box.op.state,box.op.reason)
    assert len(box.views)==2 and box.views[0]["rgb"]!=box.views[1]["rgb"]
    print("PASS real source and candidate, zoom, edit, undo, OCR boxes, two renders and successful verification")
    if len(sys.argv)>1:
        import win32gui,win32ui,ctypes
        hwnd=win32gui.GetParent(box.win.winfo_id())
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
    output=folder/"export.png"
    with patch("purify_ui.messagebox.askyesno",return_value=True),patch(
            "purify_ui.filedialog.asksaveasfilename",return_value=str(output)):
        box.save()
    wait_for(lambda:not box.busy)
    assert box.op.receipt["exported"] and output.is_file()
    for ext in ("json","txt"):
        receipt=folder/("proof."+ext)
        with patch("purify_ui.filedialog.asksaveasfilename",return_value=str(receipt)):
            box.save_receipt()
        wait_for(lambda:not box.busy)
        assert receipt.exists() and "PrivateDemo" not in receipt.read_text()
    print("PASS explicit test approvals, reopened output and privacy-safe JSON and TXT receipts")
    box.close()
    viewer.close()
