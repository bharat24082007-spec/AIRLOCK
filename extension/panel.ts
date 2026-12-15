const byId = (id:string)=>document.getElementById(id)!;
const popup = document.body.classList.contains("popup");
const versionName = chrome.runtime.getManifest().version_name;
const send = (op:string,extra={})=>chrome.runtime.sendMessage({op,...extra});
const when = (stamp?:number|string)=> stamp ? new Date(stamp).toLocaleString() : "None this session";
const label = (s:string)=>s.replaceAll("_"," ");
let disabledHere = false;
let connectedHere = false;
let onTarget = false;
let lastCheck:ReportView|null=null;
let editorState:any=null;
let scannerReady=false;
function inspector(info:any,ready:boolean) {
  const area=byId("inspector");
  area.replaceChildren();
  const live=info?.origin===CONFIG.origin && info.version===versionName;
  const available=live && info.initialized && info.editor && !disabledHere && !info.paused && ready;
  metric(area,"Application",live?info.app:onTarget?"Recognized origin":"No linked editor",!live);
  metric(area,"Adapter",live && info.initialized?"Initialized":"Unavailable",!live);
  metric(area,"Editor",live && info.editor?"Discovered":info?.reason||"Unavailable",!info?.editor);
  metric(area,"Scanner + detectors",ready?"Checks passed":"Unverified",!ready);
  metric(area,"Paste",disabledHere?"Disabled":available?"Available · plain text":"Unavailable",!available);
  metric(area,"Protected file picker",disabledHere?"Disabled":CONFIG.test?"Controlled adapter":"Local export");
  metric(area,"Website file picker","Unsupported");
  metric(area,"Website file drop","Unsupported");
  metric(area,"Clipboard files and images","Unsupported");
  metric(area,"Sanitization","PURIFY · supported formats");
  metric(area,"Approved file release",CONFIG.test?"Controlled attachment":"Local save");
  metric(area,"Live upload delivery","Pending qualification");
  metric(area,"Submission",disabledHere?"Disabled":available && info.submit?"Experimental · click / Enter":"Unavailable",
    !available || !info.submit);
  metric(area,"Recorded tests",CONFIG.test?"Local fixture only":CONFIG.origin===CONFIG.sites.chatgpt?
    "Chrome guest paste · 14 Dec 2026. Send unverified":"Live verification pending");
  if(live) add(area,"small",info.reason+" · "+info.limit);
}
let busy=false;
let epoch=0;
function add(parent:HTMLElement,tag:string,value="",className="") {
  const n=document.createElement(tag);
  n.textContent=value;
  n.className=className;
  parent.append(n);
  return n;
}
function metric(parent:HTMLElement,name:string,value:string,problem=false) {
  const row=add(parent,"div","","metric");
  add(row,"span",name);
  add(row,"span",value,problem?"issue":"");
}
function signal(name:string,reason:string,tone="") {
  byId("state").textContent=name;
  byId("help").textContent=reason;
  byId("signal").dataset.tone=tone;
}
function eventCard(node:HTMLElement,item:EventView) {
  const card=add(node,"article");
  const row=add(card,"div","","line");
  if (item.action==="composer") {
    add(row,"b","Secure Composer · "+label(item.enforcement));
    add(row,"small",when(item.timestamp));
    if (item.enforcement==="verified") add(card,"p","Selected removals checked. Other confidential values may remain.");
    return;
  }
  add(row,"b",item.decision.toUpperCase()+" · "+label(item.enforcement));
  add(row,"small",when(item.timestamp));
  const app=item.action==="upload"?"GATEKEEPER":item.action==="purify"?"PURIFY":item.action==="inspect"?"File X-Ray":Object.keys(CONFIG.sites).find(k=>CONFIG.sites[k]===item.origin) || (item.origin.startsWith("http://127.0.0.1:")?"fixture":"unknown");
  add(card,"strong",app+" · "+item.origin+" · "+item.action);
  add(card,"p",item.action==="upload"?"File sharing decision":item.action==="purify"?"Local transformation":item.category==="none"?"No matches":"[hidden] "+label(item.category.replaceAll(",",", ")));
  if (item.action==="purify" || item.action==="upload") {
    add(card,"small",label(item.enforcement)+" · "+item.latency_ms.toFixed(1)+" ms");
  } else if (item.action==="inspect") {
    add(card,"small",item.latency_ms.toFixed(1)+" ms · "+label(item.health)+" · "+label(item.verification || "integrity pending"));
  } else if (!popup) {
    add(card,"p",(item.warned?"Warning shown · ":"")+(item.health==="ok" || item.health==="insertion_error"?"Scan complete":"Unverified")+" · "+(item.enforcement==="released"?"Gesture released, delivery unknown · ":"")+item.detector.replaceAll(",",", "));
    add(card,"small",item.latency_ms.toFixed(1)+" ms · "+label(item.health)+" · Redaction "+
      (item.verification==="verified"?"selected spans only · other secrets may remain":label(item.verification || "not recorded"))+(item.enforcement==="intercepted"?" · Final receipt pending":""));
  }
}
function renderEvents(report:ReportView|null) {
  const node=byId(popup?"latest":"events");
  node.replaceChildren();
  const ok=report?.database;
  if (!ok) add(node,"p","History unavailable. Check the local host and database.");
  else if (!report.events?.length) add(node,"p","No saved events");
  else for (const event of report.events.slice(0,popup?1:25)) eventCard(node,event);
  if (!popup) {
    byId("total").textContent=ok?"Newest 25 · "+report.total+" saved":"";
    byId("refresh").textContent=ok?"Updated "+new Date().toLocaleTimeString()+" · Local activity across registered browsers":"Refresh failed";
    (byId("clear") as HTMLButtonElement).disabled=!ok || !report.total;
  }
}
function counts(s:SessionInfo) {
  const node=byId("counts");
  node.replaceChildren();
  for (const [n,key] of [[s.scans,"Scan attempts"],[s.stopped,"Stopped initially"],[s.failed,"Incomplete"]] as const) {
    const group=add(node,"div");
    add(group,"b",String(n));
    group.append(key);
  }
  if (!popup) {
    const area=byId("times");
    area.replaceChildren();
    metric(area,"Last complete scan",when(s.success));
    metric(area,"Last failed scan",when(s.failure));
    metric(area,"Last recovery",when(s.recovery));
  }
}
function health(r:ReportView|null,worker:boolean) {
  const node=byId("engines");
  node.replaceChildren();
  metric(node,"Extension",chrome.runtime.id ? "Loaded · "+versionName : "Unknown");
  metric(node,"Service worker",worker?"Connected":"Unavailable",!worker);
  metric(node,"Installed browsers",r?.installed?.join(" / ") || "Unknown");
  metric(node,"Native host",r?.registrations?.join(" / ") || "Unverified",!r?.registrations?.length);
  const names:Record<string,string>={airlock:"AEGIS local rules",gitleaks:"Gitleaks",presidio:"Presidio"};
  for (const [id,name] of Object.entries(names)) {
    const item=r?.engines?.find(e=>e.detector===id);
    const ok=item?.available && item.initialized && item.matched;
    metric(node,name,ok?"Passed · "+item.version:item?.result==="timeout"?"Timed out":"Unverified",!ok);
    if (id!=="airlock") {
      metric(node,name+" worker",item?.isolated && item.initialized
        ? "AppContainer · failures "+item.failures : "Isolation unverified",!item?.isolated || !ok);
    }
    if (id==="presidio") metric(node,"Local NLP",ok && item.model || "Unverified",!ok || !item?.model);
  }
  if (popup) {
    const matches=r?.engines?.filter(e=>e.matched && e.available).length || 0;
    byId("summary").textContent="Integration checks · "+matches+" of "+Object.keys(names).length+" detectors passed";
  }
  metric(node,"File workers","Checked at launch · file coverage varies");
  metric(node,"Coverage","Experimental · indirect disclosures can be missed",true);
  metric(node,"Safety probe",r?.passed?"Block + rescan passed":"Incomplete",!r?.passed);
  metric(node,"Loaded policy",r?.policy?"Validated":"Unverified",!r?.policy);
  metric(node,"Event database",r?.database?"Accessible":"Unverified",!r?.database);
}
function matrix(ready:boolean) {
  if (popup) return;
  const node=byId("matrix");
  node.replaceChildren();
  const entries=Object.values(CONFIG.sites);
  if (CONFIG.test) entries.unshift(CONFIG.origin);
  for (const site of entries) {
    add(node,"strong",site);
    const fixture=site.startsWith("http:");
    const state=site!==CONFIG.origin?"Unavailable":disabledHere?"Disabled by user":!ready?"Unavailable":
      fixture?"Verified":site===CONFIG.sites.chatgpt?"Tested in Chrome guest textarea":"Pending manual verification";
    metric(node,"Clipboard · plain text",state);
    metric(node,"Rich editor · plain text",fixture && state==="Verified"?"Experimental":state.startsWith("Tested")?"Pending manual verification":state);
    add(node,"p",site===CONFIG.origin && (fixture || site===CONFIG.sites.chatgpt)?"Send · experimental for matching forms. No continuous typing or upload checks.":"Submission, typing and uploads · Unsupported");
    add(node,"small",fixture?"2026-12-14 · evidence/phase4/browser.txt":site===CONFIG.sites.chatgpt?
      "2026-12-14 · guest Ctrl+V only · LIVE_QUALIFICATION.md":"No verified date · MANUAL_VERIFICATION.md");
  }
}
async function coverage() {
  if (!popup) return;
  const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
  let origin="";
  if (tab?.url && /^https?:/.test(tab.url)) origin=new URL(tab.url).origin;
  if (!origin && tab.id!==undefined) {
    const answer=await chrome.tabs.sendMessage(tab.id,{op:"coverage"},{frameId:0}).catch(()=>null);
    if (answer?.origin===CONFIG.origin) origin=answer.origin;
  }
  byId("origin").textContent=origin || "Restricted or unknown tab";
  onTarget=origin===CONFIG.origin;
  connectedHere=false;
  editorState=null;
  if (onTarget && tab.id!==undefined) {
    const answer=await chrome.tabs.sendMessage(tab.id,{op:"coverage"},{frameId:0}).catch(()=>null);
    editorState=answer;
    connectedHere=answer?.origin===origin && answer.version===versionName && answer.paused===disabledHere;
  }
}
async function refresh(op="check",extra={}) {
  if (busy) return;
  busy=true;
  const toggle=byId("toggle") as HTMLButtonElement;
  toggle.disabled=true;
  const index=++epoch;
  try {
    const session=await send("session");
    disabledHere=session.paused;
    await coverage();
    toggle.textContent=disabledHere?"Enable":"Pause";
    byId("site").textContent=popup && onTarget?(disabledHere?"Paused on this site":"Enabled on this site"):CONFIG.origin;
    byId("scope").textContent=popup && !onTarget?"This tab is outside the selected site.":disabledHere?
      "Site protection paused. Ordinary paste passes through.":popup && !connectedHere?
      "Enabled, listener unconfirmed. Refresh the website.":CONFIG.test?"Fixture · Supported text fields only.":"Supported text fields only. Live verification pending.";
    if (session.stats.disconnected || session.stats.degraded) signal("Recovering","Rechecking the local connection and detectors.");
    else signal("Starting","Testing detection, redaction and storage.");
    const state=await send(op,extra);
    if (index!==epoch) return;
    const r:ReportView|null=state.result;
    if (op==="check" || !r?.database) lastCheck=r;
    health(lastCheck,true);
    renderEvents(r);
    counts(state.stats);
    const ready=!!(r?.database && lastCheck?.passed && lastCheck.policy && lastCheck.registrations?.length);
    scannerReady=ready;
    matrix(ready);
    if (popup) inspector(editorState,ready);
    else await trialStatus(r);
    if (!popup && r?.database) (byId("keep") as HTMLSelectElement).value=String(r.retention);
    if (popup && !onTarget) signal("Unavailable","This site has no AIRLOCK paste protection.","bad");
    else if (disabledHere) signal("Disabled","You paused checks on the selected website.");
    else if (!r || (popup && !connectedHere)) signal("Unavailable",!r?"No valid native response. Check installation.":"No verified listener on this tab.","bad");
    else if (popup && !editorState?.editor) signal("Unavailable","No unique supported editor. Check the tab before sharing.","bad");
    else if (!ready) signal("Degraded","Checks incomplete. Protected pastes stay stopped until a full scan succeeds.","bad");
    else signal("Ready",popup?"Listener connected. Check coverage below.":"Scanner probe passed. Check the popup for each tab’s listener.","ok");
    if (op==="clear" && r?.database) byId("forget").click();
    if (op==="clear" || op==="retain") byId("feedback").textContent=r?.database?"History settings updated.":"Update failed.";
  } catch {
    scannerReady=false;
    inspector(null,false);
    health(null,false);
    matrix(false);
    signal("Unavailable","Extension communication failed. Reload the extension and site.","bad");
  } finally { busy=false; toggle.disabled=false; }
}
byId("version").textContent="v"+versionName;
byId("fixture").hidden=!CONFIG.test;
byId("gate-open").onclick=async event=>{
  if(!event.isTrusted)return;
  const opened=await send("gate-open").catch(()=>null);
  if(!opened) byId("gate-launch").textContent="Open AIRLOCK from the configured destination tab and check whether protection is enabled.";
};
byId("check").onclick=()=>void refresh();
byId("toggle").onclick=async()=>{
  if (!disabledHere && !confirm("Pause checks on "+CONFIG.origin+"? Pastes will go directly to the website.")) return;
  if (await send("pause",{value:!disabledHere})) await refresh();
};
if (!popup) {
  byId("clear").onclick=()=>{
    if (confirm("Permanently delete all saved AIRLOCK events across registered browsers?")) void refresh("clear");
  };
  byId("settings").onsubmit=e=>{
    e.preventDefault();
    const limit=Number((byId("keep") as HTMLSelectElement).value);
    if (confirm("Keep the latest "+limit+" events and delete older rows now?")) void refresh("retain",{limit});
  };
  let lastProbe=Date.now();
  document.addEventListener("visibilitychange",()=>{
    if (!document.hidden && !busy) void refresh();
  });
  let polling=false;
  setInterval(async()=>{
    if (busy || polling || document.hidden) return;
    if (Date.now()-lastProbe>30000 && !byId("settings").contains(document.activeElement)) {
      lastProbe=Date.now();
      await refresh();
      return;
    }
    polling=true;
    const index=epoch;
    try {
      const state=await send("history").catch(()=>null);
      if (index!==epoch) return;
      renderEvents(state?.result);
      if (state) counts(state.stats);
      await trialStatus(state?.result);
      if (!state?.result?.database || state.stats.degraded || disabledHere!==state.paused) {
        signal(state?.result?"Degraded":"Unavailable","Activity or scan state changed. Check again.","bad");
        scannerReady=false;
        inspector(null,false);
        health(null,!!state);
        matrix(false);
      }
    } finally { polling=false; }
  },1500);
}
let trialTab:number|undefined;
let currentReceipt="";
const trialRows=new Map<string,{step:string,at:string,action:string,decision:string,result:string,
  verification:string|null,visual:"pending"|"user-attested"}>();
