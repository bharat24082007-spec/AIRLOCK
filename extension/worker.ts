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

let pending = 0;
chrome.runtime.onMessage.addListener((msg, sender, respond) => {
  if (!authorized(sender) || !valid(msg) || pending >= 8) {
    respond(null);
    return false;
  }
  pending++;
  chrome.runtime.sendNativeMessage(CONFIG.host, {...msg, origin: CONFIG.origin})
    .then(respond, () => respond(null)).finally(() => { pending--; });
  return true;
});
