import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { setTimeout as wait } from 'node:timers/promises';

export async function exercise({context,page,folder,origin,url,posts,controlled,register,stop}) {
  const dbFile=join(folder,'events.sqlite');
  function rows() {
    const db=new DatabaseSync(dbFile,{readOnly:true,timeout:500});
    try{return db.prepare('SELECT * FROM events ORDER BY rowid').all();}
    finally{db.close();}
  }
  async function until(fn) {
    const start=performance.now();
    while(!await fn()) {assert(performance.now()-start<20000,'Condition timed out');await wait(20);}
  }
  await context.grantPermissions(['clipboard-write'],{origin});
  await page.goto(url);
  const worker=context.serviceWorkers().find(w=>w.url().includes('nbdhakpclohjibjoenceeobmlnocbhap')) ?? await context.waitForEvent('serviceworker');
  const ext=new URL('activity.html',worker.url()).href;
  const admin=await context.newPage();
  await admin.goto(ext);
  await admin.getByText('Ready',{exact:true}).waitFor({timeout:25000});
  await page.bringToFront();
  const coverage=()=>worker.evaluate(async()=>{
    const [t]=await chrome.tabs.query({active:true,currentWindow:true});
    return chrome.tabs.sendMessage(t.id,{op:'coverage'},{frameId:0});
  });
  const d=await coverage();
  assert(d.editor && d.submit);
  console.log('PASS form discovery',JSON.stringify(d));
  const base=rows().length;
  const field=page.locator('#mobile-composer-prompt'),send=page.locator('button'),warn=page.locator('airlock-warning');
  const submissions=()=>posts.filter(p=>p.kind==='submit');
  const choose=async(x=65)=>{
    await warn.waitFor();
    const b=await warn.boundingBox();
    await page.mouse.click(b.x+x,b.y+b.height-36);
    await warn.waitFor({state:'detached'});
  };
  const paste=async text=>{
    await field.focus();
    await page.evaluate(t=>navigator.clipboard.writeText(t),text);
    await page.keyboard.press('Control+v');
  };
  const state=()=>page.evaluate(()=>window.state);
  const key=()=>field.press('Enter');
  const dispatch=async(mode,n)=>{
    const go=mode==='key'?key:()=>send.click();
    await go();
    await warn.waitFor({timeout:15000});
    assert.equal(submissions().length,n);
    await wait(520);
    await go();
    await until(()=>submissions().length===n+1);
    await warn.waitFor({state:'detached'});
  };
  const secret='my password is LocalDraft!405';
  await paste('my password is LoopbackOnly!897');
  await choose(208);
  assert.equal(await field.inputValue(),'');
  assert.equal((await state()).pastes,0);
  assert.equal(posts.length,0);
  await paste('hello 🌿\nनमस्ते');
  await until(async()=>await field.inputValue()==='hello 🌿\nनमस्ते');
  await field.evaluate(e=>e.setSelectionRange(0,5));
  await paste('test');
  await until(async()=>await field.inputValue()==='test 🌿\nनमस्ते');
  await field.fill('');
  await field.pressSequentially(secret);
  await key();await warn.waitFor();
  assert.equal((await state()).entered,0);
  assert.equal(await field.inputValue(),secret);
  await until(()=>posts.some(p=>p.kind==='autosave' && p.value===secret));
  await choose(212);
  assert.equal(submissions().length,0);
  console.log('PASS blocked paste absent from field, capture listener and autosave. Unicode selection replacement passed.');
  console.log('EXPOSURE typed draft reached autosave BEFORE shield. Enter did not reach the submit handler.');
  await send.dblclick();
  await warn.waitFor();
  assert.equal((await state()).clicks,0);
  await choose(78);
  assert.equal(await field.inputValue(),'my password is [REDACTED]');
  await until(()=>rows().at(-1).enforcement==='sanitized');
  assert.equal(rows().length,base+5);
  await dispatch('click',0);
  assert.equal(submissions()[0].value,'my password is [REDACTED]');
  await field.fill('a safe draft');
  await dispatch('key',1);
  assert.equal(submissions()[1].value,'a safe draft');
  console.log('PASS double-click deduplicated, redaction stayed local until explicit retry, approved click and Enter each submitted once');
  await field.fill('safe before modification');
  await key();await warn.waitFor();
  await field.fill(secret);
  await key();await warn.waitFor();
  await until(()=>rows().at(-1).decision==='block');
  await choose(215);
  assert.equal(submissions().length,2);
  await page.evaluate(()=>document.querySelector('form').requestSubmit());
  await choose();
  assert.equal(submissions().length,2);
  console.log('PASS modified draft rescanned, direct requestSubmit held');
  for(const kind of ['edit','focus','replacement','route','button']) {
    const count=rows().length;
    await field.fill('long draft '.repeat(1250));
    await key();
    await page.evaluate(k=>{
      const el=document.querySelector('textarea');
      if(k==='edit') el.value='other';
      if(k==='focus') document.querySelector('#unrelated').focus();
      if(k==='replacement') el.replaceWith(el.cloneNode(true));
      if(k==='route') history.pushState({},'',location.pathname+'#changed');
      if(k==='button') document.querySelector('button').replaceWith(document.querySelector('button').cloneNode(true));
    },kind);
    await until(()=>rows().length===count+1 && rows().at(-1).enforcement==='stale');
    assert.equal(await warn.count(),0);
  }
  assert.equal(submissions().length,2);
  await send.evaluate(el=>el.removeAttribute('data-testid'));
  assert(!(await coverage()).submit && (await coverage()).editor);
  await field.evaluate(el=>el.removeAttribute('id'));
  assert(!(await coverage()).editor);
  await page.reload();
  assert((await coverage()).submit);
  console.log('PASS five stale checks, Send removal, editor mismatch and reload recovery');
  await field.fill('safe recovery');
  register('unregister');stop();await wait(500);
  await key();await choose();
  assert.equal(submissions().length,2);
  register('install');
  const recovery=performance.now();
  await dispatch('key',2);
  assert.equal(submissions()[2].value,'safe recovery');
  console.log('PASS scanner absent held, fresh approved retry including 520 ms confirmation delay',Math.round(performance.now()-recovery),'ms');
  await field.fill('order #8123456791');
  await key();await warn.waitFor();
  let box=await warn.boundingBox();
  await page.mouse.click(box.x+70,box.y+box.height-78);
  box=await warn.boundingBox();
  await page.mouse.click(box.x+195,box.y+box.height-78);
  await wait(600);
  assert.equal(submissions().length,3);
  await key();
  await until(()=>submissions().length===4 && rows().at(-1).enforcement==='allowed_once');
  assert(submissions()[3].value==='order #8123456791');
  console.log('PASS WARN-only override after review and explicit matching gesture');
  await field.fill('x'.repeat(16385));
  await key();await choose();
  await until(()=>rows().at(-1).health==='unsupported');
  assert.equal(submissions().length,4);
  console.log('PASS oversized submission held and recorded as unsupported');
  if(controlled) {
    await admin.bringToFront();
    const opened=context.waitForEvent('page');
    admin.on("pageerror",e=>console.log("Activity script",e.name,e.message.slice(0,100)));
    await admin.locator('#open').click();
    const linked=await opened;
    await linked.goto(url);
    await admin.bringToFront();
    await admin.locator('#check').click();
    await wait(1800);
    console.log("Assistant",(await admin.locator('#inspector').innerText()).replaceAll('\n',' '));
    await admin.locator('#arm').click({timeout:12000});
    await linked.bringToFront();
    await linked.locator('textarea').focus();
    await linked.evaluate(()=>navigator.clipboard.writeText('AIRLOCK local draft check'));
    await linked.keyboard.press('Control+v');
    await linked.waitForFunction(()=>!!document.querySelector('textarea').value);
    await admin.bringToFront();
    await admin.locator('#trial').getByText(/Matched local event/).waitFor({timeout:10000});
    const download=admin.waitForEvent('download');
    await admin.locator('#export').click();
    const report=JSON.parse(readFileSync(await (await download).path(),'utf8'));
    assert.equal(report.observations.length,1);
    assert.equal(report.observations[0].visual,'pending');
    assert(!JSON.stringify(report).includes('draft check'));
    console.log('PASS linked-tab assistant matched exact sample and UUID, export excludes sample and leaves visual check pending');
    await linked.close();await page.bringToFront();
    const measure=async (text,n,decision)=>{
      const samples=[],first=rows().length;
      await field.fill(text);
      for(let i=0;i<n;i++) {
        const start=performance.now();
        await key();await warn.waitFor({state:'attached'});
        samples.push(Math.round(performance.now()-start));
        await choose(decision==='allow'?60:219);
      }
      await until(()=>rows().at(-1).enforcement==='cancelled');
      const items=rows().slice(first);
      assert.equal(items.length,n);
      assert(items.every(e=>e.action==='submit' && e.decision===decision && e.enforcement==='cancelled'));
      const stats=values=>[.5,.95,.99].map(p=>values.sort((a,b)=>a-b)[Math.ceil(p*n)-1]);
      console.log('Submit',decision,text.length,n,'ms P50/P95/P99 gesture to notice',stats(samples),'native',stats(items.map(e=>e.latency_ms)));
    };
    await measure('Please help shorten this sentence.',100,'allow');
    await measure(secret,100,'block');
    await measure('Long prompt. '.repeat(1200),20,'allow');
    // Stop just the extension worker from its own disposable profile's manager.
    const manager=await context.newPage();
    await manager.goto('chrome://serviceworker-internals/');
    await manager.getByText(/nbdhakpclohjibjoenceeobmlnocbhap/).first().waitFor({timeout:5000});
    const button=manager.getByRole('button',{name:'Stop',exact:true});
    assert.equal(await button.count(),1);
    await page.bringToFront();
    await field.fill('worker restart check');
    await key();await warn.waitFor();
    await worker.evaluate(()=>{globalThis.reviewMarker=true;});
    await button.evaluate(b=>b.click());
    await warn.waitFor({state:'detached',timeout:7000});
    await wait(750);
    await key();await warn.waitFor({timeout:20000});
    const next=context.serviceWorkers().find(w=>w.url()===worker.url());
    assert(await next.evaluate(()=>!globalThis.reviewMarker));
    assert.equal(submissions().length,4);
    await choose();
    await until(()=>rows().at(-1).enforcement==='cancelled');
    console.log('PASS worker stopped during authorization, no release on next gesture, new worker scanned again');
  }
  const all=rows().slice(base);
  assert.equal(all.length,new Set(all.map(r=>r.id)).size);
  assert.equal(submissions().length,4);
  const bytes=readFileSync(dbFile);
  for(const term of ['LoopbackOnly','LocalDraft','safe recovery','AIRLOCK local draft check']){
    assert(!bytes.includes(term));
    if(term!=='safe recovery')assert(!JSON.stringify(submissions()).includes(term));
  }
  assert(!JSON.stringify(posts).includes('LoopbackOnly'));
  console.log('PASS',all.length,'unique new events,',submissions().length,'approved POSTs,',posts.filter(p=>p.kind==='autosave').length,
    'autosaves, no blocked paste marker at any receiver, no blocked draft in submission POSTs, no checked values in SQLite');
}
