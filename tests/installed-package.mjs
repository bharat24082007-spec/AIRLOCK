// Stock extension and installed hosts, with a synthetic page served at the configured origin.
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { mkdtemp } from 'node:fs/promises';
import { createServer } from 'node:http';
import { join, resolve } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';

const [, , installed, privateOutput, channel] = process.argv;
assert(installed && privateOutput && ['chromium', 'msedge'].includes(channel));
const extension = join(resolve(installed), 'extension');
const output = resolve(privateOutput);
const extensionURL = 'chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/';
const origin = 'https://chatgpt.com';
const pageURL = origin + '/airlock-apex-controlled';
const marker = 'apex-clipboard-synthetic@example.invalid';
const healthyText = 'AIRLOCK synthetic receiver control';
const file = Buffer.from('AIRLOCK synthetic local export fixture.\n');
const received = [];
const html = `<!doctype html><meta charset="utf-8"><title>AIRLOCK controlled receiver</title>
<div id="thread-bottom-container"><textarea id="prompt-textarea"></textarea></div>
<script>
const field = document.querySelector('#prompt-textarea');
field.addEventListener('input', event => fetch(location.pathname, {
  method: 'POST', body: event.target.value ?? event.target.textContent
}));
</script>`;

const server = createServer(async (request, response) => {
  if (request.method !== 'POST' || request.url !== '/receiver') return response.writeHead(404).end();
  let body = '';
  for await (const part of request) {
    body += part;
    if (body.length > 32768) return response.writeHead(413).end();
  }
  received.push({ control: body === healthyText, marked: body.includes(marker) });
  response.writeHead(204).end();
});
await new Promise(resolveListening => server.listen(0, '127.0.0.1', resolveListening));
const loopback = `http://127.0.0.1:${server.address().port}/receiver`;

async function until(check) {
  const deadline = Date.now() + 35000;
  while (Date.now() < deadline) {
    if (await check()) return;
    await delay(70);
  }
  throw Error('Timed out waiting for installed package evidence');
}

const database = join(process.env.LOCALAPPDATA, 'AIRLOCK-Launchpad', 'events.sqlite');
function count(decision, enforcement, warned = false) {
  if (!existsSync(database)) return 0;
  const db = new DatabaseSync(database, { readOnly: true, timeout: 1000 });
  try {
    if (!db.prepare("SELECT 1 FROM sqlite_schema WHERE type = 'table' AND name = 'events'").get()) return 0;
    const where = warned ? ' AND warned = 1' : '';
    return db.prepare('SELECT COUNT(*) AS n FROM events WHERE decision = ? AND enforcement = ?' + where)
      .get(decision, enforcement).n;
  } finally {
    db.close();
  }
}

