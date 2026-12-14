declare const CONFIG: Readonly<{origin: string, host: string}>;
type Outcome = "inserted" | "sanitized" | "cancelled" | "stale" | "insert_failed" | "warned";
type RequestBody = {op: "scan", text: string} | {op: "reject"} | {op: "finish", outcome: Outcome};
type NativeReply = {status: "allow" | "error" | "ack", id: string} |
  {status: "block", id: string, categories: string[], replacement: string | null};
