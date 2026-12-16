import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { readFileSync, existsSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { setTimeout as delay } from 'node:timers/promises';
import { launch } from './launch.mjs';
import { build } from '../scripts/build.mjs';

const id = randomBytes(8).toString('hex');
const folder = join(process.env.LOCALAPPDATA, 'AIRLOCK-test-' + id);
assert(!existsSync(folder));
const dbPath = join(folder, 'events.sqlite');
const extension = join(folder, 'extension');
const profile = join(folder, 'profile');
const received = [];
const logs = [];
const observed = [];
const qualified = process.argv.includes('--qualify');
const workerURL='chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/';
const observe=(action='sample')=>JSON.parse(execFileSync(join(process.env.LOCALAPPDATA,'AIRLOCK-Tools-v1','runtime','Scripts','python.exe'),
  ['-I','-B','tests/observe.py',String(process.pid),id,action],{encoding:'utf8'}));
let baseline;
function resources(at) {
  const all=observe(), now=performance.now();
  if(!baseline) baseline={all,now};
  const report={at,seconds:+((now-baseline.now)/1000).toFixed(2)};
  for(const scope of ['browser','host','detector']) {
    const entries=Object.entries(all).filter(([,v])=>v[0]===scope);
    const cpu=entries.reduce((t,[pid,v])=>t+v[2]-(baseline.all[pid]?.[2]??v[2]),0);
    report[scope]={processes:entries.length,rssMiB:+entries.reduce((t,[,v])=>t+v[1],0).toFixed(2),cpuSeconds:+cpu.toFixed(3)};
  }
  console.log('Resources',JSON.stringify(report));
  return all;
}
const path = '/' + randomBytes(20).toString('hex');
const html = readFileSync('tests/fixture.html');
const server = createServer(async (req, res) => {
  if (req.url !== path || req.headers.host !== '127.0.0.1:' + port) {
    res.writeHead(404).end();
  } else if (req.method === 'GET') {
    res.writeHead(200, {'Content-Type': 'text/html', 'Cache-Control': 'no-store'}).end(html);
  } else if (req.method === 'POST' && req.headers.origin === origin) {
    let body = '';
    req.setEncoding('utf8');
    for await (const part of req) {
      body += part;
      if (body.length > 65536) return res.writeHead(413).end();
    }
    received.push(JSON.parse(body));
    res.writeHead(204).end();
  } else res.writeHead(403).end();
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const port = server.address().port;
const origin = 'http://127.0.0.1:' + port;
const url = origin + path;
function registration(action) {
  execFileSync('python', ['-I','-B','scripts/register.py',action,
    '--fixture', id, '--port', String(port)], {stdio: 'inherit'});
}
function events() {
  if (!existsSync(dbPath)) return [];
  const db = new DatabaseSync(dbPath, {readOnly:true, timeout:500});
  try {
    return db.prepare('SELECT * FROM events ORDER BY rowid').all();
  } finally { db.close(); }
}
async function until(predicate, label) {
  const start = performance.now();
  while (!await predicate()) {
    if (performance.now() - start > 31000) {
      console.error('Timed out:', label, 'rows:', events().length, 'posts:', received.length,
        'warning:', await panel.count(), 'workers:', context.serviceWorkers().length);
      throw Error(label);
    }
    await delay(25);
  }
}
const row = (n, state) => until(() => events().length === n &&
  events()[n-1]?.enforcement === state, n + ' ' + state);
let context, page, panel, field;
async function open() {
  context = await launch(profile, extension);
  await context.grantPermissions(['clipboard-write'], {origin});
  page = context.pages()[0];
  page.on('console', msg => logs.push(msg.text()));
  page.on('pageerror', err => logs.push(err.message));
  page.on('console',msg=>{ if(msg.text().startsWith('fixture-event ')) observed.push(msg.text()); });
  page.setDefaultTimeout(30000);
  await page.goto(url);
  field = page.locator('#field');
  panel = page.locator('airlock-warning');
  await until(() => context.serviceWorkers().some(w => w.url().includes('nbdhakpclohjibjoenceeobmlnocbhap')), 'loaded extension');
}
async function paste(text, target = field) {
  await target.focus();
  await page.evaluate(value => navigator.clipboard.writeText(value), text);
  const started = performance.now();
  await page.keyboard.press('Control+v');
  return started;
}
async function clickWarning(offset, replaced = false) {
  await panel.waitFor({state:'visible'});
  const box = await panel.boundingBox();
  await page.mouse.click(box.x + offset, box.y + box.height - 36);
  if (!replaced) await panel.waitFor({state:'detached'});
}
const marker = 'sample-private-38@example.invalid';
const token = 'ghp_' + 'a1B2c3D4e5F6g7H8i9'.repeat(2);
const safe = 'Hello from the local clipboard';
async function dashboard() {
  const admin=await context.newPage();
  await admin.goto(workerURL+'activity.html');
  admin.setDefaultTimeout(25000);
  return admin;
}

async function qualify(total) {
  const admin=await dashboard();
  await admin.getByText('Ready',{exact:true}).waitFor();
  const status=await admin.locator('#engines').innerText();
  assert(status.includes('Chrome') && status.includes('Gitleaks') && status.includes('en_core_web_sm'));
  console.log('PASS runtime checks',status.replaceAll('\n',' '));
  assert.equal(await admin.locator('article').count(),total);
  assert(!(await admin.locator('body').innerText()).includes(marker));
  if(process.env.AIRLOCK_CAPTURE==='1') await admin.screenshot({path:'evidence/phase4/activity.png'});
  await page.bringToFront();
  const before=observed.length;
  await field.focus();
  await page.evaluate(t=>navigator.clipboard.writeText(t),marker);
  await page.keyboard.press('Shift+Insert');
  await panel.waitFor({state:'visible'});
  assert.equal(observed.length,before);
  await clickWarning(190);
  await row(++total,'cancelled');
  assert.equal(await field.inputValue(),'');
  await admin.bringToFront();
  await until(async()=> (await admin.locator('#total').innerText()).includes(total+' saved'), 'monitor refresh');
  console.log('PASS Shift+Insert stopped before capture/bubble listeners, live monitor refreshed');
  admin.on('dialog',d=>d.accept());
  await admin.locator('#toggle').click();
  await admin.locator('#state').getByText('Disabled',{exact:true}).waitFor();
  await page.bringToFront();
  await paste('unprotected control');
  assert.equal(await field.inputValue(),'unprotected control');
  await field.fill('');
  assert.equal(events().length,total);
  await admin.bringToFront();
  await admin.getByRole('button',{name:'Enable'}).click();
  await admin.getByText('Ready',{exact:true}).waitFor();
  await admin.close();
  await page.bringToFront();
  const sw=()=>context.serviceWorkers().find(w=>w.url().startsWith(workerURL));
  const popupWait=context.waitForEvent('page',{timeout:2400}).catch(()=>null);
  await sw().evaluate(()=>chrome.action.openPopup()).catch(()=>{});
  let popup=await popupWait;
  if (!popup) {
    const created=context.waitForEvent('page');
    await sw().evaluate(()=>chrome.tabs.create({active:false,url:chrome.runtime.getURL("popup.html")}));
    popup=await created;
    console.log('Popup document in background tab, fixture active');
  }
  await popup.locator('#engines .metric').first().waitFor({timeout:20000,state:'attached'});
  assert.equal(await popup.locator('#state').innerText(),'Ready');
  console.log('Popup',await popup.locator('#state').innerText(),await popup.locator('#origin').innerText());
  assert((await popup.locator('#counts').innerText()).includes('Scan attempts'));
  if(process.env.AIRLOCK_CAPTURE==='1') await popup.locator('body').screenshot({path:'evidence/phase4/popup.png'});
  await popup.close();
  await page.bringToFront();
  await paste('safe login excluded',page.locator('#login'));
  assert.equal(await page.locator('#login').inputValue(),'safe login excluded');
  assert.equal(events().length,total);
  await page.evaluate(()=>{
    const node=document.createElement('textarea');
    node.id='dynamic'; document.body.append(node);
    history.pushState({},'',location.pathname+'#conversation');
  });
  await paste('🌍 नमस्ते\nline two',page.locator('#dynamic'));
  await row(++total,'inserted');
  assert.equal(await page.locator('#dynamic').inputValue(),'🌍 नमस्ते\nline two');
  const rich=page.locator('#rich');
  await rich.focus();
  await rich.evaluate(el=>{
    const node=el.querySelector('strong').firstChild;
    getSelection().setBaseAndExtent(node,0,node,4);
  });
  await paste('bold <i>literal</i>',rich);
  await row(++total,'inserted');
  assert.equal(await rich.locator('strong').innerText(),'bold <i>literal</i>');
  await paste(marker,rich);
  await clickWarning(190);
  await row(++total,'cancelled');
  console.log('PASS authentication form exclusion, dynamic textarea, SPA, Unicode multiline and rich selection');
  await paste('x'.repeat(16384));
  await row(++total,'inserted');
  assert.equal((await field.inputValue()).length,16384);
  await field.fill('');
  for(const kind of ['selection','focus','replacement','route']) {
    await field.fill('stay');
    await paste('late reply '.repeat(1300));
    await page.evaluate(kind=>{
      const el=document.querySelector('#field');
      if (kind==='selection') el.setSelectionRange(0,1);
      if (kind==='focus') document.querySelector('#line').focus();
      if (kind==='replacement') el.replaceWith(el.cloneNode(true));
      if (kind==='route') history.pushState({},'',location.pathname+'#updated');
    },kind);
    await row(++total,'stale');
    assert(!(await field.inputValue()).includes('late reply'));
    await clickWarning(60);
  }
  console.log('PASS exact 16 KiB, stale selection, blur, element replacement and same-document navigation');
  await field.fill('');
  await paste('const apiKey = config.publicKey;');
  await row(++total,'inserted');
  assert.equal(await field.inputValue(),'const apiKey = config.publicKey;');
  await field.selectText();
  await paste('my password is LabNeverLive!7');
  await panel.waitFor({state:'visible'});
  if(process.env.AIRLOCK_CAPTURE==='1') await page.screenshot({path:'evidence/phase4/disclosure.png'});
  await clickWarning(78);
  await row(++total,'sanitized');
  assert.equal(await field.inputValue(),'my password is [REDACTED]');
  await page.locator('#submit').click();
  await until(()=>received.some(e=>e.kind==='submit' && e.value==='my password is [REDACTED]'),'verified disclosure submission');
  await field.fill('');
  console.log('PASS source reference inserted and natural password sanitized before submission');
  const ambiguous='order #8123456791';
  await paste(ambiguous);
  await panel.waitFor({state:'visible'});
  let rect=await panel.boundingBox();
  await page.mouse.click(rect.x+70,rect.y+rect.height-78);
  rect=await panel.boundingBox();
  await page.mouse.click(rect.x+195,rect.y+rect.height-78);
  await row(++total,'allowed_once');
  assert.equal(await field.inputValue(),ambiguous);
  assert.equal(events().at(-1).decision,'warn');
  console.log('PASS explicit masked review then WARN-only allow once');
  await field.fill('');
  const second=await context.newPage();
  await second.goto(url);
  const otherField=second.locator('#field');
  const warnOn=async tab=>{
    await tab.bringToFront();
    await tab.locator('#field').focus();
    await tab.evaluate(v=>navigator.clipboard.writeText(v),marker);
    await tab.keyboard.press('Control+v');
    await tab.locator('airlock-warning').waitFor();
  };
  await warnOn(page);
  await warnOn(second);
  const box=await second.locator('airlock-warning').boundingBox();
  await second.mouse.click(box.x+72,box.y+box.height-36);
  await row(total+2,'sanitized');
  assert.equal(await otherField.inputValue(),'[REDACTED]');
  await page.bringToFront();
  await clickWarning(78);
  await until(()=>['sanitized','stale'].includes(events()[total].enforcement),'other receipt');
  console.log('PASS overlapping tab reviews',events().slice(-2).map(e=>e.enforcement));
  total+=2;
  await second.close();
  const opened=context.waitForEvent('page');
  const wid=await sw().evaluate(async url=>(await chrome.windows.create({url})).id,url);
  const third=await opened;
  await third.waitForLoadState();
  await warnOn(third);
  await sw().evaluate(id=>chrome.windows.remove(id),wid);
  await until(()=>events().length===total+1,'window event');
  total++;
  await page.bringToFront();
  await page.reload();
  assert.equal(await field.inputValue(),'');
  console.log('PASS separate window closed during review, no cross-window insertion');
  for (let i=0;i<20;i++) {
    await field.selectText();
    await paste('round '+i+' '+marker);
    await clickWarning(78);
    await row(++total,'sanitized');
    assert.equal(await field.inputValue(),'round '+i+' [REDACTED]');
  }
  console.log('PASS 20 repeated verified sanitizations');
  for(let i=0;i<2;i++) {
    const pid=observe('stop');
    await delay(500);
    await field.selectText();
    const start=await paste('recovered '+i);
    await row(++total,'inserted');
    console.log('PASS real native host restart',pid,'to inserted receipt ms',Math.round(performance.now()-start));
  }
  if(process.argv.includes('--idle')) {
    const prior=sw();
    await prior.evaluate(()=>{globalThis.idleCanary=true;});
    await delay(85000);
    console.log('After 85s idle',JSON.stringify(observe()));
    await field.selectText();
    const start=await paste('after idle');
    await row(++total,'inserted');
    const restarted=await sw().evaluate(()=>!globalThis.idleCanary);
    console.log('PASS idle recovery ms',Math.round(performance.now()-start),'worker restarted',restarted);
  }
  return total;
}
let installed = false;
try {
  registration('install');
  installed = true;
  build(extension, {id, port});
  await open();
  console.log('Browser:', context.browser().version(), 'at', new Date().toISOString());
  assert.equal(events().length, 0);
  console.log('PASS fresh test host, zero historical events');
  const t0 = await paste('Contact ' + marker);
  await panel.waitFor({state:'visible'});
  const blockedMs = performance.now() - t0;
  await until(() => events()[0]?.warned === 1, 'warning receipt');
  const first = events()[0];
  assert.equal(first.decision, 'block');
  assert.equal(first.enforcement, 'blocked');
  assert.equal(first.origin, origin);
  assert.equal(first.category, 'email');
  assert.equal(await field.inputValue(), '');
  assert.equal(received.length, 0);
  console.log('PASS trusted Ctrl+V blocked, no page paste/input POST, field empty, warning visible',
    Math.round(blockedMs), 'ms to visible warning');
  console.log('First committed event before user choice', JSON.stringify(first));
  if (process.env.AIRLOCK_CAPTURE === '1')
    await page.screenshot({path:'evidence/phase4/blocked.png'});
  await clickWarning(190);
  await row(1, 'cancelled');
  await page.locator('#submit').click();
  await until(() => received.length === 1, 'explicit submit');
  assert.deepEqual(received[0], {kind:'submit', value:''});
  console.log('PASS cancel, receiver got an empty explicit submission');

  const begin = await paste(safe);
  await until(async () => await field.inputValue() === safe, 'safe insertion');
  console.log('PASS safe paste, observed', Math.round(performance.now()-begin), 'ms to field');
  await row(2, 'inserted');
  await until(() => received.some(e => e.kind === 'input' && e.value === safe), 'receiver positive control');
  await field.selectText();
  await paste('Contact ' + marker);
  await clickWarning(78);
  await row(3, 'sanitized');
  assert.equal(await field.inputValue(), 'Contact [REDACTED]');
  await page.locator('#submit').click();
  await until(() => received.some(e => e.kind === 'submit' && e.value === 'Contact [REDACTED]'), 'redacted submit');
  console.log('PASS verified redaction, selected text replaced, redacted submission received');

  const rich = page.locator('#prompt-textarea');
  await paste('Plain <b>text</b>', rich);
  await row(4, 'inserted');
  assert.equal(await rich.textContent(), 'Plain <b>text</b>');
  assert.equal(await rich.locator('b').count(), 0);
  await paste(marker, rich);
  await clickWarning(190);
  await row(5,'cancelled');
  assert.equal(await rich.textContent(), 'Plain <b>text</b>');
  console.log('PASS editable div, literal markup, sensitive paste cancelled');
  const line = page.locator('#line');
  await paste('Contact ' + marker, line);
  await panel.waitFor({state:'visible'});
  await line.evaluate(el => { el.value = 'changed'; });
  await clickWarning(78, true);
  await row(6,'stale');
  assert.equal(await line.inputValue(), 'changed');
  await clickWarning(58);
  console.log('PASS changed field prevents approved redaction from inserting into stale text');

  await paste('🧪'.repeat(4200));
  await until(() => events()[6]?.warned === 1, 'scanner refusal');
  assert.equal(events()[6].health, 'scanner_error');
  assert.equal(await field.inputValue(), 'Contact [REDACTED]');
  await clickWarning(58);
  console.log('PASS scanner UTF-8 limit refusal, no insertion, warning recorded');
  await paste('harmless', page.locator('#excluded'));
  assert.equal(await page.locator('#excluded').inputValue(), 'harmless');
  assert.equal(events().length, 7);
  console.log('PASS password input excluded');

  // Chrome requires normal unpacked extension developer mode for reload.
  // Only use the temporary test profile, never a user's running profile.
  const manager = await context.newPage();
  await manager.goto('chrome://extensions/');
  const developerMode = manager.getByRole('switch', {name:'Developer mode'});
  if ((await developerMode.getAttribute('aria-checked')) !== 'true') await developerMode.click();
  const worker = context.serviceWorkers()[0];
  await worker.evaluate(() => { globalThis.beforeRestart = true; });
  await manager.getByRole('button', {name:'Reload', exact:true}).click();
  await until(async () => {
    const active = context.serviceWorkers()[0];
    return active && await active.evaluate(() => !globalThis.beforeRestart && !!chrome.runtime.id).catch(() => false);
  }, 'new extension worker context');
  await manager.close();
  await page.bringToFront();
  await page.reload();
  await paste(marker);
  await clickWarning(190);
  await row(8,'cancelled');
  console.log('PASS extension reload plus page reload');
  await context.close();
  await open();
  await paste(marker);
  await clickWarning(190);
  await row(9,'cancelled');
  console.log('PASS browser restart, same profile and database');

  await paste('password=fixture-only');
  await clickWarning(78);
  await row(10, 'sanitized');
  assert.equal(await field.inputValue(), 'password=[REDACTED]');
  assert.equal(events()[9].category, 'password');
  console.log('PASS password assignment, exact value replaced');

  await paste('x'.repeat(16385));
  await until(() => events()[10]?.warned === 1, 'oversize receipt');
  assert.equal(events()[10].health, 'unsupported');
  await clickWarning(58);
  assert.equal(await field.inputValue(), 'password=[REDACTED]');
  console.log('PASS oversize rejected before native text transfer');

  const other = createServer((req, res) => res.writeHead(200, {'Content-Type':'text/html'})
    .end('<textarea id="field"></textarea>'));
  await new Promise(resolve => other.listen(0, '127.0.0.1', resolve));
  try {
    const different = 'http://127.0.0.1:' + other.address().port;
    await context.grantPermissions(['clipboard-write'], {origin:different});
    await page.goto(different);
    await paste('out of scope');
    assert.equal(await field.inputValue(), 'out of scope');
    assert.equal(events().length, 11);
    console.log('PASS other loopback port excluded, ordinary paste preserved');
  } finally { other.close(); }
  await page.goto(url);
  const lock = new DatabaseSync(dbPath);
  try {
    lock.exec('BEGIN EXCLUSIVE');
    await paste(safe);
    await panel.waitFor({state:'visible'});
    assert.equal(await field.inputValue(), '');
    await clickWarning(58);
  } finally { lock.close(); }
  assert.equal(events().length, 11);
  console.log('PASS database locked, no unlogged allow');

  assert(first.detector.includes('airlock/') && first.detector.includes('presidio/'));
  await paste('🔐 सुरक्षित ' + token + ' / ' + marker + ' 🚀');
  await clickWarning(78);
  await row(12, 'sanitized');
  assert.equal(await field.inputValue(), '🔐 सुरक्षित [REDACTED] / [REDACTED] 🚀');
  const combined = events()[11];
  assert(combined.detector.includes('gitleaks/github-pat'));
  assert(combined.detector.includes('presidio/OfflineEmail'));
  assert(combined.detector.includes('airlock/'));
  const checkDb = new DatabaseSync(dbPath, {readOnly:true});
  assert.equal(checkDb.prepare('SELECT verification FROM checks WHERE id=?').get(combined.id).verification, 'verified');
  checkDb.close();
  console.log('PASS multi-engine Unicode masking and verified receipt', JSON.stringify(combined));
  await field.selectText();
  await paste('previous '.repeat(1200));
  await paste('Latest 🪴');
  await row(14, 'inserted');
  assert.equal(events()[12].enforcement, 'stale');
  assert.equal(await field.inputValue(), 'Latest 🪴');
  console.log('PASS rapid pastes, stale response discarded');
  await paste('old page '.repeat(1300));
  await page.goto(url);
  await until(() => events().length === 15, 'navigation record');
  await paste('new document');
  await row(16, 'inserted');
  assert.equal(await field.inputValue(), 'new document');
  assert(!received.some(e => e.value?.includes('old page ')));
  console.log('PASS navigation during scan, no cross-document edit');
  await page.reload();
  let total = 16;
  await paste('Contact ' + marker + '. Password Violet-moon91.');
  await panel.waitFor({state:'visible'});
  await until(() => events().at(-1)?.warned === 1 && events().length === total+1, 'refusal receipt');
  const refused = events().at(-1);
  assert.equal(refused.decision,'block');
  assert.equal(refused.can_sanitize,0);
  assert.equal(await field.inputValue(),'');
  await clickWarning(58);
  await row(++total,'cancelled');
  assert.equal(await field.inputValue(),'');
  console.log('PASS partial disclosure refused before insertion, no replacement eligible');
  if (qualified) {
    total=await qualify(total);
    await page.reload();
    await page.bringToFront();
    await page.waitForTimeout(250);
    resources(0);
  }
  if (process.argv.includes('--measure')) {
    const allowed = [], blocked = [];
    const n = qualified ? 160 : 100;
    for (let i = 0; i < n; i++) {
      await field.selectText();
      const value = safe + ' ' + i;
      const startAllow = await paste(value);
      await field.evaluate((el, expected) => new Promise(resolve => {
        if (el.value === expected) return resolve();
        const timer = setTimeout(() => resolve(), 5000);
        el.addEventListener('input', () => { clearTimeout(timer); resolve(); }, {once:true});
      }), value);
      allowed.push(performance.now() - startAllow);
      assert.equal(await field.inputValue(), value);
      await row(++total, 'inserted');
      const startBlock = await paste(marker);
      await panel.waitFor({state:'visible'});
      blocked.push(performance.now() - startBlock);
      assert.equal(await field.inputValue(), value);
      await clickWarning(190);
      await row(++total, 'cancelled');
      if (qualified && (i+1)%40===0) resources(2*(i+1));
    }
    for (const [label, samples] of [['allow to input', allowed], ['block to visible panel', blocked]]) {
      console.log(label, 'ms samples', JSON.stringify(samples.map(t => Math.round(t))));
      samples.sort((a,b) => a-b);
      const percentile = p => Math.round(samples[Math.ceil(p*samples.length)-1]);
      console.log(label, 'n', n, 'p50/p95/p99 ms', percentile(.50), percentile(.95), percentile(.99),
        'max ms', Math.round(samples.at(-1)));
    }
    await page.reload();
  }
  await context.close();
  if (qualified) {
    await delay(1200);
    const left=resources('closed');
    assert(!Object.keys(left).length);
  }
  // Force a real deadline using a separate fixture policy and unmodified engines.
  const config = join(folder, 'policy.json');
  const standard = JSON.parse(readFileSync(config, 'utf8'));
  writeFileSync(config, JSON.stringify({...standard, timeout_ms: 1}));
  await open();
  await paste('deadline check '.repeat(900));
  await panel.waitFor({state:'visible'});
  total++;
  await until(() => events().at(-1)?.warned === 1 && events().length === total, 'timeout receipt');
  assert.equal(events().at(-1).health, 'timeout');
  assert.equal(events().at(-1).decision, 'unable_to_verify');
  assert.equal(await field.inputValue(), '');
  console.log('PASS actual detector timeout, unable to verify, no insertion');
  await context.close();
  writeFileSync(config, JSON.stringify(standard));
  await open();
  await paste(safe);
  const progress = page.locator('airlock-progress');
  await progress.waitFor({state:'visible'});
  const rect = await progress.boundingBox();
  await page.mouse.click(rect.x+55, rect.y+rect.height-36);
  await row(++total, 'cancelled');
  assert.equal(await field.inputValue(), '');
  console.log('PASS explicit cancellation during cold startup, late allow ignored');
  await context.close();
  registration('unregister');
  installed = false;
  await open();
  await paste(safe);
  await panel.waitFor({state:'visible'});
  assert.equal(await field.inputValue(), '');
  assert.equal(events().length, total);
  console.log('PASS native host absent, warning shown, no insertion or fabricated event');
  if (qualified) {
    const health=await dashboard();
    await health.locator('#state').getByText('Unavailable').waitFor();
    console.log('PASS dashboard reports missing host',await health.locator('#help').textContent());
  }
  await context.close();
  for (const canary of [marker, 'fixture-only', token, 'deadline check ', 'LabNeverLive', 'Violet-moon91']) {
    assert(!JSON.stringify(received).includes(canary));
    assert(!logs.join('').includes(canary));
    assert(!readFileSync(dbPath).includes(canary));
  }
  const bypass=received.filter(e=>e.kind==='paste').map(e=>e.value);
  assert.deepEqual(bypass, qualified ? ['unprotected control','safe login excluded'] : []);
  console.log('PASS only expected disabled and excluded paste controls',bypass.length);
  assert(!readFileSync(dbPath).includes(safe));
  assert.equal(new Set(events().map(r => r.id)).size, total);
  console.log('PASS receiver POSTs:', received.length, 'blocked marker occurrences: 0, page console and SQLite canary checks clean');
  console.log('PASS database events:', events().length, 'unique IDs:', new Set(events().map(r => r.id)).size);
  if(qualified) {
    console.log('Observations from page capture and bubble listeners',observed.length);
    assert(observed.length>0);
    registration('install'); installed=true;
    await open();
    const admin=await dashboard();
    await admin.getByText('Ready',{exact:true}).waitFor();
    admin.on('dialog',d=>d.accept());
    await admin.locator('#keep').selectOption('100');
    await admin.getByText('Apply',{exact:true}).click();
    await until(()=>events().length===Math.min(total,100),'retention applied');
    await admin.locator('#clear').click();
    await until(()=>events().length===0,'history cleared');
    const db=new DatabaseSync(dbPath,{readOnly:true});
    assert.equal(db.prepare('select count(*) n from checks').get().n,0);
    db.close();
    console.log('PASS confirmed history retention and deletion, no orphaned checks');
  }
} finally {
  server.close();
  await context?.close().catch(() => {});
  if (installed) registration('unregister');
  rmSync(folder, {recursive:true, force:true, maxRetries:5, retryDelay:250});
}