let context;
try {
  const profile = await mkdtemp(join(output, channel + '-'));
  const open = async () => {
    context = await chromium.launchPersistentContext(profile, {
      channel, headless: true, chromiumSandbox: true, serviceWorkers: 'allow',
      ignoreDefaultArgs: ['--disable-extensions'],
      args: ['--load-extension=' + extension, '--no-proxy-server',
        '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost'],
      viewport: { width: 1100, height: 760 },
    });
    await context.route(/^https?:\/\//, async route => {
      const request = route.request();
      if (request.url() !== pageURL) return route.abort();
      if (request.method() === 'GET') return route.fulfill({ contentType: 'text/html', body: html });
      if (request.method() !== 'POST') return route.abort();
      const response = await fetch(loopback, { method: 'POST', body: request.postData() ?? '' });
      await route.fulfill({ status: response.status });
    });
    await context.grantPermissions(['clipboard-write'], { origin });
    const page = context.pages()[0];
    await page.goto(extensionURL + 'popup.html');
    assert.equal(await page.evaluate(() => chrome.runtime.getManifest().version_name), '0.16.0-dev');
    await page.goto(pageURL);
    return page;
  };

  let page = await open();
  const paste = async value => {
    await page.locator('#prompt-textarea').focus();
    await page.evaluate(text => navigator.clipboard.writeText(text), value);
    const started = performance.now();
    await page.keyboard.press('Control+v');
    return started;
  };
  const control = async () => {
    const prior = count('allow', 'inserted');
    const requests = received.length;
    const started = await paste(healthyText);
    await until(async () => await page.locator('#prompt-textarea').inputValue() === healthyText);
    const fieldMs = Math.round(performance.now() - started);
    await until(() => count('allow', 'inserted') === prior + 1 && received.length === requests + 1);
    assert.deepEqual(received.at(-1), { control: true, marked: false });
    return fieldMs;
  };
  const firstMs = await control();
  const requestCount = received.length;
  const cancelled = count('block', 'cancelled');
  const warning = () => page.locator('airlock-warning');
  const dismiss = async offset => {
    await warning().waitFor();
    const box = await warning().boundingBox();
    await page.mouse.click(box.x + offset, box.y + box.height - 36);
    await warning().waitFor({ state: 'detached' });
  };
  const started = await paste(marker);
  await warning().waitFor();
  const blockMs = Math.round(performance.now() - started);
  await dismiss(190);
  await until(() => count('block', 'cancelled') === cancelled + 1);
  assert.equal(await page.locator('#prompt-textarea').inputValue(), healthyText);
  assert.equal(received.length, requestCount);
  const failed = count('error', 'blocked', true);
  await paste('🧪'.repeat(4200));
  await warning().waitFor();
  await until(() => count('error', 'blocked', true) === failed + 1);
  await dismiss(58);
  assert.equal(received.length, requestCount);
  assert.equal(await page.locator('#prompt-textarea').inputValue(), healthyText);
  console.log(channel, context.browser().version(), { firstMs, blockMs, clipboard: 'passed' });

  const admin = await context.newPage();
  await admin.goto(extensionURL + 'activity.html');
  const version = await admin.evaluate(() => chrome.runtime.getManifest().version_name);
  assert.equal(version, '0.16.0-dev');
  await page.bringToFront();
  const opening = context.waitForEvent('page');
  assert.equal(await admin.evaluate(() => chrome.runtime.sendMessage({ op: 'gate-open' })), true);
  const picker = await opening;
  await picker.locator('#gate-state').filter({ hasText: 'Ready' }).waitFor();
  assert.match(await picker.locator('#boundary').textContent(), /Local export only/);
  const choosing = picker.waitForEvent('filechooser');
  await picker.locator('#source-files').click();
  await (await choosing).setFiles({ name: 'apex-synthetic.txt', mimeType: 'text/plain', buffer: file });
  await picker.locator('#gate-state').filter({ hasText: 'Waiting for decision' }).waitFor({ timeout: 65000 });
  await picker.getByLabel(/Include this/).check();
  await picker.locator('#confirmed').check();
  await picker.locator('#gate-approve').click();
  const download = picker.waitForEvent('download');
  await picker.locator('#gate-save').click();
  assert.deepEqual(readFileSync(await (await download).path()), file);
  assert.equal(received.length, requestCount);
  const browserState = await admin.evaluate(async () => JSON.stringify({
    local: await chrome.storage.local.get(null), session: await chrome.storage.session.get(null),
  }));
  assert(!browserState.includes(marker));
  console.log(channel, { version, file: 'exact local export', receiverRequestsDuringFileApproval: 0 });

  await context.close();
  page = await open();
  const reconnectMs = await control();
  assert(received.every(record => record.marked === false));
  for (const suffix of ['', '-wal']) {
    let content;
    try { content = readFileSync(database + suffix); }
    catch (error) { if (suffix && error.code === 'ENOENT') continue; throw error; }
    assert(!content.includes(marker));
  }
  console.log(channel, { reconnectMs, receiverRequests: received.length, blockedMarkers: 0 });
} finally {
  try { await context?.close(); }
  finally { await new Promise(resolveClosed => server.close(resolveClosed)); }
}
