import { chromium } from 'playwright';
import { resolve } from 'node:path';

export async function launch(profile, extension) {
  const dir = resolve(extension);
  return chromium.launchPersistentContext(profile, {
    channel: 'chromium', headless: true, chromiumSandbox: true,
    ignoreDefaultArgs: ['--disable-extensions'],
    args: ['--load-extension=' + dir],
    viewport: {width: 1100, height: 760},
  });
}
