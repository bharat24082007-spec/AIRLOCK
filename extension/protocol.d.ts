declare const CONFIG: Readonly<{origin: string, host: string, sites: Record<string,string>, test: boolean}>;
type Outcome = "inserted" | "sanitized" | "cancelled" | "stale" | "insert_failed" | "warned" | "allowed_once";
type RequestBody = {op: "scan", text: string} | {op: "reject"} | {op: "finish", outcome: Outcome};
type NativeReply = {status: "allow" | "error" | "ack" | "unable_to_verify", id: string, health?: string} |
  {status: "block" | "sanitize" | "warn", id: string, explanation: string, categories: string[], sources: string[], replacement: string | null, verified: boolean};
type EngineView = {detector: string, version:string, result:string, available:boolean, model?:string, matched:boolean};
type EventView = {timestamp:string, origin:string, category:string, detector:string, action:string, decision:string,
  enforcement:string, latency_ms:number, verification:string|null, health:string};
type ReportView = {status:"report", database:boolean, events?: EventView[], total:number, retention:number,
  engines?:EngineView[], passed?:boolean, policy?:boolean, registrations?:string[], version:string};
type SessionInfo = {success?:number, failure?:number, recovery?:number, scans:number, failed:number,
  stopped:number, disconnected?:boolean, degraded?:boolean};
