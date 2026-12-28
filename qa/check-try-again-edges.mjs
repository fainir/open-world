// The offer to send a refused wish again, where it could go wrong: somebody else's game, a click whose answer nobody sees,
// a lost connection, other words in the box, an image, the keyboard, another person in the same browser, a tab left open.
// Against `python qa/local.py --lightweight-game --included-beta --network-tries 40`. Two edits reach that studio; the
// other refusals are answered here with the server's own words, so nothing depends on the ten edits an hour of one address.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-try-again-edges.mjs http://127.0.0.1:PORT
import assert from 'node:assert/strict';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const NO_FIT="Claude's change did not fit into your game, so nothing was saved and your game is as it was. The same wish often works on the next try.";
const CHAT='11111111-1111-4111-8111-111111111111';
const phone={viewport:{width:375,height:812},isMobile:true,hasTouch:true},desktop={viewport:{width:1440,height:900}};
async function open(options,path,answers=[]){ // answers: what happens to each wish in turn: refuse, hold (nobody answers), lose (no connection), real
 const c=await browser.newContext(options),errors=[],posts=[];
 await c.addInitScript(()=>{if(window===top)localStorage.setItem('openworld.analytics.v1','off')});
 await c.route('**/*',async route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base)return route.abort();
  if(r.method()!=='POST'||!u.pathname.startsWith('/api/chat'))return route.continue();
  posts.push({path:u.pathname,...JSON.parse(r.postData())});const answer=answers.shift()||'refuse';
  if(answer==='real')return route.continue();if(answer==='lose')return route.abort('connectionreset');if(answer==='hold')return;
  return route.fulfill({status:400,json:{detail:NO_FIT,code:'not_applied',dispatched:true,included_remaining:1,session_id:CHAT}});});
 const page=async at=>{const p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));await p.clock.install();await p.goto(base+at);return p;};
 return {c,page,p:await page(path),posts,async done(){assert.deepEqual(errors,[]);await c.close();}};
}
const wish=async(p,text)=>{if(!await p.locator('#ow-panel.ow-open').count())await p.locator('#ow-fab').click();await p.locator('#ow-panel.ow-open').waitFor();
 await p.locator('#ow-input').fill(text);await p.getByRole('button',{name:'Send game change',exact:true}).click();};
