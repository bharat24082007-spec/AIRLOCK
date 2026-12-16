const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const outcomes = ["released","inserted","sanitized","cancelled","stale","insert_failed","warned","allowed_once"];
const bindings = new Map<string, {context:string, expires:number}>();
type Job = {op:string, id:string, [key:string]:unknown};
type Pending = {job:Pick<Job,"id"|"op">, done:(data:any)=>void, deadline:number};
const pending = new Map<string,Pending>();
let port:chrome.runtime.Port|undefined;
let idle:number|undefined;
const observed = new WeakSet<chrome.runtime.Port>();
const pauseKey = "paused@" + CONFIG.origin;

function authorized(sender: chrome.runtime.MessageSender) {
  return sender.id === chrome.runtime.id && sender.tab?.id !== undefined && sender.documentId &&
    sender.frameId === 0 && sender.origin === CONFIG.origin &&
    !!sender.url && new URL(sender.url).origin === CONFIG.origin;
}

// Revocation channel for a short-lived submission review. It never carries content.
chrome.runtime.onConnect.addListener(connection=>{
  if (connection.name==="gatekeeper") return serveGate(connection);
  if (connection.name!=="review" || !connection.sender || !authorized(connection.sender)) connection.disconnect();
});

function valid(msg: Job, sender:chrome.runtime.MessageSender) {
  if (typeof msg?.id !== "string" || !uuid.test(msg.id)) return false;
  const size = Object.keys(msg).length;
  const context = [sender.tab?.id, sender.frameId, sender.documentId, sender.origin].join("/");
  for (const [id,b] of bindings) if (b.expires < Date.now()) bindings.delete(id);
  if (msg.op === "finish") {
    if (size !== 3 || typeof msg.outcome !== "string" || !outcomes.includes(msg.outcome) ||
        bindings.get(msg.id)?.context !== context) return false;
    if (msg.outcome !== "warned") bindings.delete(msg.id);
    return true;
  }
  if (["submit","reject_submit"].includes(msg.op) && !CONFIG.test && CONFIG.origin!==CONFIG.sites.chatgpt) return false;
  if (bindings.has(msg.id) || bindings.size >= 128) return false;
  if (!(["reject","reject_submit"].includes(msg.op) && size === 2) && !(["scan","submit"].includes(msg.op) && size === 3 &&
    typeof msg.text === "string" && msg.text.length > 0 && msg.text.length <= 16384)) return false;
  bindings.set(msg.id,{context, expires:Date.now()+65000});
  return true;
}

// Only counters and timestamps survive worker sleep. Never keep payloads in browser storage.
let updates = Promise.resolve();
async function stats():Promise<SessionInfo> {
  const stored = (await chrome.storage.session.get("counters")).counters;
  return stored as SessionInfo ?? {scans:0, failed:0, stopped:0};
}
function update(edit:(s:SessionInfo)=>void) {
  updates = updates.then(async () => {
    const s = await stats();
    edit(s);
    await chrome.storage.session.set({counters:s});
  }).catch(()=>{});
}
function reset(connection:chrome.runtime.Port, failed=true) {
  if (port !== connection) return;
  port = undefined;
  clearTimeout(idle);
  if (failed) update(s=>{s.disconnected=true;});
  for (const item of pending.values()) {
    clearTimeout(item.deadline);
    item.done(null);
  }
  pending.clear();
  connection.disconnect();
}

