// Loaded before the listener. Discovery only reads structure and accessibility metadata.
type Adapter = {
  app:string; origin:string; selectors:string; scope:string;
  send:string; limit:string; evidence:string;
};
const adapterSpecs:Record<string,Adapter>={
  chatgpt:{app:"ChatGPT",origin:"https://chatgpt.com",
    selectors:'textarea#mobile-composer-prompt,textarea#prompt-textarea,div#prompt-textarea[contenteditable=true],div.ProseMirror[contenteditable=true][data-testid="composer-text-input"]',
    scope:'form,[data-type="unified-composer"],#thread-bottom-container',
    send:'button[data-testid="send-button"],button#composer-submit-button[aria-label*="send" i],button[aria-label="Send prompt" i],button[aria-label="Send message" i]',
    limit:"Single text composer only. Enter and Send require a matching form.",evidence:"LIVE_QUALIFICATION.md"},
  gemini:{app:"Gemini",origin:"https://gemini.google.com",
    selectors:'rich-textarea div.ql-editor[contenteditable=true],rich-textarea div[role=textbox][contenteditable=true],textarea[aria-label*="prompt" i]',
    scope:"rich-textarea,chat-window,input-area-v2",send:"",limit:"Paste only. Model state unverified.",evidence:"INTEGRATION_MATRIX.md"},
  claude:{app:"Claude",origin:"https://claude.ai",
    selectors:'div.ProseMirror[contenteditable=true][role=textbox],div[contenteditable=true][data-testid="chat-input"],textarea[data-testid="chat-input"]',
    scope:'[data-testid="chat-input"],[data-testid="chat-input-container"],form:has(button[aria-label*="send" i])',
    send:"",limit:"Paste only. A unique chat input is required.",evidence:"INTEGRATION_MATRIX.md"},
  gmail:{app:"Gmail",origin:"https://mail.google.com",
    selectors:'div[contenteditable=true][role=textbox][aria-label="Message Body" i],div[contenteditable=true][role=textbox][aria-label="Message text" i]',
    scope:'[role=dialog],form:has(input[name=subjectbox])',send:"",limit:"One English compose body. Draft autosave is outside protection.",evidence:"INTEGRATION_MATRIX.md"}
};
type MatchState={app:string; field:Field|null; form:HTMLFormElement|null; button:HTMLButtonElement|null;
  reason:string; count:number; fixture:boolean};
function selectedAdapter() {
  return CONFIG.test ? adapterSpecs.chatgpt : Object.values(adapterSpecs).find(a=>a.origin===location.origin);
}
function visible(e:HTMLElement) {
  return e.isConnected && !e.closest('[hidden],[inert],[aria-hidden=true]') && e.getClientRects().length>0 &&
    getComputedStyle(e).visibility==="visible";
}
function discover():MatchState {
  const spec=selectedAdapter();
  const fixture=CONFIG.test && !document.querySelector("form[data-airlock-lab]");
  const none:MatchState={app:CONFIG.test?"Controlled fixture":spec?.app||"Unknown",field:null,form:null,button:null,
    reason:"Editor unavailable",count:0,fixture};
  if (!spec || location.origin!==CONFIG.origin || self!==top) return none;
  const fields=Array.from(document.querySelectorAll(fixture?'textarea,input,div[contenteditable=true]':spec.selectors))
    .filter((el):el is Field=>supported(el) && visible(el) && (fixture || !!el.closest(spec.scope)));
  none.count=fields.length;
  if (!fields.length) return none;
  if (fields.length!==1 && !fixture) return {...none,reason:"More than one candidate editor"};
  const field=fields[0];
  const form=field.closest("form");
  const found={...none,field,form,reason:"Paste only"};
  if (fixture || !spec.send || !form) return found;
  const sends=Array.from(form.querySelectorAll<HTMLButtonElement>(spec.send)).filter(visible);
  if (sends.length!==1 || sends[0].form!==form || form.querySelector('[contenteditable=true] [contenteditable],input[type=password]'))
    return {...found,reason:"Send unavailable or ambiguous"};
  return {...found,button:sends[0],reason:"Experimental · Send click and plain Enter"};
}
function acceptsPaste(field:Field) {
  const result=discover();
  return result.fixture ? visible(field) : result.field===field;
}
let initCost=0;
function inspectAdapter() {
  const d=discover();
  return {app:d.app,initialized:!!selectedAdapter(),editor:!!d.field,count:d.count,
    submit:!!d.button,reason:d.reason,initMs:initCost,limit:CONFIG.test?"Loopback only":selectedAdapter()?.limit};
}
function initializeAdapter() {
  const started=performance.now();
  const watched=new WeakSet<HTMLFormElement>();
  let last="", scheduled=0;
  function update() {
    scheduled=0;
    const state=discover();
    if (state.form && selectedAdapter()?.send && !state.fixture && !watched.has(state.form)) {
      watched.add(state.form);
      state.form.addEventListener("keydown",guardEnter,{capture:true,passive:false});
    }
    const status=state.field ? state.button ? "both":"paste" : "none";
    if (!paused && !CONFIG.test && last && status!==last && (status==="none" || last==="both") && !panel) {
      notice("Coverage changed",status==="none"?"Editor unavailable. Check AIRLOCK before pasting.":
        "Send action unavailable. Only supported pastes can be checked.");
    }
    last=status;
  }
  const observer=new MutationObserver(()=>{
    if (!scheduled) scheduled=window.setTimeout(update,120);
  });
  observer.observe(document,{subtree:true,childList:true,attributes:true,
    attributeFilter:["aria-label","role","hidden","data-testid","id","contenteditable","class","aria-hidden"]});
  document.addEventListener("focusin",e=>{
    if (e.target instanceof HTMLElement && e.target.matches('textarea,[contenteditable=true],button')) update();
  },true);
  update();
  initCost=performance.now()-started;
}
