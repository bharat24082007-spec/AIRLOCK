// Explicitly authorized disposable ChatGPT profile only. Never press Enter, click Send or sign in.
import { setTimeout as wait } from 'node:timers/promises';
import assert from 'node:assert/strict';
export async function qualify(context,page,register,stop) {
  const origin='https://chatgpt.com';
  await page.bringToFront();
  const r=await page.goto(origin+'/',{waitUntil:'domcontentloaded',timeout:30000});
  await wait(6000);
  if(!r.ok() || new URL(page.url()).origin!==origin) throw Error('Official page unavailable');
  const worker=context.serviceWorkers().find(w=>w.url().includes('nbdhakpclohjibjoenceeobmlnocbhap'));
  const status=async()=>worker.evaluate(async()=>{
    const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
    return chrome.tabs.sendMessage(tab.id,{op:'coverage'},{frameId:0});
  });
  const info=await status();
  console.log('Adapter',JSON.stringify(info));
  if(!info?.editor || info.count!==1 || info.paused) throw Error('No unique authorized editor');
  const ui=await context.newPage();
  await ui.goto(new URL('activity.html',worker.url()).href);
  await ui.locator('#state').getByText('Ready',{exact:true}).waitFor({timeout:25000});
  console.log('PASS real scanner probe and registration');
  await page.bringToFront();
  const field=page.locator('textarea#mobile-composer-prompt:visible,textarea#prompt-textarea:visible,div#prompt-textarea[contenteditable=true]:visible');
  const match=v=>field.evaluate((el,expected)=>(el.value??el.innerText).trim()===expected, v);
  if(await field.count()!==1 || !(await match(''))) throw Error('No unique blank composer');
  const warning=page.locator('airlock-warning');
  const paste=async v=>{
    if(new URL(page.url()).origin!==origin || !(await match('')) || !(await status()).editor) throw Error('Editor changed');
    await field.click();
    await page.evaluate(s=>navigator.clipboard.writeText(s),v);
    await page.keyboard.press('Control+v');
    await wait(650);
  };
  const choose=async x=>{
    await warning.waitFor();
    const box=await warning.boundingBox();
    const point={x:box.x+x,y:box.y+box.height-36};
    if(!await page.evaluate(p=>document.elementFromPoint(p.x,p.y)?.localName==='airlock-warning',point))
      throw Error('No visible intervention');
    await page.mouse.click(point.x,point.y);
    await warning.waitFor({state:'detached'});
    await wait(500);
  };
  const safe='AIRLOCK local draft check';
  await paste(safe);
  assert(await match(safe),'No confirmed plain text');
  console.log('PASS safe paste in website composer',JSON.stringify(await status()));
  await field.fill('');
  await wait(400);
  const synthetic='my password is LabNeverLive!7';
  await paste(synthetic);
  await warning.waitFor();
  assert(await match(''),'Intervention did not retain blank state');
  await choose(190);
  assert(await match(''),'Cancellation mismatch');
  console.log('PASS sensitive paste held and cancelled');
  await paste(synthetic);
  await warning.waitFor();
  assert(await match(''),'Unexpected insertion before approval');
  await choose(78);
  assert(await match('my password is [REDACTED]'),'Replacement mismatch');
  console.log('PASS verified replacement visible in composer');
  await field.fill('');
  await ui.bringToFront();
  await ui.waitForFunction(()=>document.querySelectorAll('#events article').length===3 &&
    document.querySelector('#events article b')?.textContent.includes('sanitized'));
  const cards=await ui.locator('#events article b').allTextContents();
  console.log('Activity',JSON.stringify(cards));
  assert.deepEqual(cards,['BLOCK · sanitized','BLOCK · cancelled','ALLOW · inserted']);
  console.log('PASS real event receipts. No submission actions attempted.');
  await page.bringToFront();
  register('unregister');
  stop();
  await wait(500);
  await paste(safe);
  await warning.waitFor();
  assert(await match(''),'Unavailable host did not hold');
  await choose(60);
  register('install');
  const start=performance.now();
  await paste(safe);
  await page.waitForFunction(v=>Array.from(document.querySelectorAll('textarea,div[contenteditable=true]'))
    .some(el=>(el.value??el.innerText)===v),safe,{timeout:20000});
  assert(await match(safe),'Recovery mismatch');
  console.log('PASS missing scanner held paste, recovered ms',Math.round(performance.now()-start));
  await field.fill('');
}
