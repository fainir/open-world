// The maker page and its way into the studio, against `python qa/local.py --lightweight-game --included-beta`.
// Synthetic provider only: no model call or real allowance. Start the fixture fresh for every run.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-world-maker.mjs http://127.0.0.1:PORT
import assert from 'node:assert/strict';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const phone={viewport:{width:375,height:812},isMobile:true,hasTouch:true},small={viewport:{width:320,height:640},isMobile:true,hasTouch:true},desktop={viewport:{width:1280,height:800}};
const PAGE='/ai-open-world-game-maker',SNOW='Make it snow everywhere and turn the ground white.';
async function fresh(options,saved){
 const c=await browser.newContext(options),errors=[],posts=[],external=[],addresses=[];
 await c.addInitScript(saved=>{if(window!==top)return;localStorage.setItem('openworld.analytics.v1','off');for(const [k,v] of Object.entries(saved||{}))localStorage.setItem(k,v);},saved);
 let left=null;
 await c.route('**/*',async route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base){external.push(u.hostname);return route.abort();}
  addresses.push(r.url());
  if(u.pathname==='/api/creation-allowance'&&left!==null)return route.fulfill({json:{enabled:true,remaining:left}});
  if(r.method()==='POST'&&u.pathname.startsWith('/api/'))posts.push({path:u.pathname,body:r.postData()?JSON.parse(r.postData()):null});
  return route.continue();});
 const p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));
 return {c,p,errors,posts,external,addresses,chats:()=>posts.filter(x=>x.path.startsWith('/api/chat')),left(n){left=n}};
}
const go=p=>p.getByRole('button',{name:'Make my world'}),box=p=>p.locator('#wish');
async function layout(p,label){
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,label+' horizontal overflow');
 for(const b of await p.locator('main button:visible, main a.button:visible, main nav a:visible').all()){const r=await b.boundingBox();assert.ok(r.height>=44&&r.width>=44,label+' 44px target '+(await b.textContent()));}
}
try{
for(const [width,options] of [[320,small],[375,phone],[1280,desktop]]){
 const t=await fresh(options),p=t.p;
 await p.goto(base+PAGE);await layout(p,String(width));
 if(width===375){const r=await go(p).boundingBox();assert.ok(r.y+r.height<=720,'the main button is on the first phone screen: '+(r.y+r.height));}
 for(const picture of await p.locator('.worlds img').all()){await picture.scrollIntoViewIfNeeded();await p.waitForFunction(i=>!!(i.complete&&i.naturalWidth===880),await picture.elementHandle());}
 await p.evaluate(()=>scrollTo(0,0));
 if(width!==320)await p.screenshot({path:`qa/ai-open-world-game-maker/page-${width}.jpg`,type:'jpeg',quality:60,fullPage:true});
 assert.equal(await p.locator('#wish-again').isVisible(),false,'a new visitor has no world yet');
 // An empty box says what to do and stays on the page.
 await go(p).click();assert.equal(await p.locator('#wish-note').textContent(),'Type a change first, or tap one of the ideas.');assert.equal(new URL(p.url()).pathname,PAGE);
 // An idea fills the box and can still be changed before it is sent.
 await p.getByRole('button',{name:'Snow everywhere'}).click();assert.equal(await box(p).inputValue(),SNOW);assert.equal(await p.locator('#wish-note').textContent(),'Change it if you like, then press Make my world.');
 assert.equal(await p.evaluate(()=>document.activeElement.id==='wish'),width===1280,'no keyboard over the button on a phone');
 assert.deepEqual(t.chats(),[]);
 if(width===320){assert.deepEqual([t.errors,t.external],[[],[]]);await t.c.close();continue;}
 await go(p).click();await p.waitForURL(/\/v\/[a-f0-9-]+$/);
 assert.equal(t.chats().length,1,'one wish is one request');
 const sent=t.chats()[0];assert.equal(sent.path,'/api/chat');assert.equal(sent.body.message,SNOW);assert.equal(sent.body.current_version_id,null);assert.equal(sent.body.funding,'included');
 assert.equal(t.addresses.some(a=>/everywhere|ground/i.test(decodeURIComponent(a))),false,'the wish never stands in an address');
 assert.equal(await p.evaluate(()=>sessionStorage.getItem('ow_wish')),null);
 await p.locator('#ow-ideas-title').filter({hasText:'Your version is ready'}).waitFor();
 // Going back or loading again does not send it a second time.
 await p.goto(base+'/?preview=base');await p.locator('#ow-ideas-pill').waitFor();await p.waitForTimeout(500);await p.reload();await p.locator('#ow-ideas-pill').waitFor();await p.waitForTimeout(500);
 assert.equal(t.chats().length,1,'a reload sends nothing');
 // Someone who already has a version sees the way back to it, and gets a fresh world for a new wish, typed by hand this time.
 const first=await p.evaluate(()=>localStorage.getItem('ow_current_version'));
 await p.goto(base+PAGE);await p.locator('#wish-again').waitFor();await layout(p,width+' returning');await p.locator('#wish-again a').click();await p.waitForURL(base+'/');
 assert.equal(await p.evaluate(()=>localStorage.getItem('ow_current_version')),first,'the way back keeps the world');
 await p.goto(base+PAGE);await box(p).click();await p.keyboard.type('Make the cars blue');
 if(width===1280){await p.keyboard.press('Shift+Enter');await p.keyboard.type('and fast');await p.keyboard.press('Enter');}
 else{await p.keyboard.press('Enter');await p.keyboard.type('and fast');assert.equal(new URL(p.url()).pathname,PAGE,'Enter is a new line on a phone');await go(p).click();}
 await p.waitForURL(/\/v\/[a-f0-9-]+$/);
 assert.equal(t.chats().length,2);assert.equal(t.chats()[1].body.message,'Make the cars blue\nand fast');assert.equal(t.chats()[1].body.current_version_id,null,'starts from the base world');
 // The two free tries are used up: the text waits in the editor and nothing is sent.
 await p.goto(base+PAGE);await p.getByRole('button',{name:'A starry night'}).click();await go(p).click();
 await p.waitForURL('**/?preview=base');await p.locator('#ow-panel.ow-open').waitFor();
 assert.equal(await p.locator('#ow-input').inputValue(),'Make it night with lots of stars and a big moon.');
 assert.equal(await p.locator('#ow-toast').textContent(),'No free AI edit right now. Your text is in the editor.');
 await p.waitForTimeout(700);await p.screenshot({path:`qa/ai-open-world-game-maker/none-left-${width}.jpg`,type:'jpeg',quality:60});
 assert.equal(t.chats().length,2);assert.deepEqual([t.errors,t.external],[[],[]]);await t.c.close();
}
{// While Claude works, the visitor sees the progress over the running world.
 const t=await fresh(phone),p=t.p;t.left(2);let release;const held=new Promise(resolve=>{release=resolve});
 await t.c.route('**/api/chat',async route=>{await held;return route.fulfill({status:503,json:{detail:'Synthetic pause.',code:'budget_paused',dispatched:false}});});
 await p.goto(base+PAGE);await p.getByRole('button',{name:'A dragon'}).click();await go(p).click();
 await p.locator('#ow-ideas-title').filter({hasText:'Claude is editing your game'}).waitFor();await p.waitForTimeout(1200);
 await p.screenshot({path:'qa/ai-open-world-game-maker/working-375.jpg',type:'jpeg',quality:60});release();
 // When the request fails, the text comes back into the editor.
 await p.locator('#ow-ideas-title').filter({hasText:'That edit did not finish'}).waitFor();assert.match(await p.locator('#ow-input').inputValue(),/^Add a big friendly dragon/);
 assert.deepEqual(t.errors,[]);await t.c.close();
}
{// A text that is too long, and people who pay with their own key: into the editor, never sent by itself.
 const t=await fresh(desktop),p=t.p;t.left(2);await p.goto(base+PAGE);await box(p).fill('x'.repeat(50000));await go(p).click();
 await p.locator('#ow-panel.ow-open').waitFor();assert.match(await p.locator('#ow-length-note').textContent(),/^This text has 50,000 characters/);assert.equal((await p.locator('#ow-input').inputValue()).length,50000);assert.deepEqual(t.chats(),[]);await t.c.close();
 const own=await fresh(desktop,{ow_ai_funding:'byok'});await own.p.goto(base+PAGE);await box(own.p).fill('Make it rain');await go(own.p).click();await own.p.locator('#ow-panel.ow-open').waitFor();
 assert.equal(await own.p.locator('#ow-funding').inputValue(),'byok');assert.equal(await own.p.locator('#ow-toast').textContent(),'Your text is in the editor, ready to send.');assert.equal(await own.p.locator('#ow-input').inputValue(),'Make it rain');assert.deepEqual(own.chats(),[]);await own.c.close();
}
{// Without a script the page reads the same and its button opens the game, still without the text in the address.
 const c=await browser.newContext({...desktop,javaScriptEnabled:false}),p=await c.newPage();await p.goto(base+PAGE);await box(p).fill('secret wish');await go(p).click();await p.waitForURL(u=>u.pathname==='/');assert.equal(p.url().includes('secret'),false);await c.close();
}
console.log('World maker page: PASS at 320, 375 and 1280');
}finally{await browser.close();}
