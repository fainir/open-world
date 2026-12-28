// The two full screen buttons are there when the browser can do it, and gone when it cannot (every iPhone).
// python qa/local.py   (the real game, no flags)
// PLAYWRIGHT_MODULE=<Playwright entry> node qa/check-full-screen.mjs <base-url>
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';

const origin=new URL(process.argv[2]).origin;
assert.equal(new URL(origin).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader']});
try{
  for(const able of [true,false]){
    const context=await browser.newContext({viewport:{width:812,height:375},isMobile:true,hasTouch:true}),errors=[];
    await context.addInitScript(able=>{
      try{localStorage.setItem('openworld.analytics.v1','off')}catch{}
      for(const name of ['fullscreenEnabled','webkitFullscreenEnabled'])Object.defineProperty(Document.prototype,name,{configurable:true,get:()=>able});
    },able);
    const page=await context.newPage();page.setDefaultTimeout(60000);page.on('pageerror',e=>errors.push(e.message));
    await page.goto(origin+'/');
    const shown=async(scope,id)=>{const box=await scope.locator(id).boundingBox();return !!box&&box.width>=44&&box.height>=44};
    assert.equal(await shown(page,'#ow-fs-btn'),able,`the button in the corner of the page, full screen ${able?'possible':'not possible'}`);
    const game=page.frameLocator('#ow-game');
    await game.locator('body.playing').waitFor(); // the home page starts its game by itself
    assert.equal(await shown(game,'#btn-pause'),true,'the pause button is always there');
    assert.equal(await shown(game,'#btn-fs'),able,`the button in the game, full screen ${able?'possible':'not possible'}`);
    assert.deepEqual(errors,[]);
    await context.close();
  }
  console.log('Full screen: both buttons are there when the browser can do it and gone when it cannot; pause stays.');
}finally{await browser.close()}
