(() => {
  type Span = readonly [number, number];
  type Hit = {start: number; end: number; category: string; confidence: number;
    severity: string; incomplete: boolean; sources: string[]};
  type Reply = {status: string; version?: string; candidate?: string; review?: string;
    output?: string; findings?: Hit[]; matches?: [number, number, number][];
    receipt?: {version: string; policy: string; selected_ranges: number;
      additional_findings: number; verification: string}};
  type Review = {id: string; output: string; source: string; candidate: string;
    phase: "candidate" | "verified" | "approved"; others: number};
  type Payload = {op: string; [key: string]: unknown};

  function node<T extends HTMLElement>(id: string): T {
    const found = document.getElementById(id);
    if (!found) throw new Error("Missing composer control");
    return found as T;
  }
  let draft = node<HTMLTextAreaElement>("draft");
  const candidate = node<HTMLTextAreaElement>("candidate");
  let value = node<HTMLTextAreaElement>("target");
  const ack = node<HTMLInputElement>("ack");
  const buttons = [...document.querySelectorAll<HTMLButtonElement>("main button")];
  const status = node("status");
  const encoder = new TextEncoder();
  let port: chrome.runtime.Port | undefined;
  let pending: {id: string; resolve: (reply: Reply | null) => void; timer: number} | undefined;
  let opened = false;
  let revision = 0;
  let busy = false;
  let clearPending = false;
  let handingOff = false;
  let closed = false;
  let review: Review | undefined;
  let targets: string[] = [];
  let selected: Span[] = [];
  let found: [number, number, number][] = [];

  function say(message: string) { status.textContent = message; }

  function resetPort() {
    const previous = port;
    port = undefined;
    opened = false;
    previous?.disconnect();
    if (pending) {
      clearTimeout(pending.timer);
      pending.resolve(null);
      pending = undefined;
    }
  }

  function connect() {
    const channel = chrome.runtime.connectNative(CONFIG.host);
    channel.onMessage.addListener((response: {v: number; request: string; body: Reply}) => {
      if (port !== channel || !pending) return;
      if (response?.v !== 4 || response.request !== pending.id || typeof response.body?.status !== "string") {
        resetPort();
        return;
      }
      const current = pending;
      pending = undefined;
      clearTimeout(current.timer);
      current.resolve(response.body);
    });
    channel.onDisconnect.addListener(() => {
      void chrome.runtime.lastError;
      if (port === channel) {
        resetPort();
        forgetReview();
        paint();
        if (!closed) say("Local host disconnected. Verify again after reconnecting.");
      }
    });
    return channel;
  }

  async function exchange(body: Payload): Promise<Reply | null> {
    if (closed || pending) return null;
    try {
      const channel = port ??= connect();
      const id = crypto.randomUUID();
      return await new Promise<Reply | null>(resolve => {
        pending = {id, resolve, timer: window.setTimeout(resetPort, 28000)};
        try { channel.postMessage({v: 4, request: id, body}); }
        catch { resetPort(); }
      });
    } catch {
      resetPort();
      return null;
    }
  }

  async function request(body: Payload): Promise<Reply | null> {
    if (!opened) {
      const hello = await exchange({op: "open"});
      if (hello?.status !== "opened" || hello.version !== chrome.runtime.getManifest().version_name) {
        resetPort();
        return null;
      }
      opened = true;
    }
    return body.op === "open" ? {status: "opened"} : exchange(body);
  }

  const errors: Record<string, string> = {
    unavailable: "Local scanner or activity history unavailable. No output approved.",
    unsupported: "This input or edit is outside the supported limits.",
    scan_incomplete: "A required detector did not complete. No output approved.",
    mandatory_target_remains: "A mandatory value remains in the candidate. Review all occurrences, including Unicode equivalents.",
    overlapping_ranges: "Selected ranges overlap. Remove one or explicitly select their combined range.",
    invalid_ranges: "The selected ranges are invalid.",
    too_many_matches: "More than 256 occurrences. Split the draft.",
    policy_changed: "The scanner policy changed. Start a new review.",
    stale: "This review expired or changed. Create a fresh preview.",
    verification_failed: "The selected edits or output failed verification.",
    additional_findings: "Review and acknowledge the additional automatic findings."
  };

  function exactKeys(object: unknown, fields: string[]): boolean {
    return !!object && typeof object === "object" && !Array.isArray(object) &&
      Object.keys(object).length === fields.length && fields.every(k => Object.hasOwn(object,k));
  }

  function checkedFindings(hits: Hit[] | undefined, text: string): Hit[] {
    const length = [...text].length;
    if (!Array.isArray(hits) || hits.length > 256 || hits.some(h =>
      !exactKeys(h, ["start","end","category","confidence","severity","incomplete","sources"]) ||
      !Number.isInteger(h.start) || !Number.isInteger(h.end) || h.start < 0 || h.start >= h.end || h.end > length ||
      typeof h.confidence !== "number" || !Number.isFinite(h.confidence) || h.confidence < 0 || h.confidence > 1 ||
      typeof h.category !== "string" || !/^[a-z_]{1,48}$/.test(h.category) ||
      !["low","medium","high","critical"].includes(h.severity) || typeof h.incomplete !== "boolean" ||
      !Array.isArray(h.sources) || !h.sources.length || h.sources.length > 8 ||
      h.sources.some((s: unknown) => typeof s !== "string" || !/^[\w./-]{1,128}$/.test(s)))) throw new Error();
    return hits;
  }

  async function run(body: Payload, receive: (reply: Reply) => Promise<void> | void) {
    if (busy || closed) return;
    const epoch = revision;
    busy = true;
    paint();
    try {
      const reply = await request(body);
      if (closed || revision !== epoch) return;
      if (!reply || Object.hasOwn(errors, reply.status)) {
        forgetReview();
        say(reply ? errors[reply.status] : errors.unavailable);
      } else {
        await receive(reply);
      }
    } catch {
      forgetReview();
      resetPort();
      say(errors.unavailable);
    } finally {
      busy = false;
      paint();
      if (clearPending && !closed) {
        clearPending = false;
        void run({op:"clear"}, () => say("Draft cleared."));
      }
    }
  }

  function forgetReview() {
    review = undefined;
    candidate.value = "";
    ack.checked = false;
    node("remaining").replaceChildren();
  }

  function invalidate() {
    revision++;
    if (busy || review) resetPort();
    forgetReview();
  }

  function paint() {
    for (const b of buttons) b.disabled = busy;
    for (const b of document.querySelectorAll<HTMLButtonElement>("li button")) b.disabled = busy;
    draft.readOnly = handingOff;
    node<HTMLButtonElement>("clear").disabled = handingOff;
    node<HTMLButtonElement>("discard").disabled = handingOff;
    node<HTMLButtonElement>("preview").disabled = busy || !selected.length || !!value.value;
    node<HTMLButtonElement>("verify").disabled = busy || review?.phase !== "candidate";
    node<HTMLButtonElement>("approve").disabled = busy || review?.phase !== "verified" || (!!review.others && !ack.checked);
    for (const id of ["copy", "save", "receipt"])
      node<HTMLButtonElement>(id).disabled = busy || !!value.value || review?.phase !== "approved";
    node("ack-label").hidden = review?.phase !== "verified" || review.others === 0;
  }

  function control(id: string, action: () => void) {
    node<HTMLButtonElement>(id).addEventListener("click", event => {
      if (event.isTrusted && !closed) action();
    });
  }

  function entry(list: string, text: string, button?: string, action?: () => void) {
    const li = document.createElement("li");
    li.textContent = text;
    if (button && action) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = button;
      b.addEventListener("click", e => { if (e.isTrusted && !busy && !closed) action(); });
      li.append(b);
    }
    node(list).append(li);
  }

  function renderSelections() {
    for (const id of ["targets", "selected", "occurrences"]) node(id).replaceChildren();
    targets.forEach((_, i) => entry("targets", "Value " + (i+1), "Remove requirement", () => {
      invalidate();
      targets.splice(i,1);
      found = [];
      void run({op:"designation"}, () => say("Requirement removed. Review any selected ranges."));
      renderSelections();
    }));
    selected.forEach(([a,b], i) => entry("selected", "Characters " + a + "–" + b, "Remove range", () => {
      invalidate();
      selected.splice(i,1);
      renderSelections();
      void run({op:"selection"}, () => say("Range removed."));
    }));
    for (const [a,b,i] of found)
      entry("occurrences", "Value " + (i+1) + " at " + a + "–" + b, "Select occurrence", () => addRanges([[a,b]]));
    paint();
  }

  function selection(): Span | undefined {
    const start = draft.selectionStart, end = draft.selectionEnd;
    if (start === end) return;
    const boundaries = new Set<number>([0]);
    let units = 0;
    for (const ch of draft.value) { units += ch.length; boundaries.add(units); }
    if (!boundaries.has(start) || !boundaries.has(end)) return;
    return [[...draft.value.slice(0,start)].length, [...draft.value.slice(0,end)].length];
  }

  function textOK() {
    const raw = draft.value;
    if (!raw || raw.includes("\0") || encoder.encode(raw).length > 16384 ||
        /[\uD800-\uDFFF]/u.test(raw)) {
      say("Enter a supported draft of at most 16 KiB.");
      return false;
    }
    return true;
  }

  function addRanges(spans: Span[]) {
    if (!spans.length || !textOK()) return;
    const list = [...selected];
    for (const span of spans) if (!list.some(([a,b]) => a===span[0] && b===span[1])) list.push(span);
    list.sort((a,b) => a[0]-b[0] || a[1]-b[1]);
    if (list.length > 256 || list.some((span,i) => i > 0 && list[i-1][1] > span[0])) {
      say(errors.overlapping_ranges);
      return;
    }
    invalidate();
    selected = list;
    renderSelections();
    void run({op:"selection"}, () => say("Selected ranges updated."));
  }

  function designate(raw: string, clearField = false) {
    if (!raw || encoder.encode(raw).length > 512 || raw.includes("\0") ||
        /[\uD800-\uDFFF]/u.test(raw) || (targets.length >= 24 && !targets.includes(raw))) {
      say("Supply a value of 1 to 512 UTF-8 bytes. Up to 24 values are supported.");
      return;
    }
    if (clearField) value.value = "";
    invalidate();
    if (!targets.includes(raw)) targets.push(raw);
    found = [];
    renderSelections();
    void run({op:"designation"}, () => say("The value is required. Find its exact occurrences to select edits."));
  }

  function showFindings(id: string, hits: Hit[], selectable: boolean) {
    node(id).replaceChildren();
    for (const h of hits) {
      const basis = h.confidence >= .85 ? "higher confidence" : h.confidence >= .55 ? "medium confidence" : "lower confidence";
      entry(id, h.category + " · " + h.severity + " · " + basis + (h.incomplete ? " · incomplete span" : "") +
        " · " + h.start + "–" + h.end + " · " + h.sources.join(", "),
        selectable ? "Select finding" : undefined, () => addRanges([[h.start,h.end]]));
    }
  }

  function draftEdited() {
    invalidate();
    selected = [];
    found = [];
    node("findings").replaceChildren();
    renderSelections();
    say("Draft edited. Review any confidential requirements.");
  }
  function targetEdited() {
    invalidate();
    paint();
    say(value.value ? "Add or clear the new confidential value before previewing." : "Uncommitted value cleared.");
  }
  function guardClipboard(editor: HTMLTextAreaElement) {
    for (const name of ["copy","cut","dragstart","drop"])
      editor.addEventListener(name, event => event.preventDefault());
  }
  function bindEditor(editor: HTMLTextAreaElement, limit: number, edited: () => void) {
    guardClipboard(editor);
    editor.addEventListener("input", edited);
    editor.addEventListener("paste", event => {
      const pasted = event.clipboardData?.getData("text/plain") ?? "";
      if (pasted.length > limit || encoder.encode(editor.value.slice(0, editor.selectionStart) +
          pasted + editor.value.slice(editor.selectionEnd)).length > limit) {
        event.preventDefault();
        say("Paste exceeds this field’s UTF-8 limit.");
      }
    });
  }
  ack.addEventListener("change", paint);
  control("mark", () => {
    const span = selection();
    if (span) addRanges([span]);
    else say("Select a complete text range in the draft.");
  });
  control("designate", () => {
    const span = selection();
    if (span) designate([...draft.value].slice(...span).join(""));
    else say("Select a value in the draft.");
  });
  control("add-target", () => designate(value.value, true));
  control("matches", () => {
    if (!textOK()) return;
    invalidate();
    void run({op:"matches", text:draft.value, targets}, reply => {
      const chars = [...draft.value];
      if (!exactKeys(reply,["status","matches"]) || reply.status !== "ok" || !Array.isArray(reply.matches) ||
          reply.matches.length > 256 || reply.matches.some(row => !Array.isArray(row) || row.length !== 3 ||
            row.some(x => !Number.isInteger(x)) || row[0] < 0 || row[0] >= row[1] || row[1] > chars.length ||
            row[2] < 0 || row[2] >= targets.length || chars.slice(row[0],row[1]).join("") !== targets[row[2]]))
        throw new Error();
      found = reply.matches;
      renderSelections();
      say(found.length + " exact occurrences.");
    });
  });
  control("select-all", () => addRanges(found.map(([a,b]) => [a,b])));
  control("scan", () => {
    if (!textOK()) return;
    invalidate();
    node("findings").replaceChildren();
    say("Running all three local detectors.");
    void run({op:"scan", text:draft.value}, reply => {
      if (!exactKeys(reply,["status","findings"]) || reply.status !== "complete") throw new Error();
      const hits = checkedFindings(reply.findings, draft.value);
      showFindings("findings", hits, true);
      say("All three detectors completed. " + hits.length + " automatic findings.");
    });
  });
  control("preview", () => {
    if (value.value || !textOK()) return;
    const source = draft.value;
    invalidate();
    void run({op:"preview", text:source, targets, ranges:selected}, reply => {
      if (!exactKeys(reply,["status","review","output","candidate"]) || reply.status !== "candidate" ||
          typeof reply.review !== "string" || !/^[a-f0-9-]{36}$/.test(reply.review) ||
          typeof reply.output !== "string" || !/^[a-f0-9]{64}$/.test(reply.output) ||
          typeof reply.candidate !== "string" || !reply.candidate || encoder.encode(reply.candidate).length > 16384)
        throw new Error();
      review = {id:reply.review, output:reply.output, source, candidate:reply.candidate, phase:"candidate", others:0};
      candidate.value = review.candidate;
      say("Candidate ready. Compare with the draft and verify the selected removals.");
    });
  });

  function transition(op: "verify" | "approve") {
    const r = review;
    if (!r || draft.value !== r.source || candidate.value !== r.candidate) return;
    const body = {op, review:r.id, output:r.output};
    if (op === "verify") {
      say("Checking selected removals and rescanning the candidate.");
      void run(body, reply => {
        if (!exactKeys(reply,["status","findings"]) || reply.status !== "verified") throw new Error();
        const hits = checkedFindings(reply.findings, r.candidate);
        r.phase = "verified";
        r.others = hits.length;
        showFindings("remaining", hits, false);
        say(hits.length ? "Selected removals verified. Additional automatic findings remain." :
          "Selected removals verified. All three detectors completed. Review before approval.");
      });
    } else {
      void run({...body, acknowledge:ack.checked}, reply => {
        if (!exactKeys(reply,["status"]) || reply.status !== "approved") throw new Error();
        r.phase = "approved";
        say("Approved for one handoff. Choose Copy, Save or verification receipt.");
      });
    }
  }
  control("verify", () => transition("verify"));
  control("approve", () => transition("approve"));

  function save(bytes: string, name: string, type: string) {
    const url = URL.createObjectURL(new Blob([bytes], {type}));
    try {
      const link = document.createElement("a");
      link.href = url;
      link.download = name;
      link.click();
    } finally {
      window.setTimeout(() => URL.revokeObjectURL(url), 1500);
    }
  }

  for (const method of ["copy","save","receipt"] as const) control(method, () => {
    const r = review;
    if (r?.phase !== "approved" || value.value || draft.value !== r.source || candidate.value !== r.candidate) return;
    handingOff = true;
    const epoch = revision;
    void run({op:"release", review:r.id, output:r.output, method}, async reply => {
      const details = reply.receipt;
      if (!exactKeys(reply,["status","output","receipt"]) || reply.status !== "authorized" || reply.output !== r.output ||
          !details || !exactKeys(details,["version","policy","selected_ranges","additional_findings","verification"]) ||
          details.version !== chrome.runtime.getManifest().version_name || details.policy !== "vault-1" ||
          details.selected_ranges !== selected.length || details.additional_findings !== r.others ||
          details.verification !== "selected_only") throw new Error();
      const hash = await crypto.subtle.digest("SHA-256", encoder.encode(r.candidate));
      const hex = [...new Uint8Array(hash)].map(x => x.toString(16).padStart(2,"0")).join("");
      if (closed || !handingOff || !port || review !== r || revision !== epoch || value.value ||
          draft.value !== r.source || candidate.value !== r.candidate || r.output !== hex) {
        resetPort();
        forgetReview();
        say("The reviewed output changed. No handoff occurred.");
        return;
      }
      let success = false;
      try {
        if (method === "copy") await navigator.clipboard.writeText(r.candidate);
        if (method === "save") save(r.candidate, "AIRLOCK-reviewed.txt", "text/plain;charset=utf-8");
        if (method === "receipt") save(JSON.stringify(details, null, 2) + "\n", "AIRLOCK-verification.json", "application/json");
        success = true;
      } catch { /* Fixed failure message and audit status only. */ }
      forgetReview();
      const receipt = await request({op:"result", method, success});
      say((success ? method === "copy" ? "Reviewed text copied." : "Browser save requested."
        : "Handoff failed. A new approval is required.") + (receipt?.status === "ok" ? "" : " Activity receipt unavailable."));
    }).finally(() => { handingOff = false; paint(); });
  });

  control("discard", () => {
    invalidate();
    void run({op:"cancel"}, () => say("Review discarded. The draft remains editable."));
  });
  function erase() {
    // Replace undo stacks as well as visible values. Keep labels and focus order.
    const nextDraft = draft.cloneNode(false) as HTMLTextAreaElement;
    const nextValue = value.cloneNode(false) as HTMLTextAreaElement;
    nextDraft.value = "";
    nextValue.value = "";
    draft.replaceWith(nextDraft);
    value.replaceWith(nextValue);
    draft = nextDraft;
    value = nextValue;
    bindEditor(draft, 16384, draftEdited);
    bindEditor(value, 512, targetEdited);
    targets = [];
    selected = [];
    found = [];
    node("findings").replaceChildren();
    renderSelections();
  }
  control("clear", () => {
    invalidate();
    erase();
    if (busy) { clearPending = true; say("Draft cleared. Pending work was cancelled."); return; }
    void run({op:"clear"}, () => say("Draft cleared."));
  });
  window.addEventListener("pagehide", () => {
    closed = true;
    invalidate();
    resetPort();
    erase();
  });
  guardClipboard(candidate);
  erase();
  void run({op:"open"}, () => say("Local composer ready."));
})();
