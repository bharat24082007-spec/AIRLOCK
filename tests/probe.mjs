// Clean public navigation only. No credentials, editing, or permission prompts.
import { launch } from './launch.mjs';
import { build } from '../scripts/build.mjs';
build();
for (const url of ['https://chatgpt.com/','https://gemini.google.com/','https://claude.ai/','https://mail.google.com/']) {
  const context=await launch('', 'dist');
  try {
    const page=context.pages()[0];
    const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:30000});
    const origin=new URL(page.url()).origin;
    const fields=page.locator('textarea:visible,div[contenteditable=true]:visible');
    if (origin===new URL(url).origin && response?.ok()) await fields.first().waitFor({timeout:5000}).catch(()=>{});
    console.log(JSON.stringify({url,at:new Date().toISOString(),version:context.browser().version(),
      status:response?.status,origin:new URL(page.url()).origin,title:(await page.title()).slice(0,100),
      visibleCandidates:await fields.count()}));
  } catch(error) {
    console.log(url,'unavailable',error.name,error.message.match(/net::[A-Z_]+/)?.[0] || 'timeout or page error');
  } finally { await context.close(); }
}
