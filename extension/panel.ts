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
  add(row,"b",item.decision.toUpperCase()+" · "+label(item.enforcement));
  add(row,"small",when(item.timestamp));
  add(card,"strong",item.origin+" · "+item.action);
  add(card,"p",item.category==="none"?"No matches":"[hidden] "+label(item.category.replaceAll(",",", ")));
  if (!popup) {
    add(card,"p",item.detector.replaceAll(",",", "));
    add(card,"small",item.latency_ms.toFixed(1)+" ms · "+label(item.health)+" · Redaction "+
      label(item.verification || "not recorded")+(item.enforcement==="intercepted"?" · Final receipt pending":""));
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
  metric(node,"Native host",r?.registrations?.join(" / ") || "Unverified",!r?.registrations?.length);
  const names:Record<string,string>={airlock:"Custom rules",gitleaks:"Gitleaks",presidio:"Presidio"};
  for (const [id,name] of Object.entries(names)) {
    const item=r?.engines?.find(e=>e.detector===id);
    const ok=item?.available && item.matched;
    metric(node,name,ok?"Passed · "+item.version:item?.result==="timeout"?"Timed out":"Unverified",!ok);
    if (id==="presidio") metric(node,"Local NLP",ok && item.model || "Unverified",!ok || !item?.model);
  }
  if (popup) {
    const matches=r?.engines?.filter(e=>e.matched && e.available).length || 0;
    byId("summary").textContent="Integration checks · "+matches+" of "+Object.keys(names).length+" detectors passed";
  }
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
      fixture?"Verified":"Pending manual verification";
    metric(node,"Clipboard · plain text",state);
    metric(node,"Rich editor · plain text",fixture && state==="Verified"?"Experimental":state);
    add(node,"p","Typing, rich formatting, uploads and send · Unsupported");
    add(node,"small",fixture?"2026-12-14 · evidence/phase2/browser.txt":"No verified date · MANUAL_VERIFICATION.md");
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
  if (onTarget && tab.id!==undefined) {
    const answer=await chrome.tabs.sendMessage(tab.id,{op:"coverage"},{frameId:0}).catch(()=>null);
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
    matrix(ready);
    if (!popup && r?.database) (byId("keep") as HTMLSelectElement).value=String(r.retention);
    if (popup && !onTarget) signal("Unavailable","This site has no AIRLOCK paste protection.","bad");
    else if (disabledHere) signal("Disabled","You paused checks on the selected website.");
    else if (!r || (popup && !connectedHere)) signal("Unavailable",!r?"No valid native response. Check installation.":"No verified listener on this tab.","bad");
    else if (!ready) signal("Degraded","Checks incomplete. Protected pastes stay stopped until a full scan succeeds.","bad");
    else signal("Ready",popup?"Listener connected. Plain text paste only.":"Scanner probe passed. Check the popup for each tab’s listener.","ok");
    if (op==="clear" || op==="retain") byId("feedback").textContent=r?.database?"History settings updated.":"Update failed.";
  } catch {
    health(null,false);
    matrix(false);
    signal("Unavailable","Extension communication failed. Reload the extension and site.","bad");
  } finally { busy=false; toggle.disabled=false; }
}
byId("version").textContent="v"+versionName;
byId("fixture").hidden=!CONFIG.test;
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
      if (!state?.result?.database || state.stats.degraded || disabledHere!==state.paused) {
        signal(state?.result?"Degraded":"Unavailable","Activity or scan state changed. Check again.","bad");
        health(null,!!state);
        matrix(false);
      }
    } finally { polling=false; }
  },1500);
}
void refresh();
