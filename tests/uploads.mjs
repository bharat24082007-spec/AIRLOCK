import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {join} from 'node:path';
import {setTimeout as wait} from 'node:timers/promises';
import {digest,fixtureMarker} from './upload-receiver.mjs';

const base='chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/';
const input='input[data-airlock-receiver]';
const text=(name,body)=>({name,mimeType:"text/plain",buffer:Buffer.from(body)});
async function until(predicate,limit=45000) {
  const end=Date.now()+limit;
  while(Date.now()<end) {
    if (await predicate()) return;
    await wait(70);
  }
  throw Error('Timed out awaiting controlled outcome');
}
export async function exerciseUploads({context,page,origin,path,records,folder,browser,stopScanner,selectNative}) {
  const url=origin+path;
  const panel=await context.newPage();
  await panel.goto(base+"activity.html");
  const counts={inspected:0,blocked:0,released:0,cancelled:0,sanitized:0,baseline:0};
  const timings=[];
  const stages=[];
  async function open(){
    await page.bringToFront();
    await page.goto(url);
    const popup=context.waitForEvent('page',{timeout:10000}).catch(()=>null);
    assert.equal(await panel.evaluate(()=>chrome.runtime.sendMessage({op:"gate-open"})),true);
    const gate=await popup;
    assert(gate,"Protected picker did not open");
    await gate.locator('#gate-state').filter({hasText:'Ready'}).waitFor({timeout:20000});
    return gate;
  }
  async function select(gate,files) {
    const start=performance.now();
    const chooser=gate.waitForEvent('filechooser');
    await gate.locator('#source-files').click();
    await (await chooser).setFiles(files);
    await gate.locator('#gate-state').filter({hasText:'Waiting for decision'}).waitFor({timeout:80000});
    assert.equal(await gate.locator('#gate-files article').count(),files.length);
    counts.inspected+=files.length;
    const rows=await gate.locator('#gate-files pre').allTextContents();
    for(const value of rows) {
      const item=Object.fromEntries([...value.matchAll(/^(policy|native_transfer|snapshot|parse|detection) · ([0-9.]+) ms$/gm)].map(m=>[m[1],Number(m[2])]));
      if(Object.keys(item).length) stages.push(item);
    }
    timings.push({n:files.length,bytes:files.reduce((sum,f)=>sum+f.buffer.length,0),ms:Math.round(performance.now()-start)});
  }
  async function release(gate,cards,expected) {
    const before=records.length;
    let start;
    let stage="selection_control";
    try {
      for(const card of cards) {
        const include=gate.locator('#gate-files article').nth(card).getByLabel(/Include this/);
        await include.waitFor({state:"attached",timeout:2000});
        assert(await include.isEnabled(),"expected_approval_ineligible");
        await include.check();
      }
      stage="approval_control";
      await gate.locator('#confirmed').check();
      start=Date.now();
      await gate.locator('#gate-approve').click();
      stage="release_receipt";
      await gate.locator('#gate-state').filter({hasText:'Released to the controlled page'}).waitFor({timeout:15000});
      stage="receiver_delivery";
      await until(()=>records.length>before);
    } catch (error) {
      const rows=await gate.locator('#gate-files article summary').allTextContents().catch(()=>[]);
      const outcomes=rows.map(row=>row.split(' · ').slice(1).filter(field=>/^[a-z0-9_]{1,32}$/i.test(field)));
      const proof=await gate.locator('#gate-files article pre').allTextContents().catch(()=>[]);
      const coverage=proof.map(row=>[...row.matchAll(/^Coverage · ([a-z_]{1,40})$/gm)].map(match=>match[1]));
      console.log("PENDING controlled release",JSON.stringify({
        browser, stage, reviewed:cards, inspected:counts.inspected, previouslyConfirmedFiles:counts.released,
        newReceiverRequests:records.length-before, outcomes, coverage,
      }));
      throw error;
    }
    assert.equal(records.length,before+1);
    assert.equal(records.at(-1).when>=start,true);
    assert.deepEqual(records.at(-1).files.map(f=>f.sha),expected);
    assert(records.at(-1).files.every(f=>!f.marked));
    counts.released+=expected.length;
    const measure=Date.now()-start;
    await wait(150);
    assert.equal(records.length,before+1);
    assert(await gate.locator('#gate-approve').isDisabled());
    return measure;
  }
  if(selectNative) {
    const file=text("AIRLOCK generated selection.txt","Public sample for the Windows picker");
    writeFileSync(join(folder,file.name),file.buffer,{flag:"wx"});
    const nativeGate=await open();
    await nativeGate.locator("#source-files").click();
    selectNative();
    await nativeGate.locator("#gate-state").filter({hasText:"Waiting for decision"}).waitFor({timeout:30000});
    assert((await nativeGate.locator("article").innerText()).includes(file.name));
    assert.equal(records.length,0);
    const sourcePath=join(folder,file.name);
    assert.equal(digest(readFileSync(sourcePath)),digest(file.buffer));
    writeFileSync(sourcePath,"External lab edit after the approved snapshot was inspected.");
    await release(nativeGate,[0],[digest(file.buffer)]);
    assert.equal(readFileSync(sourcePath,"utf8"),"External lab edit after the approved snapshot was inspected.");
    await nativeGate.close();
    console.log("PASS native Windows file selection, scan, approval and exact receiver hash");
  }
  const initialRequests=records.length;
  const marker=text('control.txt',fixtureMarker+" immediate upload control");
  await page.goto(url);
  await page.locator(input).setInputFiles(marker);
  await until(()=>records.length===initialRequests+1);
  await page.locator("form input").setInputFiles(marker);
  await page.getByText("Submit fixture").click();
  await until(()=>records.length===initialRequests+2);
  for(const type of ["drop","paste"]){
    await page.evaluate(([text,type])=>{
      const data=new DataTransfer();
      data.items.add(new File([text],"fixture.txt"));
      data.items.add("synthetic accompanying text","text/plain");
      const event=type==="drop"?new DragEvent("drop",{dataTransfer:data,bubbles:true,cancelable:true}):
        new ClipboardEvent("paste",{clipboardData:data,bubbles:true,cancelable:true});
      document.getElementById("drop").dispatchEvent(event);
    },[fixtureMarker,type]);
    await until(()=>records.some(r=>r.path===(type==="paste"?"clipboard":type)));
  }
  assert(records.slice(initialRequests,initialRequests+4).every(r=>r.files.length===1 && r.files[0].marked));
  counts.baseline=4;
  const positive=records.length;
  if(process.argv.includes('--changed-source')) {
    const original=text('local-snapshot.txt','Public report staged for browser sharing');
    const file=join(folder,original.name);
    writeFileSync(file,original.buffer,{flag:'wx'});
    const snapshot=await open();
    const chooser=snapshot.waitForEvent('filechooser');
    await snapshot.locator('#source-files').click();
    await (await chooser).setFiles(file);
    await snapshot.getByText('Waiting for decision',{exact:true}).waitFor({timeout:30000});
    writeFileSync(file,'External test edit after the immutable snapshot');
    await release(snapshot,[0],[digest(original.buffer)]);
    assert.equal(readFileSync(file,'utf8'),'External test edit after the immutable snapshot');
    await snapshot.close();
    console.log('PASS changed disk source could not substitute approved bytes');
  }
  let gate=await open();
  const sensitive=text('same.txt',"my password is "+fixtureMarker+"Secret!43");
  const safe=text('same.txt',"retain sample notes with different bytes");
  const unsupported={name:"refused.exe",mimeType:"application/octet-stream",buffer:Buffer.from([77,90,0,1])};
  await select(gate,[sensitive,safe,unsupported]);
  assert((await gate.locator('article').nth(0).innerText()).includes("SANITIZE_REQUIRED"));
  assert((await gate.locator('article').nth(2).innerText()).includes("UNABLE_TO_VERIFY"));
  assert(await gate.locator('article').nth(0).getByLabel(/Include this/).isDisabled());
  assert.equal(await page.locator(input).evaluate(node=>node.files.length),0);
  if (process.env.AIRLOCK_UPLOAD_SCREENSHOT) await gate.screenshot({path:process.env.AIRLOCK_UPLOAD_SCREENSHOT,fullPage:true});
  assert.equal(records.length,positive+Number(process.argv.includes('--changed-source')));
  counts.blocked+=2;
  const releaseMs=[await release(gate,[1],[digest(safe.buffer)])];
  await gate.close();

  gate=await open();
  await select(gate,[safe]);
  const stale=await page.evaluate(()=>{
    const node=document.querySelector('[data-airlock-receiver]');
    node.replaceWith(node.cloneNode());
    return true;
  });
  assert(stale);
  await gate.locator('article').getByLabel(/Include this/).check();
  await gate.locator('#confirmed').check();
  const before=records.length;
  await gate.locator('#gate-approve').click();
  await gate.locator('#gate-state').filter({hasText:/Unavailable|not be confirmed/}).waitFor({timeout:10000});
  assert.equal(records.length,before);
  await gate.close();
  counts.cancelled++;

  gate=await open();
  await select(gate,[safe]);
  await page.reload();
  await gate.locator('#gate-state').filter({hasText:/Unavailable/}).waitFor({timeout:12000});
  assert(await gate.locator('#gate-approve').isDisabled());
  await gate.close();
  counts.cancelled++;

  gate=await open();
  await select(gate,[safe]);
  await gate.getByText("Cancel session").click();
  assert(await gate.locator('#gate-approve').isDisabled());
  await gate.close();
  counts.cancelled++;

  if(process.argv.includes("--restart-cases")){
    const samples=records.length;
    gate=await open();
    await select(gate,[safe]);
    const session=await context.newCDPSession(page);
    await session.send("ServiceWorker.enable");
    await session.send("ServiceWorker.stopAllWorkers");
    await session.detach();
    await gate.locator("#gate-state").filter({hasText:"Unavailable"}).waitFor({timeout:10000});
    assert(await gate.locator("#gate-approve").isDisabled());
    assert.equal(records.length,samples);
    await gate.close();
    counts.cancelled++;
    gate=await open();
    await select(gate,[safe]);
    await page.close();
    await gate.locator("#gate-state").filter({hasText:"Unavailable"}).waitFor({timeout:10000});
    assert.equal(records.length,samples);
    await gate.close();
    page=await context.newPage();
    counts.cancelled++;
    console.log("PASS worker termination and destination tab closure revoked pending batches");
  }
  const media=process.env.AIRLOCK_UPLOAD_FIXTURES;
  if(media && existsSync(join(media,'source.png'))){
    const png={name:"source.png",mimeType:"image/png",buffer:readFileSync(join(media,'source.png'))};
    gate=await open();
    await select(gate,[png]);
    await gate.getByText("Review local sanitization options").click();
    await gate.getByLabel("Approve these transformations").check();
    await gate.getByText("Sanitize and verify",{exact:true}).click();
    await gate.getByText("Verified copy available",{exact:false}).waitFor({timeout:80000});
    const expected=readFileSync(join(media,'expected.png'));
    assert.notEqual(digest(png.buffer),digest(expected));
    releaseMs.push(await release(gate,[0],[digest(expected)]));
    console.log('PASS sanitized receiver receipt',JSON.stringify({source:digest(png.buffer),expected:digest(expected),
      received:records.at(-1).files[0].sha,bytes:records.at(-1).files[0].size}));
    counts.sanitized++;
    await gate.close();
  }
  const batches=Number(process.env.AIRLOCK_UPLOAD_BATCHES||"0");
  for(let round=0;round<batches;round++){
    gate=await open();
    const good=text("readme.txt","Public lab inventory edition "+round);
    const corpus=process.env.AIRLOCK_UPLOAD_CORPUS;
    const sample=(name,mimeType)=>({name,mimeType,buffer:readFileSync(join(corpus,name))});
    const held=corpus ? [()=>sample("080.jpeg","image/jpeg"),()=>sample("112.pdf","application/pdf"),
      ()=>sample("170.zip","application/zip"),()=>sample("137.docx","application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
      ()=>sample("197.pdf","application/pdf"),()=>sample("082.tiff","image/tiff")][round%6]() :
      text("source.env","PASSWORD="+fixtureMarker+round+"Only");
    const files=[good,held,
      text("notes.log","INFO local build ready\n".repeat(round%9+1)),
      {name:"broken.pdf",mimeType:"application/pdf",buffer:Buffer.from("%PDF-broken")},
      text("office.txt","Team notes for the next project"),
      unsupported];
    await select(gate,files);
    const current=records.length;
    const allowed=[0,2,4];
    for (const n of [1,3,5]) assert(await gate.locator("article").nth(n).getByLabel(/Include this/).isDisabled());
    counts.blocked+=3;
    if(round%5===4){
      await gate.locator("#gate-cancel").click();
      assert.equal(records.length,current);
      counts.cancelled++;
    } else releaseMs.push(await release(gate,allowed,allowed.map(n=>digest(files[n].buffer))));
    await gate.close();
  }
  gate=await open();
  const oversize={...safe,buffer:Buffer.alloc((4<<20)+1,97)};
  const chooser=gate.waitForEvent("filechooser");
  await gate.locator("#source-files").click();
  await (await chooser).setFiles(oversize);
  await gate.locator('#gate-state').filter({hasText:'exceeds limits'}).waitFor();
  assert.equal(await gate.locator("article").count(),0);
  counts.blocked++;
  await gate.close();
  gate=await open();
  stopScanner();
  await gate.locator('#gate-state').filter({hasText:'Unavailable'}).waitFor({timeout:12000});
  assert(await gate.locator('#gate-approve').isDisabled());
  await gate.close();
  assert(records.slice(positive).every(r=>r.files.every(f=>!f.marked)));
  assert(!readFileSync(join(folder,"events.sqlite")).includes(fixtureMarker));
  const summary={browser,counts,receiverRequests:records.length,protectedRequests:records.length-positive+initialRequests,
    protectedMarkerOccurrences:records.slice(positive).flatMap(r=>r.files).filter(f=>f.marked).length,releaseMs,timings,stages};
  console.log("PASS controlled receiver",JSON.stringify(summary));
}
