"""Explicit local review and approval. No document preview is saved."""
import copy
from pathlib import Path
from queue import Queue, Empty
import threading
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from PIL import Image,ImageTk
from clean_types import WARN, VERIFIED, Refuse
from purify import Operation, choices, output_ext


def summary(report):
    labels=[n["category"].replace("_"," ") for n in report["metadata"]]
    hits=[f["category"] for f in report["findings"]]
    tree=[f"{i['member']}  {i['format']}  {i['size']} B" for i in report["items"] if i["member"]]
    return (f"{report['status']}   •   {len(hits)} detector hits   •   {len(labels)} structural findings\n"
            +", ".join(dict.fromkeys(hits+labels))+"\n"+"\n".join(tree))


class Workspace:
    def __init__(self,parent,inspector,path,report,*,operation_factory=None,sharing=False,design=None,initial_page=1,
                 stage_callback=None):
        self.q=Queue()
        self.sharing=sharing
        self.design=design
        self.stage=stage_callback or (lambda _label:None)
        progress=lambda s:self.q.put(("progress",s))
        self.op=(operation_factory(report,sharing,progress) if operation_factory else
                 Operation(inspector,path,report,progress))
        self.p=copy.deepcopy(self.op.plan)
        self.kind=self.p["kind"]
        self.visual=self.kind in ("image","pdf")
        self.busy=False
        self.page=initial_page
        self.pages=1
        self.zoom=1
        self.views=[]
        self.photos=[]
        self.stack=[]
        self.options=[]
        self.drag=None
        self.win=w=tk.Toplevel(parent)
        self.win.bind("<Control-Return>",lambda e:self.approve())
        w.title("AIRLOCK   /   GATEKEEPER" if sharing else "AIRLOCK   /   PURIFY")
        w.geometry(f"{min(1170,parent.winfo_screenwidth()-35)}x{min(760,parent.winfo_screenheight()-100)}")
        w.minsize(900,560)
        w.transient(parent)
        w.grab_set()
        w.protocol("WM_DELETE_WINDOW",self.close)
        w.bind("<Escape>",lambda e:self.close())
        header=ttk.Frame(w,padding=(16,8),style="Card.TFrame" if design else "TFrame")
        header.pack(fill="x")
        title="GATEKEEPER  /  Manual copy" if sharing else "PURIFY  /  Comparison studio"
        ttk.Label(header,text=title,style="CardAccent.TLabel" if design else "TLabel").pack(side="left")
        ttk.Label(header,text=f"{report['format'].upper()} → {output_ext(self.p).upper()}   ·   "
                 f"{report['size']:,} bytes   ·   Original {report['integrity']}",
                 style="Card.TLabel" if design else "TLabel").pack(side="right")
        self.status=tk.StringVar(value="Choose only the removals you want. Review the whole output before export.")
        body=ttk.Frame(w,padding=12)
        body.pack(fill="both",expand=True)
        ttk.Label(body,text=WARN[self.kind],wraplength=850,
                  style="Warn.TLabel" if design else "TLabel").pack(anchor="w")
        bar=ttk.Frame(body)
        bar.pack(fill="x",pady=7)
        def button(frame,text,command):
            btn=ttk.Button(frame,text=text,command=command)
            btn.pack(side="left",padx=2)
            return btn
        if self.visual:
            button(bar,"‹",lambda:self.move(-1))
            self.counter=ttk.Label(bar,text="Page 1")
            self.counter.pack(side="left")
            button(bar,"›",lambda:self.move(1))
            button(bar,"Zoom +",lambda:self.resize(1.3))
            button(bar,"Zoom −",lambda:self.resize(1/1.3))
            button(bar,"Fit",self.fit)
            button(bar,"OCR suggestions",self.suggest)
            button(bar,"Undo",self.undo)
            w.bind("<Control-z>",lambda e:self.undo())
        else:
            button(bar,"Reveal local excerpts",self.load)
            ttk.Label(bar,text="Private preview may show original values. First 12,000 extracted characters only.").pack(side="left",padx=6)
        bottom=ttk.Frame(body)
        bottom.pack(side="bottom",fill="x",pady=6)
        ttk.Label(bottom,textvariable=self.status,wraplength=900,font=("Segoe UI Semibold",10)).pack(anchor="w",pady=5)
        actions=ttk.Frame(bottom)
        actions.pack(fill="x")
        self.generate=button(actions,"Review plan & verify",self.approve)
        self.generate.configure(style="Start.TButton")
        self.export=button(actions,"Export verified copy…",self.save)
        self.receipt=button(actions,"Save receipt…",self.save_receipt)
        button(actions,"Cancel / close",self.close)
        self.export.configure(state="disabled")
        self.receipt.configure(state="disabled")
        grid=ttk.Frame(body)
        grid.pack(fill="both",expand=True)
        grid.rowconfigure(0,weight=1)
        grid.columnconfigure((1,2),weight=1,uniform="view")
        left=ttk.Frame(grid,width=255)
        left.grid(row=0,column=0,sticky="nsw",padx=(0,9))
        left.grid_propagate(False)
        ttk.Label(left,text="Selected removals",font=("Segoe UI Semibold",11)).pack(anchor="w")
        groups=", ".join(self.p["groups"])
        if groups:
            ttk.Label(left,text="Plan includes "+groups,wraplength=235).pack(anchor="w",pady=(2,0))
        ttk.Label(left,text="Drag over the original or enter pixel bounds. OCR lists words for review." if self.visual else
                  "Select rows individually. Member numbers follow source order.",wraplength=242).pack(anchor="w",pady=4)
        self.select=tk.Listbox(left,selectmode="extended" if self.visual else "multiple",exportselection=False,height=5,
                               activestyle="dotbox",selectbackground="#08675e",font=("Segoe UI",10))
        self.select.pack(fill="both",expand=True)
        scrollbar=ttk.Scrollbar(left,orient="horizontal",command=self.select.xview)
        scrollbar.pack(fill="x")
        self.select.configure(xscrollcommand=scrollbar.set)
        if self.visual:
            self.select.bind("<<ListboxSelect>>",self.populate)
            ttk.Label(left,text="Left, top, right, bottom").pack(anchor="w")
            self.coords=ttk.Entry(left)
            self.coords.pack(fill="x")
            self.coords.bind("<Return>",lambda e:self.adjust())
            buttonrow=ttk.Frame(left)
            buttonrow.pack(fill="x",pady=4)
            for text,fn in (("Set box",self.adjust),("Remove",self.remove)):
                b=button(buttonrow,text,fn)
                b.configure(width=9)
        else:
            def option(key,value,title):
                self.options.append((key,value))
                self.select.insert("end",title)
            if self.kind in ("text","zip"):
                for edit,title in choices(report):
                    if (self.kind=="zip")==bool(edit[0]):
                        option("edits",edit,"Replace  "+title)
            if self.kind=="zip":
                numbers={int(i["member"]) for i in report["items"] if i["member"].isdecimal()}
                numbers.update(int(i["location"]["member"]) for i in report["metadata"]
                    if i["category"]=="encrypted_member" and i["location"]["member"].isdecimal())
                for n in sorted(numbers):
                    option("omit",n,f"Exclude member {n}")
            if report["format"]=="docx" and any(i["category"]=="comments" for i in report["metadata"]):
                option("groups","comments","Remove Word comments")
            if not self.options:
                self.select.insert("end","Property cleanup only" if self.kind=="office" else "No supported selections")
        ttk.Label(left,text="Optional target to check locally").pack(anchor="w",pady=(10,2))
        self.target=ttk.Entry(left,show="•")
        self.target.pack(fill="x")
        ttk.Label(left,text="Targeted checks only. OCR can miss words. Review all pages and any remaining findings.",
                  wraplength=240).pack(anchor="w",pady=7)
        self.widgets=[]
        self.notes=[]
        self.heading=[]
        for index,title in enumerate(("Original","Candidate")):
            frame=ttk.Frame(grid)
            frame.grid(row=0,column=index+1,sticky="nsew",padx=4)
            label=ttk.Label(frame,text=title,font=("Segoe UI Semibold",12))
            self.heading.append(label)
            label.pack(anchor="w")
            note=tk.Text(frame,height=4,width=18,wrap="word",font=("Segoe UI",10),relief="flat",padx=8,pady=6)
            note.pack(side="bottom",fill="x",pady=(8,0))
            self.notes.append(note)
            note.insert("end",summary(report) if not index else "No candidate generated.")
            note.configure(state="disabled")
            pane=ttk.Frame(frame)
            pane.pack(fill="both",expand=True)
            widget=tk.Canvas(pane,bg="#dcebe7",width=10,height=10,takefocus=True) if self.visual else tk.Text(
                pane,width=20,height=10,wrap="word",font=("Consolas",10),state="disabled")
            self.widgets.append(widget)
            sy=ttk.Scrollbar(pane,command=(lambda *args:self.pan("y",*args)) if self.visual else widget.yview)
            sy.pack(side="right",fill="y")
            widget.configure(yscrollcommand=sy.set)
            if self.visual:
                sx=ttk.Scrollbar(pane,orient="horizontal",command=lambda *args:self.pan("x",*args))
                sx.pack(side="bottom",fill="x")
                widget.configure(xscrollcommand=sx.set)
                widget.bind("<MouseWheel>",lambda event:self.pan("y","scroll", -1 if event.delta>0 else 1,"units"))
                widget.bind("<Shift-MouseWheel>",lambda event:self.pan("x","scroll", -1 if event.delta>0 else 1,"units"))
            widget.pack(fill="both",expand=True)
        w.after(60,self.poll)
        if self.visual:
            self.widgets[0].bind("<ButtonPress-1>",self.press)
            self.widgets[0].bind("<B1-Motion>",self.motion)
            self.widgets[0].bind("<ButtonRelease-1>",self.release)
            w.after(100,self.load)
        if self.design:
            self.design.recolor(w)

    def launch(self,fn,callback):
        if self.busy:
            return
        self.busy=True
        self.status.set("Processing locally…")
        def job():
            try:
                self.q.put(("done",(callback,fn())))
            except Exception as err:
                self.q.put(("error",str(err) if isinstance(err,Refuse) else "Operation unavailable. Reinspect the original."))
        threading.Thread(target=job,daemon=True).start()

    def poll(self):
        try:
            while True:
                tag,value=self.q.get_nowait()
                if tag=="progress":
                    self.status.set(value.replace("_"," "))
                    continue
                self.busy=False
                if tag=="error":
                    self.status.set(value.replace("_"," "))
                    self.stage("Review failed")
                else:
                    callback,result=value
                    callback(result)
        except Empty:
            pass
        if self.win.winfo_exists():
            self.win.after(60,self.poll)

    def close(self):
        if self.busy:
            self.op.cancel.set()
            self.status.set("Cancellation requested. Waiting for the current stage.")
            return
        if hasattr(self.op,"close"):
            self.op.close()
        elif self.op.state=="new":
            try:
                self.op.event("cancelled")
            except Exception:
                self.status.set("Activity unavailable")
        self.op.blob=b""
        if self.op.state=="new":
            self.stage("Review closed")
        self.win.destroy()

    def load(self):
        if self.busy:
            return
        self.launch(lambda:[self.op.preview(self.page,i==1) for i in range(2 if self.op.blob else 1)],self.loaded)

    def loaded(self,views):
        self.views=views
        if self.visual:
            self.pages=views[0]["pages"]
            self.counter.configure(text=f"{self.page} / {self.pages}")
            self.draw()
        else:
            for area,view in zip(self.widgets,views):
                area.configure(state="normal")
                area.delete("1.0","end")
                area.insert("end",view["excerpt"] or "No readable excerpt")
                area.configure(state="disabled")
        if len(views)==2 and not self.op.receipt.get("exported") and getattr(self.op,"eligible",True):
            self.export.configure(state="normal")
        self.status.set(self.op.state.replace("_"," ")+"   •   Review all selected changes." if self.op.blob else
                        "Preview ready. Check the source and select removals.")

    def move(self,n):
        if not self.busy and 1<=self.page+n<=self.pages:
            self.page+=n
            self.views=[]
            self.export.configure(state="disabled")
            for widget in self.widgets:
                widget.delete("all")
            self.load()

    def resize(self,factor):
        self.zoom=min(4,max(.5,self.zoom*factor))
        self.draw()

    def fit(self):
        self.zoom=1
        self.draw()
        self.pan("x","moveto",0)
        self.pan("y","moveto",0)

    def pan(self,axis,*args):
        for widget in self.widgets:
            (widget.xview if axis=="x" else widget.yview)(*args)
        return "break"

    def draw(self):
        if not self.views:
            return
        self.photos.clear()
        for i,(widget,view) in enumerate(zip(self.widgets,self.views)):
            widget.delete("all")
            im=Image.frombytes("RGB",tuple(view["preview"]),view["rgb"])
            width=min(widget.winfo_width() for widget in self.widgets)-5
            height=min(widget.winfo_height() for widget in self.widgets)-5
            scale=min(1.0,max(1,width)/im.width,max(1,height)/im.height)*self.zoom
            size=(max(1,int(scale*im.width)),max(1,int(scale*im.height)))
            photo=ImageTk.PhotoImage(im.resize(size))
            self.photos.append(photo)
            widget.create_image(0,0,anchor="nw",image=photo)
            widget.configure(scrollregion=(0,0,*size))
            if not i:
                self.sx,self.sy=size[0]/view["size"][0],size[1]/view["size"][1]
                for page,x,y,r,b in self.p["boxes"]:
                    if page==self.page:
                        widget.create_rectangle(x*self.sx,y*self.sy,r*self.sx,b*self.sy,outline="#c03317",width=2,stipple="gray25",fill="#182e32")
        self.select.delete(0,"end")
        for box in self.p["boxes"]:
            self.select.insert("end",f"Page {box[0]}    "+", ".join(map(str,box[1:])))

    def press(self,event):
        if self.views and not self.busy and self.op.state=="new":
            self.drag=(event.widget.canvasx(event.x),event.widget.canvasy(event.y))

    def motion(self,event):
        if self.drag:
            event.widget.delete("drag")
            event.widget.create_rectangle(*self.drag,event.widget.canvasx(event.x),event.widget.canvasy(event.y),
                                          outline="#bc422a",width=2,tags="drag")

    def release(self,event):
        if self.drag:
            x,y=self.drag
            self.drag=None
            a,b=sorted([round(x/self.sx),round(event.widget.canvasx(event.x)/self.sx)])
            c,d=sorted([round(y/self.sy),round(event.widget.canvasy(event.y)/self.sy)])
            self.select.selection_clear(0,"end")
            self.coords.delete(0,"end")
            self.coords.insert(0,f"{a},{c},{b},{d}")
            self.adjust()

    def populate(self,event):
        selected=self.select.curselection()
        if selected and self.visual:
            self.coords.delete(0,"end")
            self.coords.insert(0,",".join(map(str,self.p["boxes"][selected[0]][1:])))

    def change(self,boxes):
        if self.op.state=="new" and not self.busy and len(boxes)<=128:
            self.stack.append(self.p["boxes"])
            self.p["boxes"]=boxes
            self.draw()

    def adjust(self):
        if not self.views:
            return
        try:
            x,y,r,b=map(int,self.coords.get().split(","))
            w,h=self.views[0]["size"]
            if not (0<=x<r<=w and 0<=y<b<=h):
                raise ValueError
        except ValueError:
            self.status.set("Enter four comma-separated bounds within the original image.")
            return
        idx=self.select.curselection()
        boxes=self.p["boxes"].copy()
        boxes[idx[0] if idx else len(boxes):idx[0]+1 if idx else len(boxes)]=[[self.page,x,y,r,b]]
        self.change(boxes)

    def remove(self):
        self.change([b for i,b in enumerate(self.p["boxes"]) if i not in self.select.curselection()])

    def undo(self):
        if self.stack and self.op.state=="new" and not self.busy:
            self.p["boxes"]=self.stack.pop()
            self.draw()

    def suggest(self):
        if not self.views or self.busy or self.op.state!="new":
            return
        boxes=self.views[0]["boxes"]
        if not boxes:
            self.status.set("No OCR word boxes available. Draw a region manually.")
            return
        dialog=tk.Toplevel(self.win)
        dialog.title("Choose OCR word regions")
        dialog.transient(self.win)
        dialog.grab_set()
        ttk.Label(dialog,text="Select word numbers in reading order. Review their positions on the original.").pack(padx=10,pady=8)
        lb=tk.Listbox(dialog,selectmode="multiple",width=55)
        lb.pack(fill="both",expand=True)
        for i,row in enumerate(boxes,1):
            lb.insert("end",f"Word {i}   ·   {row[1:]}")
        def finish(apply):
            if apply:
                self.change(self.p["boxes"]+[boxes[n] for n in lb.curselection()])
            dialog.destroy()
            self.win.grab_set()
        dialog.protocol("WM_DELETE_WINDOW",lambda:finish(False))
        dialog.bind("<Escape>",lambda _:finish(False))
        ttk.Button(dialog,text="Add selected boxes",command=lambda:finish(True)).pack(pady=8)
        if self.design:
            self.design.recolor(dialog)
        lb.focus_set()

    def approve(self):
        if self.busy or self.op.state!="new":
            return
        plan=copy.deepcopy(self.p)
        if not self.visual:
            for i in self.select.curselection():
                if i<len(self.options):
                    key,value=self.options[i]
                    plan[key].append(value)
        if self.target.get():
            plan["targets"]=[self.target.get()]
        if not any(plan[k] for k in ("boxes","edits","omit","groups")):
            self.status.set("Select at least one supported removal.")
            return
        description=(WARN[self.kind]+f"\n\nSource size {self.op.report['size']:,} bytes. Output cap 4 MiB."
            +f"\nRegions {len(plan['boxes'])} on pages {sorted(set(b[0] for b in plan['boxes']))}"
            +f"\nText edits {len(plan['edits'])}   •   Excluded members {plan['omit']}"
            +"\nGroups "+", ".join(plan["groups"])
            +"\n\nChecks include an independent reopen, format checks, target checks and original integrity."
            +"\n\nCreate and verify this candidate? Continue only for files you own or have permission to transform.")
        if not messagebox.askyesno("Approve transformation",description,parent=self.win,default="no"):
            return
        self.generate.configure(state="disabled")
        self.select.configure(state="disabled")
        self.target.configure(state="disabled")
        self.stage("Verifying")
        self.launch(lambda:self.op.run(plan),self.finished)

    def finished(self,state):
        self.status.set(state.replace("_"," ")+"   "+self.op.reason.replace("_"," "))
        if self.op.output:
            note=self.notes[1]
            note.configure(state="normal")
            note.delete("1.0","end")
            note.insert("end",summary(self.op.output))
            note.configure(state="disabled")
            self.heading[1].configure(text=f"Candidate    {self.op.receipt.get('output_bytes',0):,} bytes")
        if state==VERIFIED:
            if not getattr(self.op,"eligible",True):
                self.stage("Policy refused")
                self.status.set("Selected removals verified. Sharing policy still refuses this copy.")
                return
            self.stage("Verified")
            if self.visual:
                self.load()
            else:
                self.status.set("Verified for selected removals. Choose Reveal local excerpts for private comparison before export.")
        else:
            self.stage("Verification failed")

    def save(self):
        if self.busy or self.op.state!=VERIFIED or len(self.views)!=2 or not getattr(self.op,"eligible",True):
            return
        ext=output_ext(self.op.plan)
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension="."+ext,initialfile="Purified."+ext)
        if not path:
            return
        description=("Have you reviewed the candidate, all pages and remaining findings? "
                     f"Only selected removals were checked.\n\nCreate a new local file here?\n{path}")
        if self.sharing:
            description+="\n\nManual sharing copy SHA-256\n"+self.op.receipt["output_sha256"]
        if not messagebox.askyesno("Approve export",description,parent=self.win,default="no"):
            return
        self.export.configure(state="disabled")
        self.stage("Publishing")
        self.launch(lambda:self.op.export(Path(path)),self.saved)

    def saved(self,ok):
        self.status.set(("Verified copy exported. " if ok else "No copy exported. ")+self.op.reason.replace("_"," "))
        self.stage("Local export" if ok else "Export refused")
        if ok:
            self.receipt.configure(state="normal")

    def save_receipt(self):
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension=".json",initialfile="Verification.json",
            filetypes=[("JSON","*.json"),("Readable report","*.txt")])
        if path:
            self.launch(lambda:self.op.save_receipt(Path(path)),lambda _:self.status.set("Receipt exported."))
