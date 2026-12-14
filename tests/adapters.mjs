// Isolated DOM component tests. The injected argument is a unit-test origin, never a site navigation.
import { chromium } from 'playwright';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const browser=await chromium.launch({channel:'chromium',chromiumSandbox:true});
try {
  const page=await browser.newPage();
  const code=readFileSync('dist/adapters.js','utf8');
  const listener=readFileSync('dist/content.js','utf8');
  const guards=listener.slice(listener.indexOf('const LIMIT'),listener.indexOf('if (location.origin === CONFIG.origin'));
  await page.addScriptTag({content:'window.unit=function(location){const CONFIG={origin:location.origin,test:false};'+code+
    guards+'; return inspectAdapter();}'});
  const samples={
    'https://chatgpt.com':'<form><textarea id="mobile-composer-prompt"></textarea><button data-testid="send-button">Submit</button></form>',
    'https://gemini.google.com':'<rich-textarea><div class="ql-editor" contenteditable="true">a</div></rich-textarea>',
    'https://claude.ai':'<div contenteditable="true" data-testid="chat-input">a</div>',
    'https://mail.google.com':'<div role="dialog"><div contenteditable="true" role="textbox" aria-label="Message Body">a</div></div>'
  };
  for(const [origin,html] of Object.entries(samples)) {
    await page.setContent('<input><textarea></textarea>'+html);
    const observed=await page.evaluate(origin=>{
      const start=performance.now();
      let coverage;
      for(let i=0;i<100;i++) coverage=unit({origin,pathname:'/'});
      return {coverage,meanMs:(performance.now()-start)/100};
    },origin);
    const {coverage:c}=observed;
    assert(c.initialized && c.editor && c.count===1 && c.submit===(c.app==='ChatGPT'));
    assert(!(await page.evaluate(origin=>unit({origin,pathname:'/login'}).editor,origin)));
    assert(!(await page.evaluate(origin=>unit({origin:origin+'.invalid',pathname:'/'}).initialized,origin)));
    await page.setContent(html+html);
    assert(!(await page.evaluate(origin=>unit({origin,pathname:'/'}).editor,origin)));
    console.log('PASS controlled DOM only',c.app,'selection, auth exclusion, lookalike and ambiguity. Mean discovery ms',observed.meanMs);
  }
} finally {await browser.close();}