const steps:Record<string,[string,string]>={
  safe:["Paste this into an empty editor. Check that it appears once, then clear the draft.","inserted"],
  block:["Paste into an empty editor. Choose Cancel and verify the field remains empty.","cancelled"],
  redact:["Paste and choose Insert redacted. Expect my password is [REDACTED]. Clear the draft.","sanitized"],
  manual:["Only with explicit test-send permission and an available shield, type this into a blank editor. Try Send once and cancel the warning. An unsupported action could send the sample.","cancelled"]
};
function drawResults() {
  byId("results").textContent=Array.from(trialRows.values()).map(r=>r.step+" · "+r.result+" · "+r.visual).join(" / ");
}
async function trialStatus(report:ReportView|null) {
  const tab=trialTab;
  const info=tab===undefined?null:await chrome.tabs.sendMessage(tab,{op:"coverage"},{frameId:0}).catch(()=>null);
  if(tab!==trialTab) return;
  inspector(info,scannerReady);
  const button=byId("confirm") as HTMLButtonElement;
  const step=(byId("step") as HTMLSelectElement).value;
  (byId("arm") as HTMLButtonElement).disabled=!(info?.editor && !info.paused && scannerReady && (step!=="manual" || info.submit));
  button.disabled=true;
  if(tab===undefined) return;
  const trial=await send("trial");
  if(tab!==trialTab) return;
  const event=trial?.tab===tab && trial.step===step && report?.events?.find(r=>r.origin===CONFIG.origin && r.id===trial.id);
  const ok=event && event.decision===(step==="safe"?"allow":"block") && event.enforcement===steps[step][1] &&
    (step!=="redact" || event.verification==="verified");
  byId("trial").textContent=event?"Matched local event · "+event.action+" · "+event.decision+" · "+event.enforcement+
    (ok?"":" · Expected result unconfirmed"):trial?.tab===tab && trial.step===step?"Waiting for the exact sample and action…":"Start a check when the editor is available.";
  if (!event) return;
  currentReceipt=event.id;
  trialRows.set(event.id,{step,at:event.timestamp,action:event.action,decision:event.decision,
    result:event.enforcement,verification:event.verification,visual:trialRows.get(event.id)?.visual??"pending"});
  button.disabled=!ok || trialRows.get(event.id)?.visual==="user-attested";
  drawResults();
}
if(!popup) {
  const choice=byId("step") as HTMLSelectElement;
  const reset=()=>{
    trialRows.clear(); currentReceipt=""; drawResults();
    (byId("confirm") as HTMLButtonElement).disabled=true;
    byId("trial").textContent="No check active.";
    void send("forget");
  };
  byId("forget").onclick=reset;
  byId("open").onclick=async()=>{
    reset();
    trialTab=(await chrome.tabs.create({url:CONFIG.origin+"/"})).id;
    setTimeout(()=>void refresh(),1200);
  };
  function describe() {
    byId("instruction").textContent=steps[choice.value][0]+" Return here within two minutes.";
    byId("sample").textContent=choice.value==="safe"?"AIRLOCK local draft check":"my password is LabNeverLive!7";
    (byId("confirm") as HTMLButtonElement).disabled=true;
    (byId("arm") as HTMLButtonElement).disabled=true;
  }
  describe();
  choice.onchange=describe;
  byId("arm").onclick=async()=>{
    if(trialTab!==undefined && await send("arm",{tab:trialTab,step:choice.value})) {
      (byId("confirm") as HTMLButtonElement).disabled=true;
      byId("trial").textContent="Waiting for your test in the linked tab. Copy the sample above.";
    }
  };
  byId("confirm").onclick=()=>{
    const row=trialRows.get(currentReceipt);
    if(row && row.step===choice.value) { row.visual="user-attested";drawResults(); }
  };
  byId("export").onclick=()=>{
    const report={version:versionName,origin:CONFIG.origin,controlled:CONFIG.test,
      exported:new Date().toISOString(),browser:navigator.userAgent.match(/(?:Edg|Chrome)\/[0-9.]+/g)?.at(-1),
      scannerAtLastCheck:scannerReady,observations:[...trialRows.values()]};
    const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));
    const a=document.createElement("a");a.download="airlock-qualification.json";a.href=url;a.click();
    setTimeout(()=>URL.revokeObjectURL(url),5000);
  };
} else {
  setInterval(async()=>{
    if(!busy) {
      await coverage();inspector(editorState,scannerReady);
      if(!editorState?.editor && !disabledHere) signal("Unavailable","No supported editor in this tab.","bad");
      else if(editorState?.editor && scannerReady && !disabledHere && connectedHere)
        signal("Ready","Listener connected. Check coverage below.","ok");
    }
  },1500);
}
void refresh();
