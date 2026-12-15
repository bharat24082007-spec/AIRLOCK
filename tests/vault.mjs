import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {existsSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {DatabaseSync} from 'node:sqlite';
import {setTimeout as delay} from 'node:timers/promises';
import {launch} from './launch.mjs';
import {build} from '../scripts/build.mjs';

const id = randomBytes(8).toString('hex');
const folder = join(process.env.LOCALAPPDATA, 'AIRLOCK-test-'+id);
assert(!existsSync(folder));
const base = 'chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/';
const extension = join(folder,'extension');
const path = '/'+randomBytes(16).toString('hex');
const received = [];
const server = createServer(async (req,res) => {
  if (req.url !== path || req.headers.host !== '127.0.0.1:'+port) return res.writeHead(404).end();
  if (req.method === 'POST' && req.headers.origin === origin) {
    const chunks = [];
    let bytes = 0;
    for await (const chunk of req) {
      bytes += chunk.length;
      if (bytes > 16384) return res.writeHead(413).end();
      chunks.push(chunk);
    }
    received.push(Buffer.concat(chunks));
    return res.writeHead(204).end();
  }
  if (req.method !== 'GET') return res.writeHead(405).end();
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}).end(
    '<label>Website editor<textarea></textarea></label><script>const draft = document.querySelector("textarea");'+
    'let timer; draft.addEventListener("input",()=>{clearTimeout(timer);'+
    'timer=setTimeout(()=>fetch(location.pathname,{method:"POST",body:draft.value}),125);});</script>');
});
await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
const port = server.address().port;
const origin = 'http://127.0.0.1:'+port;
const register = op => execFileSync('python',['-I','-B','scripts/register.py',op,
  '--fixture',id,'--port',String(port)],{stdio:'pipe'});
