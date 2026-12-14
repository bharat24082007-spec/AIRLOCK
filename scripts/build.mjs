import { readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createHash, createPublicKey } from 'node:crypto';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

export function build(out = 'dist', test = null) {
  const manifest = JSON.parse(readFileSync('extension/manifest.json', 'utf8'));
  const der = Buffer.from(manifest.key, 'base64');
  const publicKey = createPublicKey({key: der, format: 'der', type: 'spki'});
  const id = createHash('sha256').update(der).digest('hex').slice(0,32)
    .replace(/./g, digit => String.fromCharCode(97 + parseInt(digit,16)));
  if (!der.equals(publicKey.export({type:'spki', format:'der'})) ||
      id !== 'nbdhakpclohjibjoenceeobmlnocbhap') throw Error('Unexpected extension public key');
  let origin = 'https://chatgpt.com';
  let host = 'org.airlock.paste';
  if (test) {
    if (!/^[a-f0-9]{16}$/.test(test.id) || !Number.isInteger(test.port) ||
        test.port < 1024 || test.port > 65535) throw Error('Invalid fixture');
    origin = 'http://127.0.0.1:' + test.port;
    host += '.test_' + test.id;
    manifest.name = 'AIRLOCK isolated fixture';
    manifest.content_scripts[0].matches = ['http://127.0.0.1/*'];
  }
  execFileSync(process.execPath, ['node_modules/typescript/bin/tsc', '--outDir', out],
    { stdio: 'inherit' });
  for (const name of ['content', 'worker']) {
    const file = resolve(out, name + '.js');
    const config = JSON.stringify({origin, host});
    writeFileSync(file, '"use strict";\nconst CONFIG = ' + config + ';\n' + readFileSync(file, 'utf8'));
  }
  writeFileSync(resolve(out, 'manifest.json'), JSON.stringify(manifest, null, 2));
}
if (import.meta.url === pathToFileURL(process.argv[1]).href) build();