const refused=p=>p.locator('#ow-included-status').filter({hasText:NO_FIT}).waitFor({state:'attached'});
const offered=async p=>[await p.locator('#ow-again').evaluate(e=>!e.hidden),await p.locator('#ow-ideas-again').evaluate(e=>!e.hidden),/again/.test(await p.locator('#ow-ideas-pill').textContent())];
const stored=p=>p.evaluate(()=>JSON.parse(localStorage.getItem('ow_chat_msgs')||'{}').again??null);
const world=await (await fetch(base+'/api/store/versions?limit=50')).json(),list=Array.isArray(world)?world:world.versions||world.items;
const dragon=list.find(v=>/dragon/i.test(v.publish_title||v.title||v.description||''))?.id;assert.ok(dragon,'a public world to try it on');
try{
 {// Somebody else's game at its plain address, also after a reload: the next try goes on in the visitor's own copy.
  const t=await open(phone,'/v/'+dragon,['real','real']),p=t.p;await wish(p,'fixture misfit');await refused(p);await p.reload();
  const pill=p.locator('#ow-ideas-pill');await pill.filter({hasText:'Try your wish again'}).waitFor();await pill.tap();await p.locator('#ow-ideas-again').tap();
  await p.waitForURL(u=>/^\/v\/[0-9a-f-]{36}$/.test(u.pathname)&&!u.pathname.endsWith(dragon));
  assert.deepEqual(t.posts.map(x=>[x.path,x.message,x.current_version_id]),[['/api/chat','fixture misfit',dragon],['/api/chat/again','fixture misfit',dragon]]);
  await p.locator('#ow-ideas-title').filter({hasText:'Your version is ready'}).waitFor();await t.done();}
 {// A wish for one game is not offered in another one, and waits where it was typed.
  const t=await open(phone,'/',['refuse']);await wish(t.p,'Add a castle');await refused(t.p);
  const p=await t.page('/v/'+dragon);await p.locator('#ow-ideas-list button').first().waitFor();assert.deepEqual(await offered(p),[false,false,false]);
  await p.goto(base+'/');await p.locator('#ow-ideas-pill').filter({hasText:'Try your wish again'}).waitFor();assert.deepEqual(await offered(p),[true,true,true]);assert.equal(t.posts.length,1);await t.done();}
 {// The click ends the offer for good: the answer may come while nobody looks. Nothing is offered or sent when the tab is opened again.
  const t=await open(desktop,'/',['refuse','hold']);await wish(t.p,'Add a castle');await refused(t.p);assert.deepEqual(await offered(t.p),[true,true,true]);
  assert.equal(await stored(t.p),'Add a castle');await t.p.locator('#ow-ideas-again').click();await t.p.locator('#ow-ideas-title').filter({hasText:'Claude is editing your game'}).waitFor();
  assert.equal(await stored(t.p),null);await t.p.close();
  const p=await t.page('/');await p.locator('#ow-ideas-pill').waitFor();assert.deepEqual(await offered(p),[false,false,false]);assert.equal(t.posts.length,2);await t.done();}
 {// The connection is lost on the second try: its result is unknown, so the wish is not offered again. The free try that is left still is.
  const t=await open(phone,'/',['refuse','lose']),p=t.p;await wish(p,'Add a castle');await refused(p);await p.locator('#ow-again').tap();
  await p.locator('.ow-msg-assistant .ow-bubble').filter({hasText:'Error: '}).waitFor();assert.deepEqual(await offered(p),[false,false,false]);
  assert.equal(await p.locator('#ow-check-previous').isVisible(),true,'the lost answer can be looked up');
  await p.reload();const pill=p.locator('#ow-ideas-pill');await pill.waitFor();assert.match(await pill.textContent(),/free AI edits? left/);assert.deepEqual(await offered(p),[false,false,false]);
  await pill.tap();assert.equal(await p.locator('#ow-ideas-list button').count(),4);assert.equal(t.posts.length,2);await t.done();}
 {// Other words in the box go out with the normal button and are never lost. A tab that stays open sends nothing by itself.
  const t=await open(desktop,'/',['refuse','refuse']),p=t.p,box=p.locator('#ow-input');await wish(p,'Add a castle');await refused(p);
  assert.equal(await box.inputValue(),'Add a castle');await p.clock.fastForward('10:00');assert.equal(t.posts.length,1,'nothing is sent by itself');
  await box.fill('Add a castle with a moat');assert.deepEqual(await offered(p),[false,false,false]);
  await box.fill('');assert.deepEqual(await offered(p),[true,true,true]);await box.fill('  Add a castle ');assert.deepEqual(await offered(p),[true,true,true]);
  await box.fill('Add a castle with a moat');await box.press('Enter');await p.waitForFunction(()=>document.querySelectorAll('.ow-msg-assistant').length===2);
  assert.deepEqual(t.posts.map(x=>[x.path,x.message,x.session_id]),[['/api/chat','Add a castle',null],['/api/chat','Add a castle with a moat',CHAT]]);
  assert.equal(await box.inputValue(),'Add a castle with a moat');assert.deepEqual(await offered(p),[true,true,true]);await t.done();}
 {// An attached image needs the visitor's own key: the card says so, also with the editor closed, and sends nothing.
  const t=await open(phone,'/',['refuse','hold']),p=t.p;await wish(p,'Add a castle');await refused(p);
  await p.locator('#ow-img-file').setInputFiles({name:'fixture.png',mimeType:'image/png',buffer:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aSfoAAAAASUVORK5CYII=','base64')});
  await p.locator('#ow-img-preview').waitFor();await p.locator('#ow-panel-close').click();await p.waitForFunction(()=>document.getElementById('ow-panel').getBoundingClientRect().left>=innerWidth);
  if(await p.locator('#ow-ideas-pill').isVisible())await p.locator('#ow-ideas-pill').tap();await p.locator('#ow-ideas-again').tap();
  await p.locator('#ow-ideas-sub').filter({hasText:'Included creation is text only. Remove the image'}).waitFor();assert.equal(t.posts.length,1);
  await p.locator('#ow-fab').tap();await p.locator('#ow-img-remove').tap();await p.locator('#ow-again').tap();await p.waitForFunction(()=>document.getElementById('ow-again').hidden);
  assert.deepEqual([t.posts.length,t.posts[1].path,t.posts[1].message],[2,'/api/chat/again','Add a castle']);await t.done();}
 {// Keyboard: after the button is pressed the focus stays in the editor.
  const t=await open(desktop,'/',['refuse','hold']),p=t.p;await wish(p,'Add a castle');await refused(p);await p.locator('#ow-again').focus();await p.keyboard.press('Enter');
  await p.waitForFunction(()=>document.getElementById('ow-again').hidden);await p.waitForTimeout(100);assert.equal(await p.evaluate(()=>document.activeElement.id),'ow-messages');await t.done();}
 {// Another person in the same browser (here: another tab changed the guest) is not offered the wish, also not after a reload.
  const t=await open(phone,'/',['refuse']),p=t.p;await wish(p,'Add a castle');await refused(p);assert.deepEqual(await offered(p),[true,true,true]);
  const other=await t.page('/');await other.evaluate(()=>localStorage.setItem('ow_guest_token','another-guest-in-the-same-browser-000000000'));
  await p.waitForFunction(()=>document.getElementById('ow-again').hidden);assert.deepEqual(await offered(p),[false,false,false]);assert.equal(await p.locator('#ow-ideas-title').textContent(),'Change this game with words');
  assert.equal(await stored(p),null);await p.reload();await p.locator('#ow-ideas-pill').waitFor();assert.deepEqual(await offered(p),[false,false,false]);assert.equal(t.posts.length,1);await t.done();}
 console.log("The offer of a refused wish: goes on in the visitor's own copy of somebody else's game, stays with the game it was typed for, ends with the click, is not made for an unknown outcome, gives way to other words, says why an image stops it, keeps the keyboard in the editor and is not shown to another person; nothing is sent by itself.");
}finally{await browser.close();}
