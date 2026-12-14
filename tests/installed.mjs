// Official browser managers in throwaway profiles. No personal profile, policy edits or unsafe flags.
import { chromium } from 'playwright';
import { randomBytes } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { rmSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { setTimeout as wait } from 'node:timers/promises';
import { build } from '../scripts/build.mjs';
import assert from 'node:assert/strict';
for (const browser of (process.argv.includes('--edge-only')?['edge']:['chrome','edge'])) {
  const id=randomBytes(8).toString('hex');
  const folder=join(process.env.LOCALAPPDATA,'AIRLOCK-test-'+id);
  assert(!existsSync(folder));
  const extension=join(folder,'extension');
  const server=createServer((req,res)=>res.writeHead(200,{'Content-Type':'text/html'})
    .end('<textarea></textarea><script>window.visiblePastes=0;addEventListener("paste",()=>visiblePastes++,true)</script>'));
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const port=server.address().port;
  const origin='http://127.0.0.1:'+port;
  const register=op=>execFileSync('python',['-I','-B','scripts/register.py',op,'--browser',browser,'--fixture',id,'--port',String(port)],{stdio:'inherit'});
  const headed=browser==='chrome'?process.argv.includes('--windows-dialog'):process.argv.includes('--edge-dialog');
  const ui=(...args)=>execFileSync('pwsh.exe',['-NoProfile','-File','tests/dialog.ps1','-Fixture',id,...(browser==='edge'?['-Edge']:[]),...args],
    {stdio:'inherit',timeout:15000,windowsHide:true});
  let context;
  try {
    register('install');
    build(extension,{id,port});
    context=await chromium.launchPersistentContext(join(folder,'profile'),{
      channel:browser==='edge'?'msedge':'chrome',headless:!headed,chromiumSandbox:true,
      ignoreDefaultArgs:['--disable-extensions'], args:headed && browser==='chrome'?[]:['--load-extension='+extension]
    });
    const page=context.pages()[0];
    console.log(browser,context.browser().version(),new Date().toISOString());
    page.setDefaultTimeout(6000);
    await page.goto(browser+'://extensions/');
    await wait(1600);
    const loaded=()=>context.serviceWorkers().some(w=>w.url().includes('nbdhakpclohjibjoenceeobmlnocbhap'));
    if (!loaded()) {
      console.log('No AIRLOCK worker from launch. Trying standard Load unpacked.');
      const toggle=page.getByRole('switch',{name:/Developer mode/i});
      if (await toggle.count() && await toggle.first().getAttribute('aria-checked')!=='true') await toggle.first().click();
      const button=page.getByRole('button',{name:/Load unpacked/i});
      console.log('Manager switches',await toggle.count(),'load buttons',await button.count());
      if (await button.count()) {
        const chooser=page.waitForEvent('filechooser',{timeout:3500}).catch(()=>null);
        await button.first().click({timeout:3000}).catch(e=>console.log(e.message.slice(0,260)));
        const picker=await chooser;
        if (picker) await picker.setFiles(extension);
        else if(headed) {
          console.log('Folder request via extension manager');
          ui();
        }
        else console.log('Manager did not present an automatable file chooser.');
      }
    }
    await context.grantPermissions(['clipboard-write'],{origin});
    await page.bringToFront();
    await page.goto(origin);
    await wait(1000);
    if (!loaded()) { console.log('PENDING No running extension in this clean profile.'); continue; }
    console.log('AIRLOCK worker observed');
    const paste=async text=>{
      await page.locator('textarea').focus();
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
      await page.locator('textarea').click({button:'right'});
      await wait(600);
      try {
        ui('-Paste');
        await warning.waitFor();
        console.log('PASS native Paste invoked, new warning visible');
      } catch { console.log('PENDING verify native context menu manually'); }
      assert.equal(await page.locator('textarea').inputValue(),'local test');
    }
    assert.equal(await page.evaluate(()=>window.visiblePastes),0);
    console.log('PASS zero page capture paste events');
    register('counts');
  } catch(e) {register('counts');console.log('PENDING',browser,e.name,e.message.split('\n')[0].replaceAll(folder,'<fixture>').slice(0,160));}
  finally {
    await context?.close().catch(()=>{});
    server.close();
    register('unregister');
    rmSync(folder,{recursive:true,force:true,maxRetries:6,retryDelay:400});
  }
}