function acceptable(job:Pending["job"], reply:any) {
  if (!reply || typeof reply!=="object" || Array.isArray(reply) || reply.id !== job.id) return false;
  if (job.op === "link_probe" || job.op === "link_confirm") {
    if (reply.version !== chrome.runtime.getManifest().version_name) return false;
    return job.op === "link_probe"
      ? reply.status === "link_challenge" && Object.keys(reply).length === 4 &&
        typeof reply.challenge === "string" && /^[a-f0-9]{32}$/.test(reply.challenge)
      : reply.status === "link_verified" && Object.keys(reply).length === 3;
  }
  if (job.op === "finish") return reply.status === "ack";
  if (["reject","reject_submit"].includes(job.op)) return reply.status === "error";
  if (!["scan","submit"].includes(job.op)) return reply.status === "report" && typeof reply.database === "boolean" &&
    reply.version === chrome.runtime.getManifest().version_name;
  if (["error","unable_to_verify"].includes(reply.status)) return true;
  if (typeof reply.explanation !== "string" || !reply.explanation || reply.explanation.length > 300) return false;
  if (reply.health !== "ok" || reply.policy !== String(reply.status).toUpperCase()) return false;
  if (reply.status === "allow") return Object.keys(reply).length===5;
  return ["block","warn","sanitize"].includes(reply.status) && Array.isArray(reply.categories) && reply.categories.length>0 && reply.categories.length<=64 &&
    reply.categories.every((c:unknown)=>typeof c==="string" && /^[a-z_]{1,48}$/.test(c)) &&
    Array.isArray(reply.sources) && reply.sources.length>0 && reply.sources.length<=12 && reply.sources.every((s:unknown)=>typeof s==="string" && /^[\w./-]{1,128}$/.test(s)) &&
    (reply.verified === false && reply.replacement === null ||
     reply.verified === true && typeof reply.replacement === "string" && reply.replacement.length <= 16384);
}
function connect() {
  const connection = chrome.runtime.connectNative(CONFIG.host);
  connection.onDisconnect.addListener(()=>{
    void chrome.runtime.lastError;
    reset(connection);
  });
  connection.onMessage.addListener(packet=>{
    if (connection !== port) return;
    if (packet?.v !== 2 || Object.keys(packet).length!==3 || typeof packet.request!=="string" || !uuid.test(packet.request))
      return reset(connection);
    const item = pending.get(packet.request);
    if (!item) return; // A stale or repeated reply cannot consume another job.
    pending.delete(packet.request);
    clearTimeout(item.deadline);
    const valid = acceptable(item.job, packet.body);
    item.done(valid ? packet.body : null);
    if (!pending.size) {
      idle = self.setTimeout(()=>reset(connection,false),45000);
      if (valid && !observed.has(connection)) {
        observed.add(connection);
        void observe(connection);
      }
    }
  });
  return connection;
}
async function observe(connection:chrome.runtime.Port) {
  const agent = globalThis.navigator as (Navigator & {userAgentData?: {brands: readonly {brand:string}[]}})|undefined;
  const brands = agent?.userAgentData?.brands.map(item=>item.brand) ?? [];
  const browser = brands.includes("Microsoft Edge") ? "Edge" : brands.includes("Google Chrome") ? "Chrome" :
    brands.includes("Chromium") ? "Chromium" : null;
  if (!browser || port !== connection) return;
  const proof = await exchange({op:"link_probe",id:crypto.randomUUID(),browser}, connection);
  if (proof && port === connection)
    await exchange({op:"link_confirm",id:crypto.randomUUID(),browser,challenge:proof.challenge}, connection);
}
function exchange(job:Job, observation?:chrome.runtime.Port):Promise<any> {
  if (observation && observation !== port) return Promise.resolve(null);
  if (pending.size >= 8) return Promise.resolve(null);
  return new Promise(resolve=>{
    clearTimeout(idle);
    const request = crypto.randomUUID();
    const channel = port ??= connect();
    const deadline = self.setTimeout(()=>{
      if (!observation) return reset(channel);
      pending.delete(request);
      resolve(null);
      if (!pending.size && port === channel) idle = self.setTimeout(()=>reset(channel,false),45000);
    },observation ? 2000 : 28000);
    pending.set(request,{job:{id:job.id,op:job.op},done:resolve,deadline});
    try { channel.postMessage({v:2,request,body:{...job,origin:CONFIG.origin}}); }
    catch { reset(channel); }
  }).catch(()=>null);
}

