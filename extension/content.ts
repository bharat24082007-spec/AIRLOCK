const LIMIT = 16384;
const DEADLINE = 30000;
const labels: Record<string, string> = {
  api_key: "API key", access_token: "access token", private_key: "private key",
  database: "database URI", password: "password", email: "email address",
  phone: "phone number", personal_id: "personal ID",
  pan: "PAN", aadhaar: "Aadhaar number", upi: "UPI address", ifsc: "IFSC",
  bank_account: "bank account", payment_card: "payment card", organization: "organization ID",
  college: "college ID", configuration: "configuration secret",
};

async function request(id: string, body: RequestBody): Promise<NativeReply | null> {
  let timer = 0;
  try {
    const reply = await Promise.race([
      chrome.runtime.sendMessage({...body, id}),
      new Promise<null>(resolve => { timer = window.setTimeout(() => resolve(null), DEADLINE); }),
    ]);
    return reply?.id === id ? reply as NativeReply : null;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

type Field = HTMLInputElement | HTMLTextAreaElement | HTMLDivElement;
function isRich(field:Field):field is HTMLDivElement {
  return !(field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement);
}
let paused = false;
const setting = "paused@" + CONFIG.origin;
function supported(element: Element | null): element is Field {
  if (!(element instanceof HTMLElement) || /\/(?:auth|login|signin|sign-in|register|password)(?:[/?#]|$)/i.test(location.pathname) ||
      element.closest('form,[role=form]')?.querySelector('input[type=password],[autocomplete*=one-time-code i],[autocomplete*=username i]') ||
      ((element instanceof HTMLInputElement || element instanceof HTMLTextAreaElement) &&
        element.form?.querySelector('input[type=password],[autocomplete*=one-time-code i]')) || element.matches(":disabled,[readonly],[aria-disabled=true]") ||
      element.closest('[autocomplete*="password" i],[autocomplete*="one-time-code" i],[autocomplete*="cc-" i],[autocomplete*="username" i]') ||
      /password|passcode|passphrase|pin\b|otp\b|card.?number|cvv|security.?code|one.?time.?code/i.test(
        [element.id, element.getAttribute("name"), element.getAttribute("aria-label"),
          element.getAttribute("placeholder")].join(" "))) return false;
  return (element instanceof HTMLInputElement && ["text","search"].includes(element.type)) ||
    element instanceof HTMLTextAreaElement ||
    (element instanceof HTMLDivElement && element.hasAttribute("contenteditable") && element.isContentEditable &&
      !element.parentElement?.isContentEditable);
}

// Hold selection coordinates only for this operation. Never re-target the current focus.
function snapshot(field: Field) {
  const url = location.href;
  const revision = window.navigation?.currentEntry?.id;
  let changed = false;
  const controls = new AbortController();
  const mark = () => { changed=true; };
  const monitor = new MutationObserver(mark);
  monitor.observe(field,{childList:true, characterData:true, subtree:true, attributes:true,
    attributeFilter:["disabled","readonly","type","contenteditable","name","autocomplete"]});
  field.addEventListener("blur",mark,{signal:controls.signal});
  field.addEventListener("input",mark,{signal:controls.signal});
  window.addEventListener("blur",mark,{signal:controls.signal});
  const release = () => { monitor.disconnect(); controls.abort(); };
  releaseSnapshot = release;
  const active = () => !paused && !changed && location.href === url &&
    window.navigation?.currentEntry?.id === revision && field.isConnected && document.hasFocus() && document.activeElement === field && supported(field) && acceptsPaste(field);
  if (isRich(field)) {
    const selection = window.getSelection();
    if (!selection || selection.rangeCount !== 1) return null;
    const {startContainer: a, endContainer: b, startOffset: i, endOffset: j} = selection.getRangeAt(0);
    if (!field.contains(a) || !field.contains(b)) return null;
    const original = field.textContent;
    return (text: string): Outcome => {
      if (!active() || selection.rangeCount !== 1 || field.textContent !== original) return "stale";
      const range = selection.getRangeAt(0);
      if (range.startContainer !== a || range.endContainer !== b ||
          range.startOffset !== i || range.endOffset !== j || !field.contains(a) || !field.contains(b)) return "stale";
      const prefix = document.createRange();
      prefix.selectNodeContents(field);
      prefix.setEnd(a, i);
      const suffix = document.createRange();
      suffix.selectNodeContents(field);
      suffix.setStart(b, j);
      const expected = prefix.toString() + text + suffix.toString();
      const node = document.createTextNode(text);
      range.deleteContents();
      range.insertNode(node);
      selection.collapse(node, text.length);
      field.dispatchEvent(new InputEvent("input", {bubbles: true, inputType: "insertText", data: text}));
      return document.activeElement === field && field.contains(node) && node.data === text &&
        field.textContent === expected && selection.isCollapsed && selection.anchorNode === node &&
        selection.anchorOffset === text.length ? "inserted" : "insert_failed";
    };
  }
  const {selectionStart: start, selectionEnd: end, value} = field;
  if (start === null || end === null) return null;
  return (text: string): Outcome => {
    if (!active() || field.value !== value || field.selectionStart !== start || field.selectionEnd !== end)
      return "stale";
    const expected = value.slice(0, start) + text + value.slice(end);
    if (field.maxLength >= 0 && expected.length > field.maxLength) return "insert_failed";
    field.setRangeText(text, start, end, "end");
    field.dispatchEvent(new InputEvent("input", {bubbles: true, inputType: "insertText", data: text}));
    return field.value === expected ? "inserted" : "insert_failed";
  };
}

let releaseSnapshot: (()=>void)|undefined;
let panel: HTMLElement | null = null;
let current = 0;
let cancelPending: (() => void) | null = null;

function dismiss() {
  panel?.remove();
  panel = null;
}

function notice(title: string, detail: string, cancel = dismiss, sanitize?: () => void, progress = false,
                review?:string, once?:()=>void, sharing=false) {
  dismiss();
  const box = document.createElement(progress ? "airlock-progress" : "airlock-warning");
  panel = box;
  const root = box.attachShadow({mode: "closed"});
  const style = document.createElement("style");
  style.textContent = [
    ":host{all:initial!important;position:fixed!important;right:20px!important;bottom:22px!important;",
    "z-index:2147483647!important;width:min(360px,90vw)!important;color-scheme:dark}",
    "section{max-height:75vh;overflow:auto;background:#10242a;color:#f5faf9;border:1px solid #507074;border-radius:16px;",
    "box-shadow:0 10px 32px #00131755;font:14px/1.45 system-ui;padding:18px 20px}",
    "strong{font-size:11px;letter-spacing:1.8px;color:#83dfca}h2{font-size:18px;margin:6px 0}",
    "p{color:#d1dede;margin:0 0 14px}button{font:600 13px system-ui;border:0;border-radius:8px;",
    "padding:9px 13px;margin:3px 8px 0 0;background:#28434a;color:white;cursor:pointer}",
    "button:first-of-type{background:#96e7d6;color:#0d3033}button:hover{filter:brightness(1.1)}",
  ].join("");
  const card = document.createElement("section");
  card.setAttribute("role", "alert");
  for (const [tag, text] of [["strong", "AIRLOCK"], ["h2", title], ["p", detail]]) {
    const el = document.createElement(tag);
    el.textContent = text;
    card.append(el);
  }
  function button(label: string, act: () => void) {
    const btn = document.createElement("button");
    btn.textContent = label;
    btn.addEventListener("mousedown", event => event.preventDefault());
    btn.addEventListener("click", event => { if (event.isTrusted && panel === box) act(); });
    card.append(btn);
    return btn;
  }
  if (review) {
    const findings = document.createElement("p");
    findings.hidden=true;
    findings.style.overflowWrap="anywhere";
    findings.textContent=review;
    card.append(findings);
    button("Review findings",()=>{
      findings.hidden=!findings.hidden;
      if (onceButton) onceButton.hidden=findings.hidden;
    });
    const onceButton = once ? button("Allow once",once) : null;
    if (onceButton) onceButton.hidden=true;
    card.append(document.createElement("br"));
  }
  if (sanitize) button("Insert redacted", sanitize);
  button(cancel === dismiss ? "Dismiss" : sharing ? "Cancel sharing" : "Cancel", cancel);
  root.append(style, card);
  document.documentElement.append(box);
}

async function receipt(id: string, outcome: Outcome, ticket: number) {
  const result = await request(id, {op: "finish", outcome});
  if (result?.status !== "ack" && ticket === current && !panel)
    notice("Event update failed", "Check the target field. AIRLOCK could not save the final result.");
}

async function protect(event: ClipboardEvent, field: Field) {
  cancelPending?.();
  releaseSnapshot?.();
  dismiss();
  const ticket = ++current;
  const id = crypto.randomUUID();
  const size = isRich(field) ? field.textContent.length : field.value.length;
  const insert = size <= 65536 ? snapshot(field) : null;
  const data = event.clipboardData;
  let text = insert && data && data.files.length === 0 ? data.getData("text/plain") : "";
  if (text.length > LIMIT) text = "";
  // Scan the representation the control can actually store.
  text = field instanceof HTMLInputElement ? text.replace(/[\r\n]/g, "") : text.replace(/\r\n?/g, "\n");
  const valid = !!insert && text.length > 0 && text.length <= LIMIT;
  let cancelled = false;
  const waiting = window.setTimeout(() => {
    if (ticket !== current) return;
    notice("Checking paste locally", "The field will stay unchanged until the checks finish.", () => {
      cancelled = true;
      releaseSnapshot?.();
      current++;
      dismiss();
    }, undefined, true);
  }, 300);
  const reply = await request(id, valid ? {op: "scan", text} : {op: "reject"});
  clearTimeout(waiting);
  if (ticket !== current) {
    if (reply && ["allow","block","warn","sanitize"].includes(reply.status))
      void receipt(id, cancelled ? "cancelled" : "stale", ticket);
    return;
  }
  dismiss();
  function commit(value: string, redacted: boolean, once=false) {
    releaseSnapshot?.();
    let outcome: Outcome = "insert_failed";
    try {
      if (insert) outcome = insert(value);
    } catch { /* No fallback to a browser paste. */ }
    if (outcome !== "inserted")
      notice("Paste stopped", "The field, selection or page changed, or the edit could not be confirmed. Check the field before retrying.");
    void receipt(id, outcome === "inserted" ? redacted ? "sanitized" : once ? "allowed_once" : outcome : outcome, ticket);
  }
  if (valid && reply?.status === "allow" && reply.health === "ok") {
    commit(text, false);
    return;
  }
  if (reply?.status !== "warn") text = "";
  if (valid && (reply?.status === "block" || reply?.status === "warn" || reply?.status === "sanitize") && Array.isArray(reply.categories) &&
      reply.categories.length && reply.categories.every(key => Object.hasOwn(labels, key))) {
    const replacement = reply.replacement;
    const redactable = reply.verified === true && typeof replacement === "string" && replacement.length > 0 && replacement.length <= LIMIT;
    const summary = reply.categories.map(key => labels[key]).join(", ");
    const help = !redactable ? "Edit the source and try again." :
      replacement === "[REDACTED]" ? "Redaction replaces the entire paste with [REDACTED]." :
        "Selected spans checked. Other secrets may remain. The site sees edits immediately.";
    const finish = (use: boolean, once=false) => {
      if (ticket !== current || !cancelPending) return;
      clearTimeout(timer);
      cancelPending = null;
      dismiss();
      if (once && reply.status === "warn") commit(text, false, true);
      else if (use && redactable) commit(replacement, true);
      else { releaseSnapshot?.(); void receipt(id, "cancelled", ticket); }
      text="";
    };
    cancelPending = () => finish(false);
    const timer = window.setTimeout(cancelPending, 30000);
    const title = reply.status === "warn" ? "Review before pasting" :
      reply.status === "sanitize" ? "Redaction required" : "Paste blocked";
    notice(title, reply.status.toUpperCase()+" · "+location.origin+" · Scan complete. Possible "+summary+
      ". "+reply.explanation+" "+help, cancelPending,
      redactable ? () => finish(true) : undefined, false,
      "Cancel if unsure. Only detected values were checked. [hidden] · " + reply.sources.join(", ") + (reply.status === "warn" ?
        ". Allow once shares the original text with this site." : ". Original paste unavailable."),
      reply.status === "warn" ? () => finish(false,true) : undefined);
    void receipt(id, "warned", ticket);
    return;
  }
  releaseSnapshot?.();
  const timedOut = reply?.status === "unable_to_verify" && reply.health === "timeout";
  notice("Paste stopped", !valid ? "Unsupported paste. Use plain text up to 16 KiB and try again." :
    timedOut ? "A local detector timed out. Nothing was inserted. Retry the paste." :
    "Protection could not complete. Check the local scanner and the 16 KiB limit, then retry.");
  if (reply?.status === "error" || reply?.status === "unable_to_verify") void receipt(id, "warned", ticket);
}

if (location.origin === CONFIG.origin && self === top) {
  function invalidate() {
    stopSharing("stale");
    cancelPending?.();
    releaseSnapshot?.();
    current++;
    dismiss();
  }
  function applySetting(value:unknown) {
    paused = value === true;
    if (paused) invalidate();
    else void chrome.runtime.sendMessage({op:"warm"}).catch(()=>{});
  }
  void chrome.storage.local.get(setting).then(data=>applySetting(data[setting])).catch(()=>{});
  chrome.storage.onChanged.addListener((changes,area)=>{
    if (area==="local" && changes[setting]) applySetting(changes[setting].newValue);
  });
  chrome.runtime.onMessage.addListener((msg,sender,respond)=>{
    if (sender.id===chrome.runtime.id && msg?.op==="coverage")
      respond({origin:location.origin, paused, version:chrome.runtime.getManifest().version_name, ...inspectAdapter()});
  });
  window.addEventListener("paste", event => {
    if (paused || !event.isTrusted || !event.cancelable || event.defaultPrevented) return;
    const field = document.activeElement;
    if (!supported(field) || !acceptsPaste(field) || !event.composedPath().includes(field)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    stopSharing("stale");
    void protect(event, field).catch(() => notice("Paste stopped", "Protection could not complete. Check the extension."));
  }, {capture: true, passive: false});
  window.addEventListener("pagehide", invalidate);

}
