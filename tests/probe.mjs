// Public UI feasibility only. No sign-in, draft, clipboard access or submission.
import { launch } from './launch.mjs';
import { build } from '../scripts/build.mjs';

build();
const context = await launch('', 'dist');
try {
  const page = context.pages()[0];
  const response = await page.goto('https://chatgpt.com/', {waitUntil: 'domcontentloaded', timeout: 30000});
  const composer = page.locator('div#prompt-textarea[contenteditable=true],textarea:visible').first();
  await composer.waitFor({state: 'visible', timeout: 12000}).catch(() => {});
  console.log(JSON.stringify({
    version: context.browser().version(), status: response?.status, origin: new URL(page.url()).origin,
    title: await page.title(), composerVisible: await composer.isVisible(),
    promptDivVisible: await page.locator('div#prompt-textarea[contenteditable=true]').first().isVisible()
  }));
} catch (error) {
  console.log('Navigation unavailable', error.name, error.message.match(/net::[A-Z_]+/)?.[0] || 'timeout or page error');
} finally {
  await context.close();
}
