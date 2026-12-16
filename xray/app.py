"""AIRLOCK File X-Ray, local Windows file picker and in-memory inspection viewer."""
from pathlib import Path
import threading
from queue import Queue,Empty
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from tkinterdnd2 import DND_FILES, TkinterDnD
sys.path.insert(0,str(Path(__file__).resolve().parent))
from controller import Inspector, DEFAULT_DB, VERSION, history, ensure_store

INK="#153538"
DIM="#506969"
TEAL="#08675e"
PAPER="#f1f6f5"


def words(value):
    return str(value).replace("_"," ")


def location(where):
    return "  ·  ".join(f"{words(k)} {words(v)}" for k,v in where.items()) or "File"


class Viewer:
    def __init__(self,root,database=DEFAULT_DB,*,parent=None,inspector=None,operation_factory=None,
                 activity=None,available=lambda:True,design=None):
        self.root=root
        self.inspector=inspector if inspector is not None else Inspector(database)
        self.operation_factory=operation_factory
        self.available=available
        self.design=design
        self.sharing=False
        self.stop=threading.Event()
        self.messages=Queue(maxsize=256)
        self.reports={}
        self.active=False
        self.workspace=None
        self.closing=False
        if parent is None:
            root.title("AIRLOCK   /   File X-Ray")
            root.geometry("1130x765")
            root.minsize(900,610)
            root.configure(bg=PAPER)
            root.protocol("WM_DELETE_WINDOW",self.close)
        if design is None:
            style=ttk.Style()
            style.theme_use("clam")
            style.configure(".",font=("Segoe UI",10),background=PAPER,foreground=INK)
            style.configure("Treeview",background="white",fieldbackground="white",rowheight=32,borderwidth=0)
            style.map("Treeview",background=[("selected","#c6ede3")],foreground=[("selected",INK)])
            style.configure("Treeview.Heading",font=("Segoe UI Semibold",10),padding=(7,6))
            style.configure("TButton",padding=(14,8),borderwidth=0,background="#dcebe7")
            style.map("TButton",background=[("active","#bbddd5")])
            style.configure("Start.TButton",background=TEAL,foreground="white")
            style.map("Start.TButton",background=[("active","#09584f"),("disabled","#cedddb")])
            style.configure("TProgressbar",background=TEAL,troughcolor="#dfebe8",borderwidth=0)
        if parent is None:
            head=tk.Frame(root,bg=INK,padx=24,pady=18)
            head.pack(fill="x")
            tk.Label(head,text="AIRLOCK    /    File X-Ray",font=("Segoe UI Semibold",19),bg=INK,fg="white").pack(side="left")
            tk.Label(head,text=f"LOCAL INSPECTION     •     {VERSION}",bg=INK,fg="#a1ded2",
                     font=("Segoe UI Semibold",10)).pack(side="right")
        body=ttk.Frame(parent or root,padding=(22,16) if parent is None else (0,8))
        body.pack(fill="both",expand=True)
        bar=ttk.Frame(body)
        bar.pack(fill="x")
        self.choose=ttk.Button(bar,text="Choose files…",style="Start.TButton",command=self.pick)
        self.choose.pack(side="left")
        self.purify=ttk.Button(bar,text="PURIFY selected…",command=self.clean,state="disabled")
        self.purify.pack(side="left",padx=(8,0))
        self.cancel=ttk.Button(bar,text="Cancel scan",command=self.stop.set,state="disabled")
        self.cancel.pack(side="left",padx=8)
        self.retry=ttk.Button(bar,text="Retry batch",command=lambda:self.start(self.paths),state="disabled")
        self.retry.pack(side="left")
        ttk.Button(bar,text="Local activity",command=activity or self.activity).pack(side="right")
        self.clear=ttk.Button(bar,text="Clear view",command=self.reset)
        self.clear.pack(side="right",padx=8)
        drop=ttk.Label(body,text="Drop local files here   ·   Up to 20 files   ·   16 MiB each",
                       padding=(14,13),style="CardAccent.TLabel" if design else "TLabel")
        drop.pack(fill="x",pady=(15,10))
        drop.drop_target_register(DND_FILES)
        drop.dnd_bind("<<Drop>>",lambda e:self.start(root.tk.splitlist(e.data)))
        self.progress=ttk.Progressbar(body,maximum=100)
        self.progress.pack(fill="x")
        self.status=ttk.Label(body,text="Select files to begin. No files are monitored in the background.",
                              style="Muted.TLabel" if design else "TLabel")
        self.status.pack(anchor="w",pady=7)
        split=ttk.Panedwindow(body,orient="horizontal")
        split.pack(fill="both",expand=True)
        self.list=ttk.Treeview(split,columns=("state","review"),displaycolumns=("state",),selectmode="browse")
        self.list.heading("#0",text="Selected files",anchor="w")
        self.list.heading("state",text="Inspection")
        self.list.heading("review",text="Local copy")
        self.list.column("#0",width=176,minwidth=110)
        self.list.column("state",width=100,minwidth=72,anchor="center")
        self.list.column("review",width=102,minwidth=75)
        self.list.bind("<<TreeviewSelect>>",self.show)
        split.add(self.list,weight=1)
        details=ttk.Frame(split,padding=(14,0,0,0))
        split.add(details,weight=4)
        self.title=ttk.Label(details,font=("Segoe UI Semibold",15))
        self.title.pack(anchor="w")
        self.summary=ttk.Label(details,style="Muted.TLabel" if design else "TLabel",wraplength=535)
        self.summary.pack(anchor="w",pady=(4,8))
        self.tabs=ttk.Notebook(details)
        self.tabs.pack(fill="both",expand=True)
        self.panes={}
        self.finding_trees={}
        self.member_ids={}
        for name in ["Findings","Metadata","Archive tree","OCR","Integrity & engines"]:
            frame=ttk.Frame(self.tabs)
            self.tabs.add(frame,text=name)
            if name=="Archive tree" and design:
                self.archive=ttk.Treeview(frame,columns=("format","bytes","state"),selectmode="browse")
                for key,label,width in (("#0","Structure",152),("format","Format",76),("bytes","Bytes",72),
                                        ("state","Inspection",94)):
                    self.archive.heading(key,text=label,anchor="w")
                    self.archive.column(key,width=width)
                tree_scroll=ttk.Scrollbar(frame,command=self.archive.yview)
                tree_scroll.pack(side="right",fill="y")
                self.archive.configure(yscrollcommand=tree_scroll.set)
                self.archive.pack(fill="both",expand=True)
                continue
            if name in ("Findings","Metadata") and design:
                jump=ttk.Button(frame,text="Open reported location",state="disabled")
                jump.pack(side="bottom",anchor="e",padx=6,pady=5)
                tree=ttk.Treeview(frame,columns=("value","source"),selectmode="browse")
                for key,label,width in (("#0","Category and location",220),("value","Masked value",115),
                                        ("source","Detector",100)):
                    tree.heading(key,text=label,anchor="w")
                    tree.column(key,width=width,minwidth=65)
                scroll=ttk.Scrollbar(frame,command=tree.yview)
                scroll.pack(side="right",fill="y")
                tree.configure(yscrollcommand=scroll.set)
                tree.pack(fill="both",expand=True)
                jump.configure(command=lambda key=name:self.open_location(key))
                tree.bind("<Return>",lambda _,key=name:self.open_location(key))
                tree.bind("<<TreeviewSelect>>",lambda _,key=name:self.update_location(key))
                self.finding_trees[name]=(tree,jump,{})
                continue
            scroll=ttk.Scrollbar(frame)
            scroll.pack(side="right",fill="y")
            area=tk.Text(frame,width=42,height=8,wrap="word",padx=16,pady=12,relief="flat",bg="white",fg=INK,
                         font=("Segoe UI",10),yscrollcommand=scroll.set,state="disabled",spacing2=2)
            area.pack(fill="both",expand=True)
            area.tag_configure("title",font=("Segoe UI Semibold",11),foreground=TEAL,spacing1=7)
            area.tag_configure("small",foreground=DIM,spacing3=8)
            scroll.configure(command=area.yview)
            self.panes[name]=area
        ttk.Label(body,text="A complete scan can miss sensitive content. Review findings before sharing.",
                  style="Muted.TLabel" if design else "TLabel").pack(anchor="w",pady=(8,0))
        self.show()
        root.after(60,self.poll)

    def reset(self):
        if self.active:
            return
        self.list.delete(*self.list.get_children())
        self.reports.clear()
        self.paths=[]
        self.retry.configure(state="disabled")
        self.progress["value"]=0
        self.status.configure(text="No files selected.")
        self.show()

    def pick(self):
        self.start(filedialog.askopenfilenames(parent=self.root,title="Inspect local files"))

    def start(self,paths):
        if not paths or not self.available() or self.active or (self.workspace and self.workspace.win.winfo_exists()):
            return
        if len(paths)>20:
            messagebox.showwarning("Limit","Choose at most 20 files.")
            return
        self.reset()
        self.active=True
        self.stop.clear()
        self.choose.configure(state="disabled")
        self.clear.configure(state="disabled")
        self.cancel.configure(state="normal")
        batch=[Path(p) for p in paths]
        self.paths=batch
        for i,path in enumerate(batch):
            self.list.insert("","end",iid=str(i),text=path.name,values=["Queued"])
        self.list.selection_set("0")
        threading.Thread(target=self.work,args=(batch,),daemon=True).start()

    def work(self,paths):
        try:
            for i,path in enumerate(paths):
                if self.stop.is_set():
                    break
                def update(pct,stage):
                    self.messages.put(("progress",i,(pct,stage,len(paths))))
                result=self.inspector.inspect(path,self.stop,update)
                self.messages.put(("result",i,result))
        except Exception as error:
            self.messages.put(("error",i,words(error) if self.operation_factory else "Worker error"))
        finally:
            self.messages.put(("done",0,None))

    def poll(self):
        try:
            while True:
                op,i,data=self.messages.get_nowait()
                row=str(i)
                if op=="progress":
                    pct,stage,n=data
                    self.progress["value"]=(i*100+pct)/n
                    self.status.configure(text=f"File {i+1} of {n}   ·   {words(stage)}")
                    self.list.set(row,"state","Inspecting")
                elif op=="result":
                    self.reports[row]=data
                    self.list.set(row,"state",words(data["status"]))
                    self.show()
                elif op=="error":
                    self.list.set(row,"state",data)
                else:
                    self.active=False
                    for key in self.list.get_children():
                        if self.list.set(key,"state")=="Queued":
                            self.list.set(key,"state","Not started")
                    self.choose.configure(state="normal")
                    self.clear.configure(state="normal")
                    self.cancel.configure(state="disabled")
                    self.retry.configure(state="normal" if self.paths else "disabled")
                    self.status.configure(text=f"{len(self.reports)} reports in this batch   ·   Select a file to review its results.")
                    self.show()
                    if self.closing:
                        self.close()
                        return
        except Empty:
            self.root.after(60,self.poll)

    def clean(self,page=1):
        chosen=self.list.selection()
        if not chosen or self.active or not self.available() or chosen[0] not in self.reports:
            return
        from purify_ui import Workspace
        row=chosen[0]
        scan=self.reports[row]["scan_id"]
        def stage(label):
            if self.sharing and self.reports.get(row,{}).get("scan_id")==scan:
                self.list.set(row,"review",label)
        try:
            self.workspace=Workspace(self.root,self.inspector,self.paths[int(row)],self.reports[row],
                                     operation_factory=self.operation_factory,sharing=self.sharing,design=self.design,
                                     initial_page=page,stage_callback=stage)
            stage("Reviewing")
        except Exception as error:
            from clean_types import Refuse
            reason=words(error) if isinstance(error,Refuse) else "Could not start a private operation"
            messagebox.showwarning("Inspection only",reason,parent=self.root)

    def location_target(self,name):
        tree,_,locations=self.finding_trees[name]
        selection=tree.selection()
        where=locations.get(selection[0],{}) if selection else {}
        member=str(where.get("member",""))
        if member and member in self.member_ids:
            return ("member",member)
        page=str(where.get("page",""))
        chosen=self.list.selection()
        report=self.reports.get(chosen[0],{}) if chosen else {}
        if page.isdecimal() and 1<=int(page)<=12 and not member and report.get("format")=="pdf":
            return ("page",int(page))
        return None

    def update_location(self,name):
        self.finding_trees[name][1].configure(state="normal" if self.location_target(name) else "disabled")

    def open_location(self,name):
        target=self.location_target(name)
        if target and target[0]=="member":
            self.tabs.select(2)
            row=self.member_ids[target[1]]
            self.archive.selection_set(row)
            self.archive.focus(row)
            self.archive.see(row)
            self.archive.focus_set()
        elif target and target[0]=="page":
            self.clean(page=target[1])
        return "break"

    def show(self,event=None):
        self.list.configure(displaycolumns=("state","review") if self.sharing else ("state",))
        selection=self.list.selection()
        r=self.reports.get(selection[0]) if selection else None
        self.purify.configure(state="normal" if r and not self.active else "disabled")
        self.title.configure(text="Inspection report" if not r else
            f"{r['format'].upper()}   ·   {words(r['risk']).capitalize()}   ·   {words(r['status'])}")
        self.summary.configure(text="Results appear here when a file has been inspected." if not r else
            f"{r['size'] if r['size'] is not None else 'Unknown size in'} bytes   ·   Detector hits {len(r['findings'])}   ·   Structural findings {len(r['metadata'])}\n"
            f"{r['duration_ms']:.0f} ms   ·   Original {r['integrity']}   ·   Activity {r['activity']}"+
            ("\n"+", ".join(map(words,r["issues"])) if r["issues"] else ""))
        if self.design:
            self.archive.delete(*self.archive.get_children())
            self.member_ids.clear()
            for item in r["items"] if r else []:
                member=item["member"]
                parent=self.member_ids.get(member.rpartition("/")[0],"") if member else ""
                self.member_ids[member]=self.archive.insert(parent,"end",text=f"Member {member}" if member else "Original",
                    values=(item["format"].upper(),item["size"],words(item["status"])),open=not member)
            for name,(tree,jump,locations) in self.finding_trees.items():
                tree.delete(*tree.get_children())
                locations.clear()
                jump.configure(state="disabled")
                findings=r["findings" if name=="Findings" else "metadata"] if r else []
                if not findings:
                    text="No matches reported" if r else "Inspect a file to view findings"
                    tree.insert("","end",text=text)
                for finding in findings:
                    node=tree.insert("","end",text=words(finding["category"]).capitalize(),
                                     values=(finding["masked"],finding["detector"]))
                    loc=finding["location"]
                    locations[node]=loc
                    for line in (location(loc),f"Sensitivity {finding['sensitivity']} · {finding['confidence']}",
                                 f"{finding['rule']} · {finding['version']}",finding["remedy"]):
                        child=tree.insert(node,"end",text=line)
                        locations[child]=loc
        for name,area in self.panes.items():
            area.configure(state="normal")
            area.delete("1.0","end")
            def line(text,tag=""):
                area.insert("end",text+"\n",tag)
            if r:
                if name in ("Findings","Metadata"):
                    for f in r["findings" if name=="Findings" else "metadata"]:
                        line(words(f["category"]).capitalize()+"   ·   "+f["sensitivity"]+"   ·   "+f["masked"],"title")
                        line(location(f["location"]))
                        line(f"{f['detector']} {f['version']}  /  {f['rule']}  ·  {f['confidence']}")
                        line(f["remedy"],"small")
                    if area.index("end-1c")=="1.0":
                        line("No matches reported. Check inspection status and limitations.")
                elif name=="Archive tree":
                    for item in r["items"]:
                        member=item["member"]
                        prefix="    "*member.count("/")+"↳ Member "+member if member else "Original"
                        line(f"{prefix}    {item['format'].upper()}   ·   {item['size']} bytes   ·   {words(item['status'])}")
                    line("Member numbers follow archive order. Names are withheld.","small")
                elif name=="OCR":
                    for sample in r["ocr"]:
                        line(location(sample["location"]),"title")
                        line(f"{sample['characters']} characters   ·   {sample['ms']} ms")
                    line("English OCR only. Confidence is the mean word score from 0 to 100. Results may be incomplete." if r["ocr"] else "No OCR result.")
                else:
                    line("SHA-256 before inspection","title")
                    line(r["sha256"] or "Unavailable")
                    line("SHA-256 after inspection","title")
                    line(r.get("after_sha256","Unavailable"))
                    line("Execution","title")
                    line("Scan ID   "+r["scan_id"],"small")
                    for k,v in r["versions"].items():
                        line(f"{k}   {v}")
                    for engine in r["engines"]:
                        line(f"{engine['detector']} {engine['version']}   ·   {engine['result']}")
                    if not r["engines"]:
                        line("No text engine results.")
                    for k,v in r["times"].items():
                        line(f"{k}   {v} ms")
            area.configure(state="disabled")

    def activity(self):
        dialog=tk.Toplevel(self.root)
        dialog.title("Shared AIRLOCK activity")
        area=tk.Text(dialog,width=94,height=22,wrap="word",padx=12,pady=12,font=("Segoe UI",10))
        area.pack(fill="both",expand=True)
        def refresh(action="history"):
            if action=="clear" and not messagebox.askyesno("Delete history","Delete all saved AIRLOCK events, including browser checks?",parent=dialog):
                return
            area.configure(state="normal")
            area.delete("1.0","end")
            try:
                ensure_store(self.inspector.db)
                report=history(self.inspector.db,action)
                area.insert("end",f"{report['total']} events   ·   Limit {report['retention']}   ·   Newest 25\n\n")
                for row in report["events"]:
                    area.insert("end",f"{row['timestamp']}    {row['action']}   ·   {row['decision']}   ·   {row['enforcement']}   ·   {row['category']}\n")
            except Exception:
                area.insert("end","History unavailable")
            area.configure(state="disabled")
        ttk.Button(dialog,text="Refresh",command=refresh).pack(side="left",padx=12,pady=10)
        ttk.Button(dialog,text="Delete shared history",command=lambda:refresh("clear")).pack(side="right",padx=12,pady=10)
        refresh()

    def close(self):
        if self.workspace and self.workspace.win.winfo_exists():
            self.workspace.close()
            if self.workspace.win.winfo_exists():
                return
        if self.active:
            self.closing=True
            self.stop.set()
            return
        self.inspector.close()
        self.root.destroy()


if __name__=="__main__":
    window=TkinterDnD.Tk()
    Viewer(window)
    window.mainloop()
