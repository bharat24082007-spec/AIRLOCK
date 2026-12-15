// A second, matching trusted gesture may pass through. Never replay a click or submit a form.
type Gesture="click"|"enter";
type Share={id:string; ticket:number; matches:(d:MatchState)=>boolean; gesture:Gesture;
  after:number; expires:number; override:boolean; dispose:()=>void; timer:number; pending:boolean; ended?:Outcome};
let sharing:Share|null=null;
let through:Share|null=null;
function endShare(s:Share,outcome:Outcome) {
  if (sharing!==s) return;
  s.ended=outcome;
  sharing=null;
  clearTimeout(s.timer);
  s.dispose();
  dismiss();
  if (!s.pending) void receipt(s.id,outcome,s.ticket);
}
function stopSharing(outcome:Outcome) {
  if (sharing) endShare(sharing,outcome);
  through=null;
}
function editorBody(field:Field):string|null {
  if (!isRich(field)) return field.value;
  // Only simple paragraph editors. No partial scan of attachments, chips, lists or embedded controls.
  if (field.querySelector(":not(p,br),[hidden],[aria-hidden=true]") || field.textContent.length>LIMIT) return null;
  return field.innerText.replace(/\r\n?/g,"\n");
}
function pauseGesture(event:Event) {
  event.preventDefault();
  event.stopImmediatePropagation();
}
async function examine(d:MatchState,gesture:Gesture) {
  const field=d.field!, button=d.button!, form=d.form!;
  cancelPending?.();
  releaseSnapshot?.();
  dismiss();
  const ticket=++current, id=crypto.randomUUID();
  const url=location.href, entry=window.navigation?.currentEntry?.id;
  const original=editorBody(field);
  const valid=!!original?.trim() && original.length<=LIMIT;
  const focus=document.activeElement;
  const abort=new AbortController();
  const channel=chrome.runtime.connect({name:"review"});
  const matches=(other:MatchState)=>ticket===current && !paused && document.hasFocus() &&
    !!chrome.runtime?.id && location.href===url && window.navigation?.currentEntry?.id===entry &&
    other.field===field && other.form===form && other.button===button &&
    !button.disabled && button.getAttribute("aria-disabled")!=="true" &&
    (document.activeElement===focus || document.activeElement===panel) && editorBody(field)===original;
  const mutation=new MutationObserver(()=>endShare(s,"stale"));
  const s:Share={ticket,id,gesture,matches,after:Infinity,expires:0,pending:true,timer:0,
    override:false,dispose:()=>{mutation.disconnect();abort.abort();channel.disconnect();}};
  sharing=s;
  const stale=()=>endShare(s,"stale");
  channel.onDisconnect.addListener(()=>{void chrome.runtime.lastError; stale();});
  mutation.observe(field,{childList:true,characterData:true,subtree:true});
  field.addEventListener("input",stale,{signal:abort.signal});
  window.addEventListener("blur",stale,{signal:abort.signal});
  document.addEventListener("focusin",e=>{
    if (e.target!==focus && e.target!==panel) stale();
  },{signal:abort.signal,capture:true});
  window.navigation?.addEventListener("currententrychange",stale,{signal:abort.signal});
  function cancel() {
    endShare(s,"cancelled");
    if (field.isConnected && discover().field===field) field.focus({preventScroll:true});
  }
  s.timer=window.setTimeout(()=>{
    if(sharing===s) notice("Checking draft locally","Sending is paused.",cancel,undefined,true,undefined,undefined,true);
  },300);
  const reply=await request(id,valid ? {op:"submit",text:original!}:{op:"reject_submit"});
  s.pending=false;
  clearTimeout(s.timer);
  if (sharing!==s) {
    if (reply && ["allow","block","warn","sanitize"].includes(reply.status)) void receipt(id,s.ended||"stale",ticket);
    return;
  }
  if (!matches(discover())) { stale(); return; }
  function permit(override:boolean) {
    if (sharing!==s || !matches(discover())) { stale(); return; }
    clearTimeout(s.timer);
    s.override=override;
    s.after=performance.now()+450;
    s.expires=s.after+10000;
    s.timer=window.setTimeout(cancel,10450);
    notice(override?"Original approved once":"Draft checked",
      (override?"WARNING · The original includes a possible sensitive value. ":"ALLOW · All checks complete. ")+
      "Nothing sent. "+(gesture==="enter"?"Press Enter again":"Click Send again")+" within 10 seconds to share this unchanged draft.",
      cancel,undefined,false,undefined,undefined,true);
  }
  if (valid && reply?.status==="allow" && reply.health==="ok") { permit(false); return; }
  if (!valid || !reply || !(reply.status==="block" || reply.status==="warn" || reply.status==="sanitize")) {
    s.dispose();
    sharing=null;
    notice("Sharing stopped",valid?"Checks incomplete. Check AIRLOCK and retry.":"Unsupported editor content or size. Review locally.");
    if(reply) void receipt(id,"warned",ticket);
    return;
  }
  const replacement=reply.verified && reply.replacement;
  function redact() {
    if (!replacement || sharing!==s || !matches(discover())) { stale(); return; }
    s.dispose();
    let success=false;
    try {
      if (isRich(field)) field.replaceChildren(document.createTextNode(replacement));
      else {
        if (field.maxLength>=0 && replacement.length>field.maxLength) throw Error();
        field.setRangeText(replacement,0,field.value.length,"end");
      }
      field.dispatchEvent(new InputEvent("input",{bubbles:true,inputType:"insertReplacementText",data:replacement}));
      success=field.isConnected && discover().field===field && editorBody(field)===replacement;
    } catch { /* The draft may have been rerendered. Never send automatically. */ }
    endShare(s,success?"sanitized":"insert_failed");
    if (success) field.focus({preventScroll:true});
    else notice("Review draft","Redacted text could not be confirmed. Nothing sent.");
  }
  s.timer=window.setTimeout(cancel,30000);
  notice(reply.status==="warn"?"Review before sharing":"Sharing blocked",
    reply.status.toUpperCase()+" · "+location.origin+" · Complete · "+reply.categories.map(k=>labels[k]||"sensitive data").join(", ")+
    ". "+reply.explanation+" Send paused. "+(replacement?"Only selected spans checked. Secrets may remain. ":"No replacement approved. ")+
    "The site may autosave edits.",
    cancel,replacement?redact:undefined,false,"Cancel or redact · [hidden] · "+reply.sources.join(", "),
    reply.status==="warn"?()=>permit(true):undefined,true);
  void receipt(id,"warned",ticket);
}
function gate(event:MouseEvent|KeyboardEvent,d:MatchState,gesture:Gesture) {
  if (!event.cancelable || event.defaultPrevented || paused) return;
  const s=sharing;
  if (event.isTrusted && s && s.gesture===gesture && s.matches(d)) {
    if (!(event instanceof MouseEvent && event.detail>1) && performance.now()>=s.after && performance.now()<=s.expires) {
      endShare(s,s.override?"allowed_once":"released");
      through=s;
      window.setTimeout(()=>{if (through===s) through=null;},0);
      return;
    }
    pauseGesture(event);
    return;
  }
  pauseGesture(event);
  if (!event.isTrusted) return;
  stopSharing("stale");
  void examine(d,gesture).catch(()=>{
    stopSharing("stale");
    notice("Sharing stopped","Cannot verify the editor. Review your draft.");
  });
}
function guardEnter(event:KeyboardEvent) {
  if (paused || event.key!=="Enter" || event.isComposing || event.shiftKey || event.ctrlKey ||
      event.altKey || event.metaKey) return;
  const d=discover();
  if (!d.button || d.form!==event.currentTarget || d.field!==event.target) return;
  if (event.repeat) { pauseGesture(event);return; }
  gate(event,d,"enter");
}
if (location.origin===CONFIG.origin && self===top) {
  window.addEventListener("click",event=>{
    if (paused || !(event.target instanceof Element) || !event.target.closest("button")) return;
    const d=discover();
    if (d.button && event.composedPath().includes(d.button)) gate(event,d,"click");
  },{capture:true,passive:false});
  window.addEventListener("submit",event=>{
    if (paused || !event.cancelable) return;
    const d=discover();
    if (!d.button || d.form!==event.target) return;
    const release=through;
    through=null;
    if (release && event.isTrusted && release.matches(d) && (!event.submitter || event.submitter===d.button)) return;
    pauseGesture(event);
    if (!sharing) notice("Sharing stopped","Unsupported form submission. Use the checked Send control.");
  },{capture:true,passive:false});
  initializeAdapter();
}
