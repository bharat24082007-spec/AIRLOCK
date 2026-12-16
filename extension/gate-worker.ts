// Loaded by the existing classic worker. One memory-only picker session at a time.
type GateTicket = {token:string; tab:number; document?:string; url:string; expires:number; picker?:number;
  connected?:boolean; handoff?:boolean; committed?:boolean};
let uploadTicket:GateTicket|undefined;
const gatePage = () => chrome.runtime.getURL("gatekeeper.html");

async function gateOpen(sender:chrome.runtime.MessageSender) {
  if (sender.id!==chrome.runtime.id || !["popup.html","activity.html"].some(p=>chrome.runtime.getURL(p)===sender.url)) return null;
  if (uploadTicket && uploadTicket.expires>Date.now()) return null;
  const [tab] = await chrome.tabs.query({active:true,currentWindow:true});
  if (tab?.id===undefined || await isPaused()) return null;
  if (uploadTicket && uploadTicket.expires>Date.now()) return null;
  const entry:GateTicket={token:crypto.randomUUID().replaceAll("-",""),tab:tab.id,url:"",expires:Date.now()+300000};
  uploadTicket=entry;
  try { await chrome.tabs.sendMessage(tab.id,{op:"gate-bind",token:entry.token},{frameId:0}); } catch {}
  if (uploadTicket!==entry) return null;
  if (!entry.document) {uploadTicket=undefined; return null;}
  const picker=await chrome.tabs.create({url:gatePage()+"#"+entry.token});
  if(uploadTicket===entry) uploadTicket.picker=picker.id;
  return true;
}
function gateBind(msg:unknown,sender:chrome.runtime.MessageSender) {
  if (typeof msg!=="object" || !msg || !("token" in msg) || !authorized(sender) ||
      CONFIG.test && (!("compatible" in msg) || msg.compatible!==true) ||
      !uploadTicket || msg.token!==uploadTicket.token || sender.tab?.id!==uploadTicket.tab ||
      uploadTicket.expires<Date.now() || uploadTicket.document) return null;
  uploadTicket.document=sender.documentId;
  uploadTicket.url=sender.url!;
  return true;
}

async function gateCommit(msg:unknown,sender:chrome.runtime.MessageSender) {
  const ticket=uploadTicket;
  if (!CONFIG.test || !ticket?.handoff || ticket.committed || Date.now()>ticket.expires || !authorized(sender) ||
      sender.tab?.id!==ticket.tab || sender.documentId!==ticket.document || sender.url!==ticket.url ||
      typeof msg!=="object" || !msg || !("token" in msg) || msg.token!==ticket.token) return false;
  if(await isPaused() || ticket!==uploadTicket || ticket.committed || Date.now()>=ticket.expires) return false;
  ticket.committed=true;
  return true;
}