let context, installed = false;
const waitFor = async predicate => {
  for (let i=0; i<400; i++) {
    if (await predicate()) return;
    await delay(25);
  }
  throw new Error('Controlled receiver did not reach the expected count. Events: '+received.length);
};
const sensitive = 'Quilt-orbit-café';
const original = 'Invented 🧪 notes\n'+sensitive+' / '+sensitive+'\nReady 206';
const expected = original.replaceAll(sensitive,'[REDACTED]');
try {
  register('install');
  installed = true;
  build(extension,{id,port});
  context = await launch(join(folder,'profile'),extension);
  await context.grantPermissions(['clipboard-read']);
  const site = context.pages()[0];
  await site.goto(origin+path);
  const website = site.locator('textarea');
  const control = 'Synthetic ordinary autosave control 3206';
  await website.fill(control);
  await waitFor(() => received.length===1);
  assert.deepEqual(received[0],Buffer.from(control));
  await website.selectText();
  await site.keyboard.press('Control+c');

  const composer = await context.newPage();
  const network = [];
  const errors = [];
  composer.on('request',r=>{if (/^https?:/.test(r.url())) network.push(r.url())});
  composer.on('pageerror',() => errors.push('page error'));
  await composer.goto(base+'vault.html');
  const status = composer.locator('#status');
  async function state(text,timeout=30000) {
    try { await status.filter({hasText:text}).waitFor({timeout}); }
    catch { throw new Error('Expected status '+text+'; observed '+await status.innerText()); }
  }
  const draft = composer.locator('#draft');
  const click = id => composer.locator('#'+id).click();
  await state('Local composer ready');
  console.log('Chromium',context.browser()?.version() ?? (await composer.context().newCDPSession(composer).then(
    session=>session.send('Browser.getVersion'))).product);

  await draft.focus();
  await composer.keyboard.press('Control+v');
  assert.equal(await draft.inputValue(),control);
  assert.equal(received.length,1);

  async function designate() {
    await draft.fill(original);
    const start = original.indexOf(sensitive);
    await draft.evaluate((element,[a,b])=>element.setSelectionRange(a,b),[start,start+sensitive.length]);
    await click('designate');
    await state('The value is required');
    await click('matches');
    await state('2 exact occurrences');
    await click('select-all');
    await state('Selected ranges updated');
  }
  async function verify() {
    await click('preview');
    await state('Candidate ready');
    assert.equal(await composer.locator('#candidate').inputValue(),expected);
    await click('verify');
    await state('Selected removals verified');
  }
  async function approve() {
    const ack = composer.locator('#ack');
    if (await ack.isVisible()) await ack.check();
    await click('approve');
    await state('Approved for one handoff');
  }

  const started = performance.now();
  const provider = 'ghp_' + 'a1B2c3D4e5F6g7H8i9'.repeat(2);
  const mail = 'composer-dummy@example.invalid';
  await draft.fill('my password is LocalDraftSynthetic!21\n'+provider+' '+mail);
  await click('scan');
  await state('All three detectors completed');
  const sources = await composer.locator('#findings').innerText();
  for (const engine of ['gitleaks/','presidio/','airlock/']) assert(sources.includes(engine));
  const cold = performance.now()-started;
  await draft.fill(original);
  const warm = [];
  for (let i=0;i<8;i++) {
    const now = performance.now();
    await click('scan');
    await state('All three detectors completed');
    warm.push(Math.round(performance.now()-now));
  }
  await designate();
  await verify();
  await composer.locator('#candidate').selectText();
  await composer.keyboard.press('Control+c');
  assert.equal(await composer.evaluate(()=>navigator.clipboard.readText()),control);
  await approve();
  await draft.fill(original+' changed');
  assert(await composer.locator('#copy').isDisabled());
  assert.equal(await composer.locator('#candidate').inputValue(),'');
  await designate();
  await verify();
  await approve();
  await composer.locator('#target').fill('uncommitted local value');
  assert(await composer.locator('#copy').isDisabled());
  assert.equal(await composer.locator('#candidate').inputValue(),'');

  await click('clear');
  await state('Draft cleared');
  await designate();
  await verify();
  await approve();
  await click('copy');
  await state('Reviewed text copied.');
  assert.equal((await composer.evaluate(()=>navigator.clipboard.readText())).replaceAll('\r\n','\n'),expected);
  assert(await composer.locator('#copy').isDisabled());
  assert.equal(received.length,1);
  const copied = (await composer.evaluate(()=>navigator.clipboard.readText())).replaceAll('\r\n','\n');
  await site.bringToFront();
  await website.fill(copied);
  await waitFor(() => received.length>=2);
  assert.equal(received.length,2);
  assert.deepEqual(received[1],Buffer.from(expected));

  await composer.bringToFront();
  await designate();
  await verify();
  await approve();
  const output = composer.waitForEvent('download');
  await click('save');
  const file = await output;
  assert.equal(file.suggestedFilename(),'AIRLOCK-reviewed.txt');
  assert.deepEqual(readFileSync(await file.path()),Buffer.from(expected));
  await state('Browser save requested.');

  await designate();
  await verify();
  await approve();
  const receipt = composer.waitForEvent('download');
  await click('receipt');
  const metadata = JSON.parse(readFileSync(await (await receipt).path(),'utf8'));
  assert.deepEqual(Object.keys(metadata).sort(),['additional_findings','policy','selected_ranges','verification','version']);
  assert.equal(metadata.selected_ranges,2);
  assert.equal(metadata.verification,'selected_only');
  await state('Browser save requested.');

  await designate();
  await verify();
  await approve();
  await composer.evaluate(() => Object.defineProperty(navigator.clipboard,'writeText',
    {configurable:true,value:()=>Promise.reject(new DOMException('fixture failure','NotAllowedError'))}));
  await click('copy');
  await state('Handoff failed');
  assert(await composer.locator('#copy').isDisabled());
  await composer.evaluate(() => {delete navigator.clipboard.writeText});
  await designate();
  await verify();
  await approve();
  await composer.evaluate(() => {URL.createObjectURL = ()=>{throw new Error('fixture failure')}});
  await click('save');
  await state('Handoff failed');
  await click('clear');
  await state('Draft cleared');
  assert.equal(await draft.inputValue(),'');
  await draft.focus();
  await composer.keyboard.press('Control+z');
  assert.equal(await draft.inputValue(),'');

  const policy = join(folder,'policy.json');
  const bytes = readFileSync(policy);
  const current = JSON.parse(bytes);
  await designate();
  await verify();
  await approve();
  writeFileSync(policy,JSON.stringify({...current,timeout_ms:current.timeout_ms+1}));
  await click('copy');
  await state('The scanner policy changed');
  writeFileSync(policy,bytes);
  await click('discard');
  await state('Review discarded');
  await click('clear');
  await state('Draft cleared');
  const manual = 'café e\u0301 🧪 test';
  await draft.fill(manual);
  await draft.evaluate(element => element.setSelectionRange(5,7));
  await click('mark');
  await state('Selected ranges updated');
  await click('preview');
  await state('Candidate ready');
  assert.equal(await composer.locator('#candidate').inputValue(),'café [REDACTED] 🧪 test');
  await click('verify');
  await state('A mandatory value remains');
  await draft.fill('café o\u0308 🧪 test');
  await draft.evaluate(element => element.setSelectionRange(5,7));
  await click('mark');
  await state('Selected ranges updated');
  await click('preview');
  await state('Candidate ready');
  assert.equal(await composer.locator('#candidate').inputValue(),'café [REDACTED] 🧪 test');
  await click('verify');
  await state('Selected removals verified');

  await composer.close();
  writeFileSync(policy,JSON.stringify({...current,timeout_ms:1}));
  const limited = await context.newPage();
  await limited.goto(base+'vault.html');
  await limited.locator('#status').filter({hasText:'Local composer ready'}).waitFor();
  await limited.locator('#draft').fill('ordinary text and digits '.repeat(470));
  await limited.locator('#scan').click();
  await limited.locator('#status').filter({hasText:'A required detector did not complete'}).waitFor({timeout:30000});
  assert(await limited.locator('#copy').isDisabled());
  await limited.close();
  writeFileSync(policy,bytes);
  const history = await context.newPage();
  await history.goto(base+'activity.html');
  await history.getByText('Secure Composer ·', {exact:false}).first().waitFor();
  assert.equal(received.length,2);
  assert(received.every(bytes=>!bytes.includes(sensitive)));
  assert.deepEqual(network,[]);
  assert.deepEqual(errors,[]);
  const db = join(folder,'events.sqlite');
  const store = new DatabaseSync(db,{readOnly:true});
  const rows = store.prepare("SELECT enforcement,count(*) AS n FROM events WHERE action='composer' GROUP BY enforcement").all();
  store.close();
  for (const canary of [sensitive, original, expected, provider, mail]) assert(!readFileSync(db).includes(canary));
  assert(rows.some(row=>row.enforcement==='copied' && row.n===1));
  assert(rows.some(row=>row.enforcement==='handoff_failed' && row.n===2));
  assert(!JSON.stringify(await history.evaluate(()=>chrome.storage.local.get(null))).includes(sensitive));
  assert(!JSON.stringify(await history.evaluate(()=>chrome.storage.session.get(null))).includes(sensitive));
  assert(!JSON.stringify(await history.evaluate(()=>chrome.storage.sync.get(null))).includes(sensitive));
  console.log('PASS website autosave positive control and exact post-copy manual handoff');
  console.log('PASS zero composer HTTP requests, reviewed file bytes, private receipt, stale and duplicate refusal, copy/save failure, policy change');
  console.log(JSON.stringify({automaticScans:9,coldMs:Math.round(cold),warmMs:warm,events:rows,
    websiteAutosaves:received.length,composerHttpRequests:network.length}));
} finally {
  await context?.close();
  if (installed) register('unregister');
  server.close();
  rmSync(folder,{recursive:true,force:true,maxRetries:5,retryDelay:250});
}
