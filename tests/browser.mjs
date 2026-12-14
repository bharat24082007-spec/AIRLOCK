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
async function clickWarning(offset) {
  await panel.waitFor({state:'visible'});
  const box = await panel.boundingBox();
  await page.mouse.click(box.x + offset, box.y + box.height - 36);
  await panel.waitFor({state:'detached'});
}
const marker = 'sample-private-38@example.invalid';
const token = 'ghp_' + 'a1B2c3D4e5F6g7H8i9'.repeat(2);
const safe = 'Hello from the local clipboard';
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
    await page.screenshot({path:'evidence/phase1/blocked.png'});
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
  await paste('benign race', line);
  await line.evaluate(el => { el.value = 'changed'; });
  await row(6,'stale');
  assert.equal(await line.inputValue(), 'changed');
  await clickWarning(58);
  console.log('PASS changed field prevents delayed insertion');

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
  assert.equal(await field.inputValue(), '[REDACTED]');
  assert.equal(events()[9].category, 'password');
  console.log('PASS password assignment, entire payload replaced');

  await paste('x'.repeat(16385));
  await until(() => events()[10]?.warned === 1, 'oversize receipt');
  assert.equal(events()[10].health, 'unsupported');
  await clickWarning(58);
  assert.equal(await field.inputValue(), '[REDACTED]');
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
  if (process.argv.includes('--measure')) {
    const allowed = [], blocked = [];
    const n = 100;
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
  await context.close();
  for (const canary of [marker, 'fixture-only', token, 'deadline check ']) {
    assert(!JSON.stringify(received).includes(canary));
    assert(!logs.join('').includes(canary));
    assert(!readFileSync(dbPath).includes(canary));
  }
  assert(!received.some(e => e.kind === 'paste'));
  assert(!readFileSync(dbPath).includes(safe));
  assert.equal(new Set(events().map(r => r.id)).size, total);
  console.log('PASS receiver POSTs:', received.length, 'blocked marker occurrences: 0, page console and SQLite canary checks clean');
  console.log('PASS database events:', events().length, 'unique IDs:', new Set(events().map(r => r.id)).size);
} finally {
  server.close();
  await context?.close().catch(() => {});
  if (installed) registration('unregister');
  rmSync(folder, {recursive:true, force:true, maxRetries:5, retryDelay:250});
}