function serveGate(connection:chrome.runtime.Port) {
  const candidate=uploadTicket;
  const sender=connection.sender;
  if (!candidate || candidate.connected || Date.now()>=candidate.expires || sender?.id!==chrome.runtime.id || sender.url!==gatePage()+"#"+candidate.token ||
      sender.tab?.id===undefined || candidate.picker!==undefined && candidate.picker!==sender.tab.id) return connection.disconnect();
  const ticket:GateTicket=candidate;
  ticket.connected=true;
  ticket.picker=sender.tab.id;
  const native=chrome.runtime.connectNative(CONFIG.files);
  let outstanding:{id:string, op:string, deadline:number, grant?:unknown}|undefined;
  let released=false;
  let stopped=false;
  let approval:unknown;
  let consumed=false;
  let terminal:number|undefined;
  const lifetime=self.setTimeout(stop,Math.max(0,ticket.expires-Date.now()));
  function stop() {
    if(stopped)return;
    stopped=true;
    chrome.tabs.onRemoved.removeListener(retire);
    chrome.tabs.onUpdated.removeListener(changed);
    clearTimeout(lifetime);
    clearTimeout(outstanding?.deadline);
    clearTimeout(terminal);
    outstanding=undefined;
    approval=undefined;
    if(uploadTicket===ticket) uploadTicket=undefined;
    native.disconnect();
    connection.disconnect();
  }
  async function current() {
    if(ticket!==uploadTicket || ticket.expires<Date.now() || await isPaused()) return false;
    const href=await chrome.tabs.sendMessage(ticket.tab,{op:"gate-where",token:ticket.token},
      {documentId:ticket.document}).catch(()=>null);
    return ticket===uploadTicket && Date.now()<ticket.expires && ticket.url===href;
  }
  chrome.tabs.onRemoved.addListener(retire);
  chrome.tabs.onUpdated.addListener(changed);
  function retire(tab:number) {if (tab===ticket?.tab || tab===ticket?.picker) stop();}
  function changed(tab:number, info:{status?:string;url?:string}) {
    if (tab===ticket?.tab && (info.status==="loading" || info.url && info.url!==ticket.url)) stop();
  }
  connection.onDisconnect.addListener(()=>{
    chrome.tabs.onRemoved.removeListener(retire);
    chrome.tabs.onUpdated.removeListener(changed);
    stop();
  });
  native.onDisconnect.addListener(()=>{
    void chrome.runtime.lastError;
    if (terminal===undefined) stop();
  });
  native.onMessage.addListener(reply=>{
    const item=outstanding;
    if(!item || reply?.v!==3 || reply.request!==item.id || typeof reply.ok!=="boolean" ||
       !reply.result || typeof reply.result!=="object") return stop();
    clearTimeout(item.deadline);
    outstanding=undefined;
    if(item.op==="open" && reply.ok && (reply.result.origin!==CONFIG.origin ||
        reply.result.version!==chrome.runtime.getManifest().version_name)) return stop();
    if(item.op==="consume" && reply.ok) consumed=true;
    if(item.op==="approve" && reply.ok && reply.result.approved===true) approval=item.grant;
    if(item.op==="released") {
      clearTimeout(lifetime);
      terminal=self.setTimeout(stop,5000);
    }
    connection.postMessage(reply);
  });
  let busy=false;
  connection.onMessage.addListener(async message=>{
    if (terminal!==undefined || busy || outstanding || !message || !/^[a-f0-9]{32}$/.test(message.request)) return stop();
    busy=true;
    try {
      if(!await current() || stopped) return stop();
      if (message.op==="release") {
        if(!CONFIG.test || !ticket.document || !consumed || !Array.isArray(approval) || released || !Array.isArray(message.files)) return stop();
        const approved=approval;
        const picks=message.files as {name:string;data:string;sha:string;size:number}[];
        if (picks.length!==approved.length || picks.some((f,i)=>typeof f.name!=="string" || f.name.length>255 ||
            typeof f.data!=="string" || !Number.isInteger(f.size) || f.size<=0 || f.size>(4<<20) ||
            f.data.length!==4*Math.ceil(f.size/3) || f.sha!==approved[i].sha)) return stop();
        if(picks.reduce((n,f)=>n+f.size,0)>(8<<20)) return stop();
        released=true;
        ticket.handoff=true;
        approval=undefined;
        const result=await chrome.tabs.sendMessage(ticket.tab,{op:"gate-release",token:ticket.token,files:picks,
          url:ticket.url},{documentId:ticket.document}).catch(()=>null);
        if(result!==true || ticket!==uploadTicket || !ticket.committed) return stop();
        outstanding={id:message.request,op:"released",deadline:self.setTimeout(stop,5000)};
        native.postMessage({v:3,request:message.request,body:{op:"released",operation:ticket.token}});
        return;
      }
      if(!message.body || typeof message.body.op!=="string" || message.body.op==="released" ||
          approval!==undefined && !["cancel","consume"].includes(message.body.op)) return stop();
      const op=message.body.op;
      outstanding={id:message.request,op,deadline:self.setTimeout(stop,op==="sanitize"?115000:op==="inspect"?65000:6000),
        grant:op==="approve"?message.body.selection:undefined};
      native.postMessage({v:3,request:message.request,body:{...message.body,operation:ticket.token}});
    } catch {stop();}
    finally {busy=false;}
  });
  connection.postMessage({ready:true,origin:CONFIG.origin,attach:CONFIG.test});
}
