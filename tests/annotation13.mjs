import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';

if (!process.argv[2]) throw Error('Provide a new private output directory');
const directory = resolve(process.argv[2]);
await mkdir(directory);
const packet = resolve(directory, 'packet.jsonl');
const example = '\uFEFF' + JSON.stringify({id: 'fixture-1', language: 'en',
  text: '🔬 synthetic password: loom example\u2028An unrelated label'}) + '\n';
await writeFile(packet, example);

const browser = await chromium.launch({channel: 'chromium', headless: true});
try {
  for (const reviewer of ['test-a', 'test-b']) {
    const page = await browser.newPage({acceptDownloads: true});
    await page.goto(pathToFileURL(resolve('research/annotate13.html')).href);
    await page.locator('#packet').setInputFiles(packet);
    const selection = await page.locator('#source').evaluate(node => {
      node.setSelectionRange(23, 35);
      return node.value.slice(node.selectionStart, node.selectionEnd);
    });
    assert.equal(selection, 'loom example');
    await page.locator('#category').selectOption('assignment');
    await page.getByRole('button', {name: 'Add selected span'}).click();
    await page.locator('#presence').selectOption('present');
    await page.locator('#confidence').selectOption('high');
    await page.locator('#evidence').fill('A fictitious assignment provides the context.');
    page.once('dialog', dialog => dialog.dismiss());
    await page.locator('#packet').setInputFiles({name: 'another.jsonl', mimeType: 'application/json',
      buffer: Buffer.from(JSON.stringify({id: 'other', language: 'en', text: 'Other packet'}))});
    assert.match(await page.locator('#source').inputValue(), /loom example/);
    assert.equal(await page.locator('#presence').inputValue(), 'present');
    await page.locator('#reviewer').fill(reviewer);
    await page.locator('#competence').selectOption({label: 'Fluent daily use'});
    await page.locator('#consent').check();
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', {name: 'Save and export submission'}).click(),
    ]);
    const file = resolve(directory, reviewer + '.json');
    await download.saveAs(file);
    const result = JSON.parse(await readFile(file, 'utf8'));
    assert.equal(result.packet_sha256, createHash('sha256').update(example).digest('hex'));
    assert.deepEqual(result.answers[0].spans, [{start: 22, end: 34, category: 'assignment'}]);
    await page.close();
  }
  console.log('PASS offline packet, separate exports, byte digest and non-BMP character offsets');
} finally {
  await browser.close();
}
