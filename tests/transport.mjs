// Inject transport events into the built worker in isolation. No browser or scanner claims here.
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
const origin='https://chatgpt.com';
const ext='chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/';
const packets=[];
let listener,receive,drop;
const data={};
const channel={postMessage:m=>packets.push(m),disconnect(){},
  onMessage:{addListener(fn){receive=fn;}},onDisconnect:{addListener(fn){drop=fn;}}};
const chrome={runtime:{id:'fixture',getURL:s=>ext+s,connectNative:()=>channel,onMessage:{addListener(fn){listener=fn;}}},
  storage:{local:{get:async()=>({})},session:{get:async()=>data,set:async obj=>Object.assign(data,obj)}}};
const env={chrome,crypto,URL,clearTimeout,self:{setTimeout}};
vm.runInNewContext(readFileSync('dist/worker.js','utf8'),env);
const sender={id:'fixture',origin,url:origin+'/',tab:{id:1},frameId:0,documentId:'original'};
const request=()=>({id:crypto.randomUUID(),op:'scan',text:'harmless'});
const send=(job,overrides={})=>new Promise(resolve=>listener(job,{...sender,...overrides},resolve));
for (const changed of [{id:'other'},{frameId:1},{origin:'null'},{url:'https://other.invalid/'},{documentId:''}])
  assert.equal(await send(request(),changed),null);
assert.equal(await send({op:'clear'}),null);
assert.equal(await send({...request(),extra:'no'}),null);
assert.equal(packets.length,0);
const a=request(),b=request();
const result=send(a),second=send(b);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
await tick();
assert.equal(packets.length,2);
const answer=p=>({v:2,request:p.request,body:{id:p.body.id,status:'allow',policy:'ALLOW',health:'ok'}});
receive(answer(packets[1]));
receive(answer(packets[1]));
assert.equal((await second).id,b.id);
receive(answer(packets[0]));
assert.equal((await result).id,a.id);
const receipt={id:a.id,op:'finish',outcome:'inserted'};
assert.equal(await send(receipt,{documentId:'other'}),null);
assert.equal(await send(receipt,{tab:{id:2}}),null);
const pending=Array.from({length:8},()=>send(request()));
await tick();
assert.equal(await send(request()),null);
assert.equal(packets.length,10);
receive({...answer(packets[2]),v:1});
assert((await Promise.all(pending)).every(r=>r===null));
const mismatch=send(request());
await tick();
receive({...answer(packets.at(-1)),body:answer(packets[0]).body});
assert.equal(await mismatch,null);
drop();
console.log('PASS isolated worker rejects unauthorized calls, wrong tab/document, queue overflow, wrong version and mismatched ID. Duplicate and reversed replies did not consume unrelated jobs.');
