// Invoke only with explicit authorization for a single synthetic ChatGPT upload.
import assert from 'node:assert/strict';
import {existsSync,readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {setTimeout as wait} from 'node:timers/promises';

const SITE='https://chatgpt.com';
const BASE='chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/';
const filename='AIRLOCK-generated-upload-check.txt';
const harmless=Buffer.from("AIRLOCK browser test\nThis is generated text for the authorized file chooser check.\n");
const sha=b=>createHash('sha256').update(b).digest('hex');

export async function liveUpload(context,page,folder){
  const response=await page.goto(SITE+'/',{waitUntil:'domcontentloaded',timeout:30000});
  if(!response?.ok() || new URL(page.url()).origin!==SITE){
    console.log('LIVE PENDING official guest page unavailable');
    return;
  }
  if(process.argv.includes("--manual-sign-in")){
    if(!/AIRLOCK-test-[a-f0-9]{16}$/.test(folder)) throw Error("Unexpected disposable profile");
    const ready=folder+"\\ready-for-upload.txt";
    const fixture = folder.match(/AIRLOCK-test-[a-f0-9]{16}$/)[0];
    console.log("LIVE waiting up to 12 minutes for manual sign-in in the disposable browser.");
    console.log("Leave one blank ChatGPT tab. Only after authorizing one synthetic file selection, run in another PowerShell window");
    console.log('New-Item -ItemType File -Path "$env:LOCALAPPDATA\\'+fixture+'\\ready-for-upload.txt"');
    const deadline=Date.now()+12*60000;
    while(!existsSync(ready) && Date.now()<deadline) await wait(400);
    if(!existsSync(ready)){
      console.log("LIVE PENDING disposable sign-in wait expired");
      return;
    }
    const guests=context.pages().filter(tab=>!tab.isClosed() && new URL(tab.url()).origin===SITE);
    if(guests.length!==1){
      console.log("LIVE PENDING one active official ChatGPT tab required after sign-in");
      return;
    }
    page=guests[0];
  }
  await wait(3000);
  const field=page.locator('textarea#mobile-composer-prompt:visible,textarea#prompt-textarea:visible,div#prompt-textarea[contenteditable=true]:visible');
  await field.first().waitFor({timeout:12000}).catch(()=>{});
  const blank=await field.count()===1 && await field.evaluate(el=>(el.value??el.textContent??"").trim()==="");
  const attach=page.getByRole('button',{name:/^(attach files|add photos and files|upload files|add files|add files and more)$/i});
  if(!blank || await attach.count()!==1 || !await attach.isEnabled()){
    console.log('LIVE PENDING guest attachment entry point absent, ambiguous or disabled');
    return;
  }
  const admin=await context.newPage();
  await admin.goto(BASE+"activity.html");
  await page.bringToFront();
  const gateOpened=context.waitForEvent("page",{timeout:12000}).catch(()=>null);
  assert(await admin.evaluate(()=>chrome.runtime.sendMessage({op:"gate-open"})));
  const gate=await gateOpened;
  assert(gate);
  await gate.getByText("Ready",{exact:true}).waitFor({timeout:18000});
  const chooser=gate.waitForEvent("filechooser");
  await gate.locator("#source-files").click();
  await (await chooser).setFiles({name:filename,mimeType:"text/plain",buffer:harmless});
  await gate.locator("#gate-state").filter({hasText:"Waiting for decision"}).waitFor({timeout:60000}).catch(async error=>{
    const state=await gate.locator("#gate-state").textContent();
    console.log("LIVE local picker state",state);
    throw error;
  });
  await gate.getByLabel("Include this file").check();
  await gate.locator("#confirmed").check();
  await gate.locator("#gate-approve").click();
  const download=gate.waitForEvent("download",{timeout:12000}).catch(()=>null);
  await gate.getByText("Save approved copy",{exact:true}).click();
  const saved=await download;
  assert(saved,"No approved local copy downloaded");
  const path=folder+"\\"+filename;
  await saved.saveAs(path);
  assert.equal(sha(readFileSync(path)),sha(harmless));
  await gate.close();

  await page.bringToFront();
  if(new URL(page.url()).origin!==SITE || await field.count()!==1 || !await field.evaluate(el=>(el.value??el.textContent??"").trim()==="") || await attach.count()!==1 || !await attach.isEnabled()){
    console.log("LIVE PENDING attachment entry point changed after local export");
    return;
  }
  let fileChooser=page.waitForEvent("filechooser",{timeout:6500}).catch(()=>null);
  await attach.click();
  let choose=await fileChooser;
  if(!choose){
    const menu=page.getByRole("menuitem",{name:/^(upload (files|from (device|computer))|add photos (and|&) files|attach files)(\s.*)?$/i});
    if(await menu.count()===1 && await menu.isVisible()){
      fileChooser=page.waitForEvent("filechooser",{timeout:6500}).catch(()=>null);
      await menu.click();
      choose=await fileChooser;
    }
  }
  if(!choose || new URL(page.url()).origin!==SITE){
    const classifiers=await page.evaluate(()=>{
      const text=document.querySelector("[role=dialog]")?.innerText||"";
      return {signInPrompt:/sign in|log in|create (an |a )?account/i.test(text),
        openMenu:document.querySelectorAll("[role=menu]").length,
        fileInputs:document.querySelectorAll('input[type=file]').length,
        matchingControls:[...document.querySelectorAll("button,[role=menuitem]")].filter(n=>
          n.getClientRects().length && /attach|upload|file/i.test(n.getAttribute("aria-label")||n.textContent||"")).length};
    });
    console.log("LIVE PENDING official upload control did not present a file chooser",JSON.stringify(classifiers));
    return;
  }
  const statuses=[];
  const observe=res=>{
    const link=new URL(res.url());
    if(link.origin===SITE && res.request().method()==="POST" && /\/(?:files|upload)(?:\/|$)/i.test(link.pathname)){
      statuses.push(res.status());
    }
  };
  page.on("response",observe);
  writeFileSync(folder+"\\upload-attempted.txt","One approved synthetic selection",{flag:"wx"});
  console.log("LIVE starting the single authorized third-party selection");
  await choose.setFiles(path); // The single authorized third-party file selection.
  console.log("LIVE approved local copy selected once",sha(harmless),harmless.length);
  const preview=page.getByText(filename,{exact:true});
  await preview.first().waitFor({timeout:12000}).catch(()=>{});
  await wait(5000);
  page.off("response",observe);
  console.log("LIVE guest preview",await preview.count()>0,"same-origin upload response statuses",JSON.stringify(statuses));
  console.log("LIVE independent receiver fingerprint unavailable. No send action.");
}
