function authorized(sender: chrome.runtime.MessageSender): boolean {
  return sender.id === chrome.runtime.id && sender.tab?.id !== undefined &&
    sender.frameId === 0 && sender.origin === CONFIG.origin &&
    !!sender.url && new URL(sender.url).origin === CONFIG.origin;
}

function valid(msg: RequestBody & {id: string}): boolean {
  if (typeof msg?.id !== "string" || !/^[a-f0-9-]{36}$/.test(msg.id)) return false;
  const size = Object.keys(msg).length;
  if (msg.op === "scan") return size === 3 && typeof msg.text === "string" && msg.text.length <= 16384;
  if (msg.op === "reject") return size === 2;
  return msg.op === "finish" && size === 3 && typeof msg.outcome === "string" &&
    ["inserted","sanitized","cancelled","stale","insert_failed","warned"].includes(msg.outcome);
}

type Pending = {id: string, respond: (result: unknown) => void, deadline: number};
const pending: Pending[] = [];
let port: chrome.runtime.Port | undefined;
let idle: number | undefined;

function reset(connection: chrome.runtime.Port) {
  if (connection !== port) return;
  port = undefined;
  clearTimeout(idle);
  for (const item of pending.splice(0)) {
    clearTimeout(item.deadline);
    item.respond(null);
  }
  connection.disconnect();
}

function connect() {
  const connection = chrome.runtime.connectNative(CONFIG.host);
  connection.onDisconnect.addListener(() => {
    void chrome.runtime.lastError;
    reset(connection);
  });
  // Serial host and FIFO replies. Two different receipts can share the same event ID.
  connection.onMessage.addListener(reply => {
    if (connection !== port) return;
    const item = pending.shift();
    if (!item) return reset(connection);
    clearTimeout(item.deadline);
    item.respond(item.id === reply?.id ? reply : null);
    if (!pending.length) idle = self.setTimeout(() => reset(connection), 45000);
  });
  return connection;
}

chrome.runtime.onMessage.addListener((msg, sender, respond) => {
  if (!authorized(sender) || !valid(msg) || pending.length >= 8) {
    respond(null);
    return false;
  }
  clearTimeout(idle);
  const active = port ??= connect();
  const deadline = self.setTimeout(() => reset(active), 28000);
  pending.push({id:msg.id, respond, deadline});
  try {
    active.postMessage({...msg, origin: CONFIG.origin});
  } catch {
    reset(active);
  }
  return true;
});
