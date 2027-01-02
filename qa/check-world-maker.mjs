// The maker page and its way into the studio, against `python qa/local.py --lightweight-game --included-beta`.
// Synthetic provider only: no model call or real allowance. Start the fixture fresh for every run.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-world-maker.mjs http://127.0.0.1:PORT
// PART=flow, paused, editor, tab or text runs that part alone; the parts can run at the same time, each against its own fixture.
import assert from 'node:assert/strict';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const phone={viewport:{width:375,height:812},isMobile:true,hasTouch:true},small={viewport:{width:320,height:640},isMobile:true,hasTouch:true},desktop={viewport:{width:1280,height:800}};
const part=name=>!process.env.PART||process.env.PART===name;
const PAGE='/ai-open-world-game-maker',SNOW='Make it snow everywhere and turn the ground white.';
async function fresh(options,saved){
 const c=await browser.newContext(options),errors=[],posts=[],external=[],addresses=[];
 await c.addInitScript(saved=>{if(window!==top)return;localStorage.setItem('openworld.analytics.v1','off');for(const [k,v] of Object.entries(saved||{}))localStorage.setItem(k,v);},saved);
 let free=null;
 await c.route('**/*',async route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base){external.push(u.hostname);return route.abort();}
  addresses.push(r.url());
  if(u.pathname==='/api/creation-allowance'&&free)return free==='down'?route.abort():route.fulfill(free==='busy'?{status:429,json:{detail:'Too many requests.'}}:{json:free});
  if(r.method()==='POST'&&u.pathname.startsWith('/api/'))posts.push({path:u.pathname,body:r.postData()?JSON.parse(r.postData()):null});
  return route.continue();});
 const p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));
 return {c,p,errors,posts,external,addresses,chats:()=>posts.filter(x=>x.path.startsWith('/api/chat')),free(answer){free=answer},left(n){free={enabled:true,remaining:n}}};
}
const go=p=>p.getByRole('button',{name:'Make my world'}),box=p=>p.locator('#wish'),rest=p=>p.locator('#wish-rest');
const no='The free AI is paused right now, so nothing was changed. Playing stays free, and your own Anthropic key works at any time.';
async function layout(p,label){
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,label+' horizontal overflow');
 for(const b of await p.locator('main button:visible, main a.button:visible, main nav a:visible').all()){const r=await b.boundingBox();assert.ok(r.height>=44&&r.width>=44,label+' 44px target '+(await b.textContent()));}
}
try{
if(part('flow'))for(const [width,options] of [[320,small],[375,phone],[1280,desktop]]){
 const t=await fresh(options),p=t.p;
 await p.goto(base+PAGE);await layout(p,String(width));
 if(width===375){const r=await go(p).boundingBox();assert.ok(r.y+r.height<=720,'the main button is on the first phone screen: '+(r.y+r.height));}
 for(const picture of await p.locator('.worlds img').all()){await picture.scrollIntoViewIfNeeded();await p.waitForFunction(i=>!!(i.complete&&i.naturalWidth===880),await picture.elementHandle());}
 await p.evaluate(()=>scrollTo(0,0));
 // A picture of the whole page switches the touch screen off in newer test browsers, so the page is opened again after it.
 if(width!==320){await p.screenshot({path:`qa/ai-open-world-game-maker/page-${width}.jpg`,type:'jpeg',quality:60,fullPage:true});await p.reload();}
 assert.equal(await p.locator('#wish-again').isVisible(),false,'a new visitor has no world yet');
 assert.equal(await rest(p).isVisible(),false,'nothing stands in the way of a wish');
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
 await p.waitForURL(/\/v\/[a-f0-9-]+$/);const made=p.url();
 assert.equal(t.chats().length,2);assert.equal(t.chats()[1].body.message,'Make the cars blue\nand fast');assert.equal(t.chats()[1].body.current_version_id,null,'starts from the base world');
 // The two free tries are used up: the page says so before anybody types, the text waits in the editor and nothing is sent.
 await p.goto(base+PAGE);await rest(p).waitFor();assert.equal(await rest(p).textContent(),'The free tries are used up for now, yours or those of your internet connection. The next one comes back in 24 hours. Play a world that is ready');
 await layout(p,width+' none left');await p.evaluate(()=>scrollTo(0,0));await p.screenshot({path:`qa/ai-open-world-game-maker/page-none-left-${width}.jpg`,type:'jpeg',quality:60});
 await p.getByRole('button',{name:'A starry night'}).click();await go(p).click();
 await p.waitForURL('**/?preview=base');await p.locator('#ow-panel.ow-open').waitFor();
 assert.equal(await p.locator('#ow-input').inputValue(),'Make it night with lots of stars and a big moon.');
 assert.equal(await p.locator('#ow-toast').textContent(),'No free AI edit right now. The next one comes back in 24 hours. Your text is in the editor.');
 assert.match(await p.locator('#ow-included-status').textContent(),/^0 included attempts left\. The next one comes back in 24 hours\./);
 await p.waitForTimeout(700);await p.screenshot({path:`qa/ai-open-world-game-maker/none-left-${width}.jpg`,type:'jpeg',quality:60});
 assert.equal(t.chats().length,2);
 // Somebody who wants to change a shared world while the free AI is paused hears that too.
 t.free({enabled:true,paused:true,remaining:2,next:null});await p.evaluate(()=>sessionStorage.removeItem('ow_share_prompt'));await p.goto(made+'?remix=1');await p.locator('#ow-toast',{hasText:'Remix: describe a change and it becomes your own copy. The free AI is paused right now.'}).waitFor();
 assert.deepEqual([t.errors,t.external],[[],[]]);await t.c.close();
}
if(part('paused'))for(const [width,options] of [[320,small],[375,phone],[1280,desktop]]){
 // The free AI says no to everybody: the page says so before anybody types, and a wish can still be tried.
 const t=await fresh(options),p=t.p;t.free({enabled:true,paused:true,remaining:2,next:null});
 await t.c.route('**/api/chat',route=>{t.posts.push({path:'/api/chat'});return route.fulfill({status:503,json:{detail:no,code:'budget_paused',dispatched:false,included_remaining:2}});});
 await p.goto(base+PAGE);await rest(p).waitFor();assert.equal(await rest(p).textContent(),'The free AI is paused right now, so a new world may not get made. Play a world that is ready');
 await layout(p,width+' paused');if(width!==320)await p.screenshot({path:`qa/ai-open-world-game-maker/page-paused-${width}.jpg`,type:'jpeg',quality:60});
 await rest(p).getByRole('link').click();await p.waitForURL('**/worlds');
 // The game offers no edit by itself meanwhile, and the editor says why.
 await p.goto(base+'/');await p.locator('#ow-fab').click();await p.locator('#ow-included-status',{hasText:'The free AI is paused right now, so an edit may not go through.'}).waitFor();
 assert.equal(await p.locator('#ow-ideas').isVisible(),false,'no offer that cannot be kept');
 await p.goto(base+PAGE);await box(p).fill('Make it rain');await go(p).click();await p.locator('#ow-ideas-title',{hasText:'That edit did not finish'}).waitFor();
 assert.equal(t.chats().length,1);assert.equal(await p.locator('#ow-ideas-sub').textContent(),no);await p.locator('#ow-ideas-note',{hasText:'Your text stays in the editor.'}).waitFor();
 await p.waitForTimeout(500);assert.equal(await p.locator('#ow-ideas-list').isVisible(),false,'no new offer below a no');assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
 if(width!==320)await p.screenshot({path:`qa/ai-open-world-game-maker/paused-${width}.jpg`,type:'jpeg',quality:60});
 await p.getByRole('button',{name:'Keep playing',exact:true}).click();await p.locator('#ow-ideas-pill').waitFor();assert.equal(await p.locator('#ow-input').inputValue(),'Make it rain');
 assert.deepEqual([t.errors,t.external],[[],[]]);await t.c.close();
}
if(part('editor'))for(const options of [phone,{viewport:{width:812,height:375},isMobile:true,hasTouch:true}])for(const code of ['budget_paused','profile_disabled']){
 // A wish from the editor while the free AI is paused: progress and end stand over the game when the editor is closed, also on a phone held sideways.
 const t=await fresh(options),p=t.p,playing=code==='profile_disabled';t.free({enabled:true,paused:true,remaining:2,next:null});let release;const held=new Promise(resolve=>{release=resolve});
 await t.c.route('**/api/chat',async route=>{await held;return route.fulfill({status:503,json:{detail:no,code,dispatched:false,included_remaining:2}});});
 await p.goto(base+'/');await p.locator('#ow-fab').click();await p.locator('#ow-input').fill('Make it rain');await p.getByRole('button',{name:'Send game change',exact:true}).click();
 await p.locator('#ow-panel-close').click();await p.locator('#ow-ideas-title',{hasText:'Claude is editing your game'}).waitFor();
 // Who plays meanwhile reads in the small button that the edit did not finish, and finds the reason behind it.
 if(playing){await p.mouse.click(40,200);await p.locator('#ow-ideas-pill',{hasText:'Editing'}).waitFor();}
 release();
 if(playing){await p.locator('#ow-ideas-pill',{hasText:'Your edit did not finish'}).click();}
 await p.locator('#ow-ideas-title',{hasText:'That edit did not finish'}).waitFor();await p.locator('#ow-ideas-sub',{hasText:no}).waitFor();
 const card=await p.locator('#ow-ideas-card').evaluate(e=>[e.scrollHeight<=e.clientHeight+1,e.getBoundingClientRect().bottom<=innerHeight]);assert.deepEqual(card,[true,true],'the whole reason is on the screen');
 if(playing&&options!==phone)await p.screenshot({path:'qa/ai-open-world-game-maker/paused-812x375.jpg',type:'jpeg',quality:60});
 await p.getByRole('button',{name:'Keep playing',exact:true}).click();assert.equal(await p.locator('#ow-ideas-pill').textContent(),'\u2728 Edit this game');
 assert.deepEqual([t.errors,t.external],[[],[]]);await t.c.close();
}
if(part('tab')){// A tab that stayed open for hours says how things are now, and a missing free try comes before the pause.
 const t=await fresh(phone),p=t.p,back=async()=>p.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
 t.free({enabled:true,paused:true,remaining:0,next:'in 3 hours'});await p.goto(base+PAGE);await rest(p).filter({hasText:/^The free tries are used up .* The next one comes back in 3 hours\./}).waitFor();
 t.free({enabled:true,paused:true,remaining:1,next:null});await back();await rest(p).filter({hasText:/^The free AI is paused right now/}).waitFor();assert.equal(await rest(p).getByRole('link').count(),1);
 t.free({enabled:true,paused:false,remaining:1,next:null});await back();await rest(p).waitFor({state:'hidden'});
 t.free({enabled:true,paused:true,remaining:0,next:'in 3 hours'});await p.goto(base+'/');await p.locator('#ow-fab').click();await p.locator('#ow-included-status',{hasText:'0 included attempts left. The next one comes back in 3 hours.'}).waitFor();
 t.free({enabled:true,paused:true,remaining:2,next:null});await back();await p.locator('#ow-included-status',{hasText:'The free AI is paused right now'}).waitFor();assert.equal(await p.locator('#ow-ideas').isVisible(),false);
 t.free({enabled:true,paused:false,remaining:2,next:null});await back();await p.locator('#ow-panel-close').click();await p.locator('#ow-ideas-pill',{hasText:'2 free AI edits left'}).waitFor();
 // A look that fails changes nothing: a phone that wakes up is often faster than its network. A wish still goes out.
 t.free('down');await back();await p.waitForTimeout(400);await p.locator('#ow-ideas-pill',{hasText:'2 free AI edits left'}).waitFor();
 // A refused wish says why. Hours later the editor says how things are now, and the offer is back.
 const used='The free edits are used up for now, yours or those of your internet connection. The next one comes back in 3 hours.';
 await t.c.route('**/api/chat',route=>route.fulfill({status:429,json:{detail:used,code:'daily_limit',dispatched:false,included_remaining:0}}));
 await p.locator('#ow-fab').click();await p.locator('#ow-input').fill('Make it rain');t.free({enabled:true,paused:false,remaining:0,next:'in 3 hours'});
 await p.getByRole('button',{name:'Send game change',exact:true}).click();await p.locator('#ow-included-status',{hasText:used}).waitFor();
 const later=q=>q.evaluate(()=>{const now=Date.now.bind(Date);Date.now=()=>now()+11*60e3}),away=(q,hidden)=>q.evaluate(hidden=>{Object.defineProperty(document,'hidden',{configurable:true,value:hidden});document.dispatchEvent(new Event('visibilitychange'))},hidden);
 t.free({enabled:true,paused:false,remaining:2,next:null});await back();await p.waitForTimeout(400);assert.equal(await p.locator('#ow-included-status').textContent(),used,'a short look at another tab keeps the reason');
 await later(p);await back();await p.locator('#ow-included-status',{hasText:'2 included attempts left'}).waitFor();
 assert.equal(await p.locator('#ow-input').inputValue(),'Make it rain');await p.locator('#ow-panel-close').click();await p.locator('#ow-ideas-pill',{hasText:'2 free AI edits left'}).waitFor();
 // A wish that fails while the visitor looks at another tab still says so when they come back, however late, and then ten minutes more.
 const h=await fresh(phone),v=h.p;let fail;const wait=new Promise(done=>{fail=done});h.free({enabled:true,paused:false,remaining:2,next:null});
 await h.c.route('**/api/chat',async route=>{await wait;return route.fulfill({status:503,json:{detail:no,code:'budget_paused',dispatched:false,included_remaining:2}})});
 await v.goto(base+PAGE);await box(v).fill('Make it rain');await go(v).click();await v.locator('#ow-ideas-title',{hasText:'Claude is editing your game'}).waitFor();
 await away(v,true);fail();await v.waitForTimeout(600);await later(v);await away(v,false);await v.waitForTimeout(400);
 assert.equal(await v.locator('#ow-ideas-title').innerText(),'That edit did not finish');assert.equal(await v.locator('#ow-ideas-sub').innerText(),no);
 await later(v);await away(v,false);await v.locator('#ow-ideas-title',{hasText:'Change this game with words'}).waitFor({state:'attached'});
 assert.deepEqual([h.errors,h.external],[[],[]]);await h.c.close();
 // Who plays when a free try comes back sees the small button, not the card.
 const s=await fresh(phone),q=s.p;s.free({enabled:true,paused:false,remaining:0,next:'in 1 minute'});await q.goto(base+'/');await q.locator('#ow-game').waitFor();await q.waitForTimeout(500);
 await q.mouse.click(180,500);await q.waitForFunction(()=>document.activeElement?.id==='ow-game');s.free({enabled:true,paused:false,remaining:1,next:null});
 await q.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));await q.locator('#ow-ideas-pill',{hasText:'1 free AI edit left'}).waitFor();assert.equal(await q.locator('#ow-ideas-card').isVisible(),false);
 assert.deepEqual([s.errors,s.external],[[],[]]);await s.c.close();
 // The maker page keeps its notice too when the server is too busy to answer.
 t.free({enabled:true,paused:true,remaining:1,next:null});await p.goto(base+PAGE);await rest(p).filter({hasText:/^The free AI is paused right now/}).waitFor();
 t.free('busy');await back();await p.waitForTimeout(400);assert.match(await rest(p).innerText(),/^The free AI is paused right now/);t.free({enabled:true,paused:false,remaining:1,next:null});await p.goto(base+'/');await p.locator('#ow-ideas-pill',{hasText:'1 free AI edit left'}).waitFor();
 // A hidden tab asks nothing.
 const asked=()=>t.addresses.filter(a=>a.endsWith('/api/creation-allowance')).length,before=asked();await p.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))});await p.waitForTimeout(300);assert.equal(asked(),before);
 assert.deepEqual([t.errors,t.external],[[],[]]);await t.c.close();
}
if(part('text')){// While Claude works, the visitor sees the progress over the running world.
 const t=await fresh(phone),p=t.p;t.left(2);let release;const held=new Promise(resolve=>{release=resolve});
 await t.c.route('**/api/chat',async route=>{await held;return route.fulfill({status:503,json:{detail:'Synthetic pause.',code:'budget_paused',dispatched:false}});});
 await p.goto(base+PAGE);await p.getByRole('button',{name:'A dragon'}).click();await go(p).click();
 await p.locator('#ow-ideas-title').filter({hasText:'Claude is editing your game'}).waitFor();await p.waitForTimeout(1200);
 await p.screenshot({path:'qa/ai-open-world-game-maker/working-375.jpg',type:'jpeg',quality:60});release();
 // When the request fails, the text comes back into the editor.
 await p.locator('#ow-ideas-title').filter({hasText:'That edit did not finish'}).waitFor();assert.match(await p.locator('#ow-input').inputValue(),/^Add a big friendly dragon/);
 assert.deepEqual(t.errors,[]);await t.c.close();
}
if(part('text')){// A text that is too long, and people who pay with their own key: into the editor, never sent by itself.
 const t=await fresh(desktop),p=t.p;t.left(2);await p.goto(base+PAGE);await box(p).fill('x'.repeat(50000));await go(p).click();
 await p.locator('#ow-panel.ow-open').waitFor();assert.match(await p.locator('#ow-length-note').textContent(),/^This text has 50,000 characters/);assert.equal((await p.locator('#ow-input').inputValue()).length,50000);assert.deepEqual(t.chats(),[]);await t.c.close();
 const own=await fresh(desktop,{ow_ai_funding:'byok'});own.free({enabled:true,paused:true,remaining:0,next:'in 3 hours'});await own.p.goto(base+PAGE);await own.p.waitForTimeout(500);assert.equal(await rest(own.p).isVisible(),false,'an own key needs no free try');await box(own.p).fill('Make it rain');await go(own.p).click();await own.p.locator('#ow-panel.ow-open').waitFor();
 assert.equal(await own.p.locator('#ow-funding').inputValue(),'byok');assert.equal(await own.p.locator('#ow-toast').textContent(),'Your text is in the editor, ready to send.');assert.equal(await own.p.locator('#ow-input').inputValue(),'Make it rain');assert.deepEqual(own.chats(),[]);await own.c.close();
}
if(part('text')){// Without a script the page reads the same and its button opens the game, still without the text in the address.
 const c=await browser.newContext({...desktop,javaScriptEnabled:false}),p=await c.newPage();await p.goto(base+PAGE);await box(p).fill('secret wish');await go(p).click();await p.waitForURL(u=>u.pathname==='/');assert.equal(p.url().includes('secret'),false);await c.close();
}
console.log('World maker page: PASS',process.env.PART||'at 320, 375 and 1280, also with no free try left and while the free AI is paused');
}finally{await browser.close();}
