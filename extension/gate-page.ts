{
// This page owns the File objects. Original bytes never enter a destination DOM here.
const CHUNK_BYTES=96<<10, FILE_BYTES=4<<20, BATCH_BYTES=8<<20;
type GateReport={sha:string; format:string; status:string; policy:string; issues:string[]; choices:string[];
  metadata:string[]; members:string[]; findings:{category:string;detector:string;rule:string}[];
  engines:{detector:string;version:string;result:string}[];timings:Record<string,number>};
type GateRow={id:string; name:string; file:File; data?:ArrayBuffer; report?:GateReport; output?:{blob:ArrayBuffer;sha:string;ext:string;report:GateReport};
  card:HTMLElement; select:HTMLInputElement; override:HTMLInputElement};
const gateRows:GateRow[]=[];
const find=<T extends HTMLElement>(id:string)=>document.getElementById(id) as T;
const picker=find<HTMLInputElement>("source-files"), gateState=find("gate-state"), list=find("gate-files");
const approvalBox=find<HTMLFieldSetElement>("approve-box"), confirmedReview=find<HTMLInputElement>("confirmed");
const save=find<HTMLAnchorElement>("gate-save");
const wire=chrome.runtime.connect({name:"gatekeeper"});
let working=false, dead=false, finished=false, attach=false, policyStamp="";
let objectURL="";
let request:{id:string; accept:(value:any)=>void; reject:(error:Error)=>void}|undefined;
function display(value:string){gateState.textContent=value;}
function cleanURL() {if(objectURL) URL.revokeObjectURL(objectURL);objectURL="";}
function revoke(value:string) {
  dead=true; picker.disabled=approvalBox.disabled=true;
  (find<HTMLButtonElement>("gate-cancel")).disabled=true;
  list.querySelectorAll<HTMLInputElement|HTMLButtonElement>("input,button").forEach(e=>e.disabled=true);
  for(const row of gateRows){row.data=undefined;row.output=undefined;}
  cleanURL();save.hidden=true;
  display(value);
}
wire.onDisconnect.addListener(()=>{
  void chrome.runtime.lastError;
  request?.reject(Error("disconnected"));
  request=undefined;
  if(!finished && !dead) revoke("Unavailable or expired. Start a fresh selection from AIRLOCK.");
});
wire.onMessage.addListener(msg=>{
  if(msg.ready===true && msg.origin===CONFIG.origin && typeof msg.attach==="boolean") {
    attach=msg.attach;
    find("destination").textContent="Destination · "+msg.origin;
    find("boundary").textContent=attach?"Controlled attachment adapter. The destination can read approved files immediately after release.":
      "Local export only. Share the saved copy manually. Direct website selection is outside this workflow.";
    void ask({op:"open"}).then(reply=>{
      if (!/^[a-f0-9]{64}$/.test(reply.policy)) throw Error();
      policyStamp=reply.policy;
      display("Ready");
      updatePicker();
    }).catch(()=>revoke("Local file scanner unavailable. Check setup and native registration."));
    return;
  }
  const pending=request;
  if (!pending || pending.id!==msg.request || msg.v!==3) {wire.disconnect();return;}
  request=undefined;
  if (msg.ok===true) pending.accept(msg.result);
  else pending.reject(Error("refused"));
});
function ask(body:Record<string,unknown>,release=false):Promise<any> {
  return new Promise((accept,reject)=>{
    if(dead || request) return reject(Error("inactive"));
    const id=crypto.randomUUID().replaceAll("-","");
    request={id,accept,reject};
    try { wire.postMessage(release?{request:id,...body}:{request:id,body}); }
    catch {request=undefined;reject(Error("disconnected"));}
  });
}
function append(parent:HTMLElement, tag:string, text?:string) {
  const el=document.createElement(tag);
  if(text)el.textContent=text;
  parent.append(el);
  return el;
}
function encode(bytes:Uint8Array) {
  let binary="";
  for(let i=0;i<bytes.length;i+=16384) binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
  return btoa(binary);
}
async function hash(bytes:ArrayBuffer){
  return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),v=>v.toString(16).padStart(2,"0")).join("");
}
function updatePicker() {
  for (const row of gateRows) row.card.inert=dead || finished || working;
  picker.disabled=dead || finished || working || !policyStamp || gateRows.length>=6;
  approvalBox.disabled=dead || finished || working || !gateRows.some(row=>eligible(row));
}
function eligible(row:GateRow) {
  return !!row.output || row.report?.policy==="ALLOW" || row.report?.policy==="WARN" && row.override.checked;
}
function action(label:string, parent:HTMLElement, callback:()=>void) {
  const b=append(parent,"button",label) as HTMLButtonElement;
  b.type="button";
  b.addEventListener("click",e=>{if(e.isTrusted && !dead && !finished && !working) callback();});
  return b;
}
function draw(row:GateRow,state:string) {
  const report=row.output?.report||row.report;
  row.card.replaceChildren();
  append(row.card,"h2",row.name);
  const displayedSize=row.output?.blob.byteLength??row.file.size;
  append(row.card,"p",displayedSize.toLocaleString()+" bytes · "+(report?.format||row.file.type||"type pending")+" · "+state);
  const controls=append(row.card,"div");
  controls.className="row-actions";
  action("Remove",controls,()=>void remove(row));
  if(!report) return;
  const proof=append(row.card,"details");
  append(proof,"summary",report.format+" · "+report.status+" · "+report.policy);
  append(proof,"p","SHA-256 "+report.sha);
  append(proof,"pre",[
    ...report.findings.map(f=>f.category+" · "+f.detector+" / "+f.rule+" · [hidden]"),
    ...report.metadata.map(f=>"Structure · "+f),...report.issues.map(f=>"Coverage · "+f),
    ...report.engines.map(e=>e.detector+" "+e.version+" · "+e.result),
    ...Object.entries(report.timings).map(([stage,ms])=>stage+" · "+Math.round(ms)+" ms"),
  ].join("\n")||"No reported findings");
  const label=append(controls,"label","Include this "+(row.output?"verified copy":"file")+" ");
  label.append(row.select);
  row.select.checked=false;
  row.select.disabled=!eligible(row);
  row.select.onchange=()=>{confirmedReview.checked=false;};
  if(!row.output && report.policy==="WARN") {
    const override=append(controls,"label","Approve warning override ");
    override.append(row.override);
    row.override.onchange=()=>{row.select.checked=false;row.select.disabled=!eligible(row);confirmedReview.checked=false;updatePicker();};
  }
  const transformable=["pdf","jpeg","png","webp","tiff","docx","xlsx","pptx","zip"].includes(report.format) || report.choices.length>0;
  if(!row.output && transformable && ["SANITIZE_REQUIRED","WARN","UNABLE_TO_VERIFY"].includes(report.policy)) {
    const plan=append(row.card,"details");
    append(plan,"summary","Review local sanitization options");
    append(plan,"p",report.format==="pdf"?"Flatten all pages. Search, links, forms and accessibility are lost.":
      ["jpeg","png","webp","tiff"].includes(report.format)?"Rebuild as PNG and remove metadata. Rectangles permanently replace pixels.":
      ["docx","xlsx","pptx"].includes(report.format)?"Remove core and custom properties and thumbnails. Supports standard Word comments.":
      "Replace selected source spans or discard selected top-level archive entries. Output behavior can change.");
    append(plan,"small","Use PURIFY in File X-Ray for visual preview and advanced editing. An exported copy can be selected here for a fresh inspection.");
    const edits=report.choices.map((text,i)=>{
      const label=append(plan,"label",text+" ");
      const edit=document.createElement("input");edit.type="checkbox";label.append(edit);
      append(plan,"br");
      return {i,edit};
    });
    const items=report.format==="zip"?report.members.map(n=>{
      const label=append(plan,"label","Exclude member "+n+" ");
      const omit=document.createElement("input");omit.type="checkbox";label.append(omit);
      return {n,omit};
    }):[];
    const box=append(plan,"input") as HTMLInputElement;
    box.placeholder="page,left,top,right,bottom";
    box.setAttribute("aria-label","Optional pixel rectangle");
    box.hidden=!["jpeg","png","webp","tiff","pdf"].includes(report.format);
    const comments=document.createElement("input");comments.type="checkbox";
    if(report.format==="docx") append(plan,"label","Remove standard Word comments ").append(comments);
    const allow=document.createElement("input");allow.type="checkbox";
    append(plan,"label","Approve these transformations ").append(allow);
    plan.addEventListener("input",event=>{if (event.target!==allow) allow.checked=false;});
    action("Sanitize and verify",plan,()=>{
      if(!allow.checked)return display("Approve the selected transformations first.");
      const boxes=box.value.trim()?[box.value.split(",").map(Number)]:[];
      void sanitize(row,{edits:edits.filter(x=>x.edit.checked).map(x=>x.i),boxes,
        omit:items.filter(x=>x.omit.checked).map(x=>Number(x.n)),comments:comments.checked});
    });
  }
}
async function remove(row:GateRow) {
  working=true;updatePicker();
  try {
    if(row.data) await ask({op:"remove",file:row.id});
    gateRows.splice(gateRows.indexOf(row),1);
    row.card.remove();
    confirmedReview.checked=false;
    display("File removed");
  } catch {revoke("Removal could not be confirmed. Start a fresh session.");wire.disconnect();}
  finally {working=false;updatePicker();}
}
async function sanitize(row:GateRow,plan:Record<string,unknown>) {
  working=true;updatePicker();
  display("Sanitizing and independently verifying");
  try {
    const r=await ask({op:"sanitize",file:row.id,...plan});
    if (!r.verified){display("Verification failed or the copy still requires review.");return;}
    if(!Number.isInteger(r.size) || r.size<=0 || r.size>FILE_BYTES || !/^[a-z0-9]{1,12}$/.test(r.ext)) throw Error();
    const bytes=new Uint8Array(r.size);
    for(let i=0;i<bytes.length;i+=CHUNK_BYTES){
      const item=await ask({op:"read",file:row.id,seq:i/CHUNK_BYTES});
      const part=Uint8Array.from(atob(item.data),c=>c.charCodeAt(0));
      if(part.length!==Math.min(CHUNK_BYTES,bytes.length-i)) throw Error();
      bytes.set(part,i);
    }
    if(await hash(bytes.buffer)!==r.sha) throw Error();
    row.output={blob:bytes.buffer,sha:r.sha,ext:r.ext,report:r.report};
    draw(row,"Verified copy available");
    display("Waiting for decision");
  } catch {revoke("Sanitization or transfer failed. Start a fresh session.");wire.disconnect();}
  finally {working=false;confirmedReview.checked=false;updatePicker();}
}
let pickerArmed=false;
picker.addEventListener("click",e=>{if(e.isTrusted && !picker.disabled) pickerArmed=true;});
picker.addEventListener("cancel",()=>{
  pickerArmed=false;
  if(!working && !dead) display("Selection cancelled");
});
picker.addEventListener("change",async ()=>{
  if(!pickerArmed || working || dead || !policyStamp) return;
  pickerArmed=false;
  const files=Array.from(picker.files||[]);
  picker.value="";
  if (!files.length) return;
  if (files.length+gateRows.length>6 || files.reduce((n,f)=>n+f.size,0)+gateRows.reduce((n,r)=>n+r.file.size,0)>BATCH_BYTES ||
      files.some(f=>!f.size || f.size>FILE_BYTES)) {display("Selection exceeds limits. Choose up to 6 files, 4 MiB each and 8 MiB total.");return;}
  working=true;confirmedReview.checked=false;updatePicker();
  try{
    for (const file of files) {
      const row:GateRow={id:crypto.randomUUID().replaceAll("-",""),name:file.name,file,card:append(list,"article"),
        select:document.createElement("input"),override:document.createElement("input")};
      row.select.type=row.override.type="checkbox";
      gateRows.push(row);
      display("Reading selected bytes");
      draw(row,"Selected");
      const snapshotStarted=performance.now();
      const data=await file.arrayBuffer();
      const digest=await hash(data);
      const extension=file.name.split(".").at(-1)?.toLowerCase()||"";
      const ext=/^[a-z0-9]{1,12}$/.test(extension)?extension:"";
      const transferStarted=performance.now();
      await ask({op:"begin",file:row.id,size:data.byteLength,sha:digest,ext});
      row.data=data;
      for(let i=0;i<data.byteLength;i+=CHUNK_BYTES) {
        const part=new Uint8Array(data,i,Math.min(CHUNK_BYTES,data.byteLength-i));
        const ack=await ask({op:"chunk",file:row.id,seq:i/CHUNK_BYTES,length:part.length,data:encode(part)});
        if (ack.bytes!==i+part.length) throw Error();
        display("Transferred "+ack.bytes.toLocaleString()+" / "+data.byteLength.toLocaleString()+" bytes");
      }
      const transferMs=performance.now()-transferStarted;
      display("Inspecting with File X-Ray");
      row.report=await ask({op:"inspect",file:row.id});
      if(row.report?.sha!==digest) throw Error();
      Object.assign(row.report.timings,{snapshot:transferStarted-snapshotStarted,native_transfer:transferMs});
      draw(row,row.report.policy);
    }
    display("Waiting for decision");
  } catch {revoke("Inspection or transfer failed. No release authorized.");wire.disconnect();}
  finally {working=false;updatePicker();}
});
const cancelGate=find<HTMLButtonElement>("gate-cancel");
cancelGate.addEventListener("click",e=>{
  if(!e.isTrusted || dead || finished)return;
  if(!request) void ask({op:"cancel"}).catch(()=>{}).finally(()=>wire.disconnect());
  else wire.disconnect();
  revoke("Cancelled. Start a fresh protected selection.");
});
find("gate-approve").addEventListener("click",async e=>{
  if(!e.isTrusted || !confirmedReview.checked || working || finished || dead) return;
  const rows=gateRows.filter(r=>r.select.checked);
  if(!rows.length || rows.some(r=>!eligible(r)) || !attach && rows.length!==1) {
    display(attach?"Select only eligible files.":"Select exactly one eligible copy for local export.");return;
  }
  working=true;updatePicker();
  try{
    const approved=[];
    for(const row of rows){
      const bytes=row.output?.blob||row.data;
      const digest=row.output?.sha||row.report?.sha;
      if(!bytes || !digest || await hash(bytes)!==digest) throw Error();
      approved.push({name:row.output?"Purified-"+row.name.replace(/\.[^.]+$/,"")+"."+row.output.ext:row.name,
        bytes,sha:digest,file:row.id,output:!!row.output,override:!row.output && row.override.checked});
    }
    const grant=await ask({op:"approve",selection:approved.map(({file,sha,output,override})=>({file,sha,output,override})),
      policy:policyStamp,action:attach?"attach":"local_export"});
    if(!grant.approved || dead) throw Error();
    if (attach) {
      await ask({op:"consume"});
      if(dead) throw Error();
      cancelGate.disabled=true;
      display("Committing approved release");
      await ask({op:"release",files:approved.map(({name,sha,bytes})=>({name,sha,size:bytes.byteLength,data:encode(new Uint8Array(bytes))}))},true);
      finished=true;
      display("Released to the controlled page");
      find("delivery").textContent="The page can read the approved bytes. This workspace cannot confirm delivery.";
      wire.disconnect();
    } else {
      objectURL=URL.createObjectURL(new Blob([approved[0].bytes],{type:"application/octet-stream"}));
      setTimeout(()=>{cleanURL();save.hidden=true;},120000);
      save.href=objectURL;save.download=approved[0].name;save.hidden=false;
      finished=true;
      wire.disconnect();
      cancelGate.disabled=true;
      display("Approved for local export");
      save.addEventListener("click",()=>{setTimeout(cleanURL,1000);save.hidden=true;display("Local save requested");},{once:true});
    }
    for(const row of gateRows){row.data=undefined;row.output=undefined;}
  } catch {revoke("Release could not be confirmed. Check the destination before retrying.");wire.disconnect();}
  finally {working=false;updatePicker();}
});
window.addEventListener("pagehide",()=>{cleanURL();wire.disconnect();});
}
