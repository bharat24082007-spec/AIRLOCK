// Observe cold connectNative round trips through Chrome for Testing.
import { randomBytes } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { rmSync, existsSync } from 'node:fs';
import { setTimeout as delay } from 'node:timers/promises';
import { launch } from './launch.mjs';
import { build } from '../scripts/build.mjs';
import assert from 'node:assert/strict';
const id=randomBytes(8).toString('hex');
const dir=join(process.env.LOCALAPPDATA,'AIRLOCK-test-'+id);
assert(!existsSync(dir));
const port=47291;
const register=op=>execFileSync('python',['-I','-B','scripts/register.py',op,'--fixture',id,'--port',String(port)],{stdio:'inherit'});
let context;
try {
  register('install');
  build(join(dir,'extension'),{id,port});
  context=await launch(join(dir,'profile'),join(dir,'extension'));
  const worker=context.serviceWorkers()[0] ?? await context.waitForEvent('serviceworker');
  for(let i=0;i<5;i++) {
    const sample=await worker.evaluate(async ({id,port})=>{
      const start=performance.now();
      const connection=chrome.runtime.connectNative('org.airlock.paste.test_'+id);
      const run=op=>new Promise((resolve,reject)=>{
        const request=crypto.randomUUID();
        const timeout=setTimeout(()=>reject(Error('timeout')),23000);
        function reply(packet) {
          if(packet.request!==request || packet.v!==2) return;
          clearTimeout(timeout);
          connection.onMessage.removeListener(reply);
          resolve(packet.body);
        }
        connection.onMessage.addListener(reply);
        connection.postMessage({v:2,request,body:{id:crypto.randomUUID(),origin:'http://127.0.0.1:'+port,op}});
      });
      try {
        const history=await run('history');
        const first=performance.now();
        const r=await run('check');
        const end=performance.now();
        return {connectAndHistory:Math.round(first-start),probe:Math.round(end-first),ready:Math.round(end-start),
          passed:r.passed && r.engines.every(e=>e.available && e.matched) && r.policy && r.database &&
            r.registrations.includes('Chrome') && !history.total && !r.total};
      } finally {connection.disconnect();}
    },{id,port});
    console.log(JSON.stringify(sample));
    assert(sample.passed);
    await delay(400);
  }
  register('counts');
  const page=context.pages()[0];
  await page.goto('chrome://serviceworker-internals/');
  await page.getByText(/nbdhakpclohjibjoenceeobmlnocbhap/).first().waitFor({timeout:5000});
  const button=page.getByRole('button',{name:'Stop',exact:true});
  if(await button.count()===1) {
    await worker.evaluate(()=>{globalThis.alive=true;});
    await button.click();
    await delay(2000);
    const admin=await context.newPage();
    await admin.goto('chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/activity.html');
    await admin.getByText('Ready',{exact:true}).waitFor({timeout:25000});
    const active=context.serviceWorkers().find(w=>w.url()===worker.url());
    const restarted=await active.evaluate(()=>!globalThis.alive);
    console.log('Stop requested from isolated manager. New worker',restarted,'dashboard ready');
    assert(restarted);
  } else console.log('PENDING service worker Stop unavailable');
} finally {
  await context?.close();
  register('unregister');
  rmSync(dir,{recursive:true,force:true,maxRetries:5,retryDelay:500});
}