// Armed by the extension's activity page. Never persist editor text, even for a mismatch.
let trial:{tab:number; step:string; expires:number; id?:string}|undefined;
const samples:Record<string,string>={safe:"AIRLOCK local draft check",block:"my password is LabNeverLive!7",
  redact:"my password is LabNeverLive!7",manual:"my password is LabNeverLive!7"};
let checking:Promise<ReportView|null>|undefined;
async function check() {
  if (checking) return checking;
  checking = exchange({op:"check",id:crypto.randomUUID()}).finally(()=>{checking=undefined;});
  const info = await checking;
  update(s=>{
    const ok = info?.passed && info.policy && info.database && info.registrations?.length;
    if (ok && (s.disconnected || s.degraded)) s.recovery=Date.now();
    s.disconnected=!info;
    s.degraded=!ok;
  });
  return info;
}
async function isPaused() {
  return (await chrome.storage.local.get(pauseKey))[pauseKey] === true;
}
async function route(msg:any, sender:chrome.runtime.MessageSender) {
  if (sender.id !== chrome.runtime.id || !msg || typeof msg !== "object") return null;
  if (msg.op==="gate-open") return gateOpen(sender);
  if (msg.op==="gate-bound") return gateBind(msg,sender);
  if (msg.op==="gate-commit") return gateCommit(msg,sender);
  if ([chrome.runtime.getURL("popup.html"),chrome.runtime.getURL("activity.html")].includes(sender.url || "")) {
    if (sender.url===chrome.runtime.getURL("activity.html")) {
      if (msg.op==="arm" && Number.isInteger(msg.tab) && msg.tab>=0 &&
          typeof msg.step==="string" && Object.hasOwn(samples,msg.step)) {
        trial={tab:msg.tab,step:msg.step,expires:Date.now()+120000};
        return true;
      }
      if (msg.op==="trial") return trial && trial.expires>Date.now()?trial:null;
      if (msg.op==="clear" || msg.op==="forget") trial=undefined;
      if (msg.op==="forget") return true;
    }
    if (msg.op==="pause" && Object.keys(msg).length===2 && typeof msg.value==="boolean") {
      await chrome.storage.local.set({[pauseKey]:msg.value});
      return true;
    }
    if (!["check","history","clear","retain","session"].includes(msg.op) || Object.keys(msg).length!==(msg.op==="retain"?2:1)) return null;
    const job:Job={op:msg.op,id:crypto.randomUUID()};
    if (msg.op==="retain") {
      if (![100,1000,10000].includes(msg.limit)) return null;
      job.limit=msg.limit;
    }
    const result = msg.op==="session" ? null : msg.op==="check" ? await check() : await exchange(job);
    await updates;
    return {result, stats:await stats(), paused:await isPaused()};
  }
  if (!authorized(sender)) return null;
  if (msg.op==="warm") {
    if (!await isPaused() && !port) await check();
    return true;
  }
  if (!valid(msg,sender)) return null;
  if (msg.op!=="finish" && await isPaused()) return null;
  if (trial && !trial.id && trial.expires>Date.now() && trial.tab===sender.tab?.id &&
      msg.op===(trial.step==="manual"?"submit":"scan") && msg.text===samples[trial.step]) trial.id=msg.id;
  const reply = await exchange(msg);
  if (["scan","submit"].includes(msg.op)) {
    const now = Date.now();
    update(s=>{
      s.scans++;
      if (reply?.health === "ok") {
        s.success=now;
        if (s.disconnected || s.degraded) s.recovery=now;
        s.disconnected=s.degraded=false;
      } else {
        s.failed++;
        s.failure=now;
        s.degraded=true;
      }
      if (reply?.status!=="allow") s.stopped++;
    });
  }
  return reply;
}
chrome.runtime.onMessage.addListener((msg,sender,respond)=>{
  void route(msg,sender).then(respond,()=>respond(null));
  return true;
});
