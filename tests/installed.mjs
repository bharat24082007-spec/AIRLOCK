// Official browser managers in throwaway profiles. No personal profile, policy edits or unsafe flags.
import { chromium } from 'playwright';
import { randomBytes } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { rmSync, existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { setTimeout as wait } from 'node:timers/promises';
import { build } from '../scripts/build.mjs';
import assert from 'node:assert/strict';
import { liveUpload } from './live-upload.mjs';
import { receiver } from './upload-receiver.mjs';
import { exerciseUploads } from './uploads.mjs';
import { qualify } from './live.mjs';
import { exercise } from './submission.mjs';
const controlled=process.argv.includes('--chromium-shield') || process.argv.includes('--chromium-uploads');
const uploads=process.argv.includes('--uploads') || process.argv.includes('--chromium-uploads');
const fileLive=process.argv.includes('--authorized-chatgpt-file');
if (fileLive && process.argv.includes('--uploads')) throw Error('Use a single upload qualification mode');
const live=fileLive || process.argv.includes('--authorized-chatgpt');
for (const browser of (live && process.argv.includes('--edge-only') ? ['edge'] : controlled || live ? ['chrome'] : process.argv.includes('--edge-only')?['edge']:process.argv.includes('--chrome-only')?['chrome']:['chrome','edge'])) {
  const id=randomBytes(8).toString('hex');
  const folder=join(process.env.LOCALAPPDATA,'AIRLOCK-test-'+id);
  assert(!existsSync(folder));
  const extension=join(folder,'extension');
  const received=[];
  const path='/'+randomBytes(20).toString('hex');
  const scenario=path+'-composer';
  const posts=[];
  const files=[];
  const filePath=path+'-files';
  const server=createServer(async(req,res)=>{
    if(uploads && req.url?.startsWith(filePath)) return receiver(filePath,origin,files)(req,res);
    if(req.url===scenario && req.headers.host==='127.0.0.1:'+port) {
      if(req.method==='GET') return res.writeHead(200,{'Content-Type':'text/html'}).end(readFileSync('tests/composer.html'));
      if(req.method==='POST' && req.headers.origin===origin) {
        let text='';req.setEncoding('utf8');
        for await(const chunk of req) {text+=chunk;if(text.length>65536)return res.writeHead(413).end();}
        try { posts.push(JSON.parse(text)); } catch {return res.writeHead(400).end();}
        return res.writeHead(204).end();
      }
    }
    if(req.url!==path || req.headers.host!=='127.0.0.1:'+port) return res.writeHead(404).end();
    if(req.method==='POST' && req.headers.origin===origin){
      req.setEncoding('utf8');
      let body='';
      for await(const part of req) {
        body+=part;
        if(body.length>65536) return res.writeHead(413).end();
      }
      received.push(body);
      return res.writeHead(204).end();
    }
    res.writeHead(200,{'Content-Type':'text/html'}).end(`<textarea></textarea><input><div contenteditable="true"></div>
      <script>
      window.visiblePastes=0;
      addEventListener("paste",e=>{
        visiblePastes++;
        fetch(location.pathname,{method:"POST",body:e.clipboardData.getData("text/plain")});
      },true);
      addEventListener("input",e=>fetch(location.pathname,{method:"POST",body:e.target.value??e.target.innerText}));
      </script>`);
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const port=server.address().port;
  const origin='http://127.0.0.1:'+port;
  const register=op=>execFileSync('python',['-I','-B','scripts/register.py',op,'--browser',browser,'--fixture',id,'--port',String(port),...(live?['--qualification']:[])],{stdio:'inherit'});
  const headed=browser==='chrome'?process.argv.includes('--windows-dialog'):process.argv.includes('--edge-dialog');
  const ui=(...args)=>execFileSync('pwsh.exe',['-NoProfile','-File','tests/dialog.ps1','-Fixture',id,...(browser==='edge'?['-Edge']:[]),...args],
    {stdio:'inherit',timeout:15000,windowsHide:true});
  let context;
  try {
    register('install');
    build(extension,{id,port,qualification:live});
    context=await chromium.launchPersistentContext(join(folder,'profile'),{
      channel:controlled?'chromium':browser==='edge'?'msedge':'chrome',headless:!headed,chromiumSandbox:true,
      ignoreDefaultArgs:['--disable-extensions'], args:headed && browser==='chrome'?[]:['--load-extension='+extension]
    });
    const page=context.pages()[0];
    console.log(browser,context.browser().version(),new Date().toISOString());
    page.setDefaultTimeout(6000);
    const runShield=()=>exercise({context,page,folder,origin,url:origin+scenario,posts,controlled,register,
      stop:()=>execFileSync(join(process.env.LOCALAPPDATA,'AIRLOCK-Tools-v1','runtime','Scripts','python.exe'),
        ['-I','-B','tests/observe.py',String(process.pid),id,'stop'])});
    if(controlled && !uploads) {
      console.log('Chrome for Testing controlled fixture');
      await runShield();
      register('counts');
      continue;
    }
    await page.goto(browser+'://extensions/');
    await wait(1600);
    const loaded=()=>context.serviceWorkers().some(w=>w.url().includes('nbdhakpclohjibjoenceeobmlnocbhap'));
    if (!loaded()) {
      console.log('No AIRLOCK worker from launch. Trying standard Load unpacked.');
      const toggle=page.getByRole('switch',{name:/Developer mode/i});
      if (await toggle.count() && await toggle.first().getAttribute('aria-checked')!=='true') await toggle.first().click();
      const button=page.getByRole('button',{name:/Load unpacked/i});
      if (headed) {
        // The manager animates the developer toolbar into view. Wait for
        // focus and the end of that transition in this disposable tab.
        await page.bringToFront();
        await button.first().waitFor({state:'visible',timeout:9000});
        await page.waitForFunction(()=>document.hasFocus());
        await page.evaluate(()=>Promise.allSettled(document.getAnimations()
          .filter(a=>a.effect?.getTiming().iterations===1).map(a=>a.finished)));
      }
      console.log('Manager switches',await toggle.count(),'load buttons',await button.count());
      if (await button.count()) {
        const chooser=page.waitForEvent('filechooser',{timeout:9500}).catch(()=>null);
        await button.first().click({timeout:9000}).catch(e=>console.log(e.message.slice(0,260)));
        const picker=await chooser;
        if (picker) await picker.setFiles(extension);
        else if(headed) {
          console.log('Folder request via extension manager');
          ui();
        }
        else console.log('Manager did not present an automatable file chooser.');
      }
    }
    if(live) {
      if(!loaded()) await context.waitForEvent('serviceworker',{timeout:8000}).catch(()=>{});
      if(!headed || !loaded()) throw Error('Load unpacked unavailable');
      if(fileLive) {
        await liveUpload(context,page,folder);
        register('counts');
        continue;
      }
      await qualify(context,page,register,()=>execFileSync(join(process.env.LOCALAPPDATA,'AIRLOCK-Tools-v1','runtime','Scripts','python.exe'),
        ['-I','-B','tests/observe.py',String(process.pid),id,'stop']));
      register('counts');
      continue;
    }
    if(uploads) {
      assert(loaded() || await context.waitForEvent('serviceworker',{timeout:8000}));
      await exerciseUploads({context,page,path:filePath,origin,records:files,folder,browser:controlled?'chrome-for-testing':browser,
        selectNative:process.argv.includes("--native-file-picker")?()=>ui("-OpenTestFile"):null,
        stopScanner:()=>execFileSync(join(process.env.LOCALAPPDATA,'AIRLOCK-Tools-v1','runtime','Scripts','python.exe'),
          ['-I','-B','tests/observe.py',String(process.pid),id,'stop-files'])});
      register('counts');
      continue;
    }
    await context.grantPermissions(['clipboard-write'],{origin});
    await page.bringToFront();
    await page.goto(origin+path);
    await wait(1000);
    if (!loaded()) { console.log('PENDING No running extension in this clean profile.'); continue; }
    console.log('AIRLOCK worker observed');
    const paste=async (text,selector='textarea')=>{
      await page.locator(selector).focus();
      await page.evaluate(v=>navigator.clipboard.writeText(v),text);
      await page.keyboard.press('Control+v');
    };
    console.log('Test document focus',await page.evaluate(()=>document.hasFocus()));
    await paste('local test');
    await page.waitForFunction(()=>document.querySelector('textarea').value==='local test',undefined,{timeout:25000});
    await paste('browser-marker@example.invalid');
    await page.locator('airlock-warning').waitFor();
    assert.equal(await page.locator('textarea').inputValue(),'local test');
    console.log('PASS benign insertion and sensitive warning on isolated loopback');
    if (headed) {
      const warning=page.locator('airlock-warning');
      const box=await warning.boundingBox();
      await page.mouse.click(box.x+190,box.y+box.height-36);
      await warning.waitFor({state:'detached'});
      let nativeInvoked=false;
      for (let attempt=0; attempt<2 && !nativeInvoked; attempt++) {
        await page.bringToFront();
        await page.locator('textarea').click({button:'right'});
        await wait(600);
        try {
          ui('-Paste');
          await warning.waitFor({timeout:12000});
          nativeInvoked=true;
        } catch { await page.keyboard.press('Escape'); }
      }
      if(nativeInvoked) console.log('PASS native Paste invoked, new warning visible');
      else { console.log('PENDING verify native context menu manually'); process.exitCode=1; }
      assert.equal(await page.locator('textarea').inputValue(),'local test');
    }
    const warning=page.locator('airlock-warning');
    const click=async x=>{
      await warning.waitFor();
      const box=await warning.boundingBox();
      await page.mouse.click(box.x+x,box.y+box.height-36);
      await warning.waitFor({state:'detached'});
    };
    if(await warning.count()) await click(190);
    await paste('const apiKey = config.publicKey;', 'input');
    await page.waitForFunction(()=>document.querySelector('input').value==='const apiKey = config.publicKey;');
    await paste('my password is LabNeverLive!7','div');
    await click(78);
    assert.equal(await page.locator('div').textContent(),'my password is [REDACTED]');
    await paste('order #8123456791');
    await click(190);
    await wait(300);
    assert.equal(await page.locator('textarea').inputValue(),'local test');
    assert(received.includes('local test') && received.includes('const apiKey = config.publicKey;'));
    assert(received.includes('my password is [REDACTED]'));
    assert(!received.some(s=>/LabNeverLive|browser-marker|8123456791/.test(s)));
    console.log('PASS input source, editable redaction, cancelled reference and receiver positive controls. POSTs',received.length);
    assert.equal(await page.evaluate(()=>window.visiblePastes),0);
    console.log('PASS zero page capture paste events');
    if (headed) {
      const target=page.locator('textarea');
      const expectValue=value=>page.waitForFunction(v=>document.querySelector('textarea').value===v,value,{timeout:25000});
      await target.selectText();
      await paste('earlier-edit '.repeat(1050));
      await paste('latest edit');
      await expectValue('latest edit');
      await paste('stale-edit '.repeat(1200));
      await target.evaluate(el=>el.value='other');
      await click(60);
      assert.equal(await target.inputValue(),'other');
      await paste('departing-edit '.repeat(900));
      await page.reload();
      await paste('new document');
      await expectValue('new document');
      await wait(300);
      assert(!received.some(s=>/earlier-edit|stale-edit|departing-edit/.test(s)));
      console.log('PASS latest edit won, stale field and navigation rejected');
      execFileSync(join(process.env.LOCALAPPDATA,'AIRLOCK-Tools-v1','runtime','Scripts','python.exe'),
        ['-I','-B','tests/observe.py',String(process.pid),id,'stop']);
      await wait(500);
      await target.selectText();
      const started=performance.now();
      await paste('fresh connection');
      await expectValue('fresh connection');
      await wait(200);
      assert(received.includes('fresh connection'));
      console.log('PASS restart and verified receiver recovery ms',Math.round(performance.now()-started));
    }
    await runShield();
    register('counts');
  } catch(e) {process.exitCode=1;register('counts');console.log(e.stack?.split('\n').find(line=>/submission\.mjs|uploads\.mjs|live-upload\.mjs/.test(line))?.replaceAll(process.cwd().replaceAll('\\','/'),'<repo>'));console.log('PENDING',browser,e.name,e.message.split('\n')[0].replaceAll(folder,'<fixture>').slice(0,160));}
  finally {
    await context?.close().catch(()=>{});
    server.close();
    register('unregister');
    rmSync(folder,{recursive:true,force:true,maxRetries:6,retryDelay:400});
  }
}
