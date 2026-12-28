// The offer to send a refused wish again, where it could go wrong: somebody else's game, a click whose answer nobody sees,
// a lost connection, other words in the box, an image, the keyboard, another person in the same browser, a tab left open.
// And what a refused wish must not touch: the visitor's own saved game, its versions, its ideas.
// Against `python qa/local.py --lightweight-game --included-beta --network-tries 40`. Nine edits reach that studio; the
// other refusals are answered here with the server's own words, so nothing depends on the ten edits an hour of one address.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-try-again-edges.mjs http://127.0.0.1:PORT
import assert from 'node:assert/strict';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
// Playwright crashes now and then when the sandboxed game changes its process after a sign-in or sign-out, so all frames share one here.
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--disable-features=IsolateSandboxedIframes']});
const NO_FIT="Claude's change did not fit into your game, so nothing was saved and your game is as it was. The same wish often works on the next try.";
const CHAT='11111111-1111-4111-8111-111111111111',SAID='A castle stands on the meadow in front of you.',IDEAS=['Deepen the moat','Raise the drawbridge','Put guards on the towers'];
const GENERAL=['Make it snow','Turn the sky purple','Add a dragon'];
const phone={viewport:{width:375,height:812},isMobile:true,hasTouch:true},desktop={viewport:{width:1440,height:900}};
async function open(options,path,answers=[]){ // answers: what happens to each wish in turn: refuse, hold (nobody answers), lose (no connection), real, named (real, with a description and ideas)
 const c=await browser.newContext(options),errors=[],posts=[];
 await c.addInitScript(()=>{if(window===top)localStorage.setItem('openworld.analytics.v1','off')});
 await c.route('**/*',async route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base)return route.abort();
  if(r.method()!=='POST'||!u.pathname.startsWith('/api/chat'))return route.continue();
  posts.push({path:u.pathname,...JSON.parse(r.postData())});const answer=answers.shift()||'refuse';
  if(answer==='real')return route.continue();
  if(answer==='named'){const real=await route.fetch();return route.fulfill({response:real,json:{...await real.json(),description:SAID,suggestions:IDEAS}});}
  if(answer==='lose')return route.abort('connectionreset');if(answer==='hold')return;
  return route.fulfill({status:400,json:{detail:NO_FIT,code:'not_applied',dispatched:true,included_remaining:1,session_id:CHAT}});});
 const page=async at=>{const p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));await p.clock.install();await p.goto(base+at);return p;};
 return {c,page,p:await page(path),posts,async done(){assert.deepEqual(errors,[]);await c.close();}};
}
const wish=async(p,text)=>{if(!await p.locator('#ow-panel.ow-open').count())await p.locator('#ow-fab').click();await p.locator('#ow-panel.ow-open').waitFor();
 await p.locator('#ow-input').fill(text);await p.getByRole('button',{name:'Send game change',exact:true}).click();};
const refused=p=>p.locator('#ow-included-status').filter({hasText:NO_FIT}).waitFor({state:'attached'});
const offered=async p=>[await p.locator('#ow-again').evaluate(e=>!e.hidden),await p.locator('#ow-ideas-again').evaluate(e=>!e.hidden),/again/.test(await p.locator('#ow-ideas-pill').textContent())];
const stored=p=>p.evaluate(()=>JSON.parse(localStorage.getItem('ow_chat_msgs')||'{}').again?.wish??null);
const mine=p=>p.evaluate(()=>['ow_session_id','ow_current_version','ow_chat_msgs'].map(k=>localStorage.getItem(k)));
const lines=p=>p.locator('#ow-messages .ow-bubble').allTextContents();
const ideas=async p=>(await p.locator('#ow-ideas-list button').allTextContents()).slice(0,3).map(t=>GENERAL.find(g=>t.endsWith(g))||t);
const editor=async p=>{if(!await p.locator('#ow-panel.ow-open').count())await p.locator('#ow-fab').click();await p.locator('#ow-panel.ow-open').waitFor();};
const versions=async p=>{await editor(p);await p.locator('#ow-btn-versions').click();await p.locator('#ow-versions-list .ow-ver-item').first().waitFor();};
async function join(p,name,again){ // through the real dialog
 await editor(p);await p.locator('#ow-btn-auth').click();
 if(again){await p.locator('#ow-login-id').fill(name);await p.locator('#ow-login-pw').fill('synthetic-password-1');await p.locator('#ow-login-form button[type=submit]').click();}
 else{await p.locator('#ow-tab-signup').click();await p.locator('#ow-signup-email').fill(name+'@example.com');await p.locator('#ow-signup-user').fill(name);await p.locator('#ow-signup-pw').fill('synthetic-password-1');await p.locator('#ow-signup-form button[type=submit]').click();}
 await p.locator('#ow-btn-auth').filter({hasText:name}).waitFor();
}
const world=await (await fetch(base+'/api/store/versions?limit=50')).json(),list=Array.isArray(world)?world:world.versions||world.items;
const {id:dragon,share_slug:slug}=list.find(v=>/dragon/i.test(v.publish_title||v.title||v.description||''));assert.ok(dragon&&slug,'a public world to try it on');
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
 {// With an own key every try costs the visitor's own money: no button, but the words stay in the box and the next try goes on in the same chat.
  const t=await open(desktop,'/',['real','real']),p=t.p;await editor(p);await p.locator('#ow-btn-apikey').click();await p.locator('#ow-apikey-input').fill('sk-ant-synthetic-key-never-used');await p.locator('#ow-apikey-save').click();
  await wish(p,'fixture cut off');await p.locator('.ow-msg-assistant .ow-bubble').filter({hasText:'nothing was saved'}).waitFor();assert.equal(await p.locator('#ow-again').isVisible(),false);
  assert.equal(await p.locator('#ow-input').inputValue(),'fixture cut off');await p.locator('#ow-input').press('Enter');await p.waitForURL(/\/v\/[0-9a-f-]{36}$/);
  assert.equal(t.posts[0].session_id,null);assert.match(t.posts[1].session_id,/^[0-9a-f-]{36}$/);await t.done();}
 {// Keyboard: after the button is pressed the focus stays in the editor.
  const t=await open(desktop,'/',['refuse','hold']),p=t.p;await wish(p,'Add a castle');await refused(p);await p.locator('#ow-again').focus();await p.keyboard.press('Enter');
  await p.waitForFunction(()=>document.getElementById('ow-again').hidden);await p.waitForTimeout(100);assert.equal(await p.evaluate(()=>document.activeElement.id),'ow-messages');await t.done();}
 {// Another person in the same browser (here: another tab changed the guest) is not offered the wish, also not after a reload.
  const t=await open(phone,'/',['refuse']),p=t.p,back=()=>p.evaluate(()=>{window.kept=true;dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))});
  await p.locator('#ow-ideas-pill').waitFor();await back();await p.waitForTimeout(300);assert.equal(await p.evaluate(()=>window.kept),true,'a new visitor comes back to the same page');
  await wish(p,'Add a castle');await refused(p);assert.deepEqual(await offered(p),[true,true,true]);
  const other=await t.page('/');await other.evaluate(()=>localStorage.setItem('ow_guest_token','another-guest-in-the-same-browser-000000000'));
  await p.waitForFunction(()=>document.getElementById('ow-again').hidden);assert.deepEqual(await offered(p),[false,false,false]);assert.equal(await p.locator('#ow-ideas-title').textContent(),'Change this game with words');
  await p.reload();await p.locator('#ow-ideas-pill').waitFor();assert.deepEqual(await offered(p),[false,false,false]);assert.equal(t.posts.length,1);
  // A page that the browser had put aside is loaded anew when it comes back for somebody else, and only then.
  await wish(p,'Add a moat');await refused(p);await back();await p.waitForTimeout(300);assert.equal(await p.evaluate(()=>window.kept),true);
  await p.evaluate(()=>localStorage.setItem('ow_guest_token','a-third-guest-in-the-same-browser-0000000000'));await back().catch(()=>{});
  await p.waitForFunction(()=>!window.kept&&document.readyState==='complete');await t.done();}
 {// A refused wish for somebody else's game leaves the visitor's own game, its versions and its chat where they are, and waits on that page.
  const t=await open(desktop,'/',['named','refuse','refuse']),p=t.p;await wish(p,'Add a castle');await p.waitForURL(/\/v\/[0-9a-f-]{36}$/);
  await p.locator('#ow-ideas-title').filter({hasText:'Your version is ready'}).waitFor();await p.waitForTimeout(300);const before=await mine(p),own=p.url();assert.ok(before.every(Boolean));
  await p.goto(base+'/v/'+dragon);await wish(p,'make it night');await refused(p);assert.deepEqual(await mine(p),before);assert.deepEqual(await lines(p),['make it night',NO_FIT]);
  await p.reload();const pill=p.locator('#ow-ideas-pill');await pill.filter({hasText:'Try your wish again'}).waitFor();assert.deepEqual(await mine(p),before);assert.deepEqual(await lines(p),['make it night',NO_FIT]);
  await p.goto(own);assert.deepEqual(await offered(p),[false,false,false]);await versions(p);
  assert.deepEqual(await p.locator('#ow-versions-list .ow-ver-num').allTextContents(),['v2','Base']);
  // Claude's ideas belong to the version they were made for: the plain city does not offer to deepen a moat.
  await p.locator('#ow-versions-list .ow-ver-item').filter({hasText:'Base'}).getByRole('button',{name:'Use'}).click();await p.waitForURL(base+'/');
  await wish(p,'make it night');await p.locator('#ow-included-status').filter({hasText:NO_FIT}).waitFor({state:'attached'});await p.reload();
  await pill.filter({hasText:'Try your wish again'}).waitFor();await pill.click();assert.deepEqual(await ideas(p),GENERAL);assert.equal(await p.locator('#ow-sugg-list button').count(),0);await t.done();}
 {// A wish that works at once on somebody else's game starts the chat of the new game: no line of the game before stands in it.
  const t=await open(desktop,'/',['named','named']),p=t.p;await wish(p,'Make a red castle');await p.waitForURL(/\/v\/[0-9a-f-]{36}$/);await p.locator('#ow-ideas-made').filter({hasText:SAID}).waitFor();
  await p.goto(base+'/v/'+dragon);await wish(p,'Add a castle');await p.waitForURL(u=>/^\/v\/[0-9a-f-]{36}$/.test(u.pathname)&&!u.pathname.endsWith(dragon));
  await p.locator('#ow-ideas-made').filter({hasText:SAID}).waitFor();assert.deepEqual(await lines(p),['Add a castle',SAID]);
  // Signing up to keep the game is no change of person: the card still says what is new, also after a reload.
  await join(p,'keeps_it');await p.reload();await p.locator('#ow-ideas-made').filter({hasText:SAID}).waitFor();await t.done();}
 {// A new visitor whose first wish failed on somebody else's game changes the city at home, not that game.
  const t=await open(phone,'/v/'+dragon,['refuse','refuse']);await wish(t.p,'make it red');await refused(t.p);assert.deepEqual(await mine(t.p),[null,null,null]);
  const p=await t.page('/');await wish(p,'make it red');await refused(p);assert.deepEqual([t.posts[1].session_id,t.posts[1].current_version_id],[null,null]);await t.done();}
 {// Somebody who signs in is not offered the guest's wish: not in a preview, not at home when they signed in elsewhere.
  const t=await open(desktop,'/?preview=base',['refuse','refuse']),p=t.p;await wish(p,'Add a castle');await refused(p);await join(p,'castle_fan');assert.deepEqual(await offered(p),[false,false,false]);
  await p.reload();await p.locator('#ow-ideas-list button').first().waitFor({state:'attached'});assert.deepEqual(await offered(p),[false,false,false]);await t.done();
  const u=await open(desktop,'/',['refuse']),q=u.p;await wish(q,'Add a castle');await refused(q);await q.goto(base+'/v/'+dragon);await join(q,'castle_fan',true);
  await q.goto(base+'/');await q.locator('#ow-ideas-pill').waitFor();assert.deepEqual(await offered(q),[false,false,false]);await u.done();}
 {// What a tab kept for one person is gone for the next one, whichever way the first one left: the account closed in this tab, or signed out in another.
  for(const leave of ['close','elsewhere']){
   const t=await open(desktop,'/v/'+dragon,['refuse','lose','refuse']),p=t.p;await join(p,'guest_'+leave);await wish(p,'a private wish');await refused(p);assert.deepEqual(await lines(p),['a private wish',NO_FIT]);
   await p.goto(base+'/');await wish(p,'a wish without an answer');await p.locator('#ow-check-previous').waitFor();
   if(leave==='close'){await p.goto(base+'/account');await p.locator('#delete').click();await p.locator('#password').fill('synthetic-password-1');await p.locator('#confirm').fill('DELETE');await p.locator('#submit-delete').click();
    await p.waitForFunction(()=>!localStorage.getItem('ow_auth_token')&&!document.querySelector('dialog[open]'));}
   else{await p.goto(base+'/privacy');const other=await t.page('/');await editor(other);await other.locator('#ow-btn-auth').click();await other.locator('#ow-btn-auth').filter({hasText:'Sign In'}).waitFor();}
   await p.goto(base+'/remix/'+slug);await p.locator('#ow-ideas-list button').first().waitFor({state:'attached'});await p.goto(base+'/');await editor(p);
   await p.locator('#ow-ideas-list button').first().waitFor({state:'attached'});assert.equal(await p.locator('#ow-check-previous').isVisible(),false,'nothing to look up from the person before');
   await p.goto(base+'/v/'+dragon);await p.locator('#ow-ideas-list button').first().waitFor({state:'attached'});assert.deepEqual(await lines(p),[]);assert.deepEqual(await offered(p),[false,false,false]);
   await wish(p,'make it night');await refused(p);assert.equal(t.posts[2].session_id,null,'the next person starts a chat of their own');await t.done();}}
 {// Signing in while Claude works leaves the progress on the card; nothing there can be pressed in vain.
  const t=await open(desktop,'/',['hold']),p=t.p;await wish(p,'Add a castle');const title=p.locator('#ow-ideas-title');await title.filter({hasText:'Claude is editing your game'}).waitFor();
  await join(p,'early_bird');assert.equal(await title.textContent(),'Claude is editing your game');assert.equal(await p.locator('#ow-ideas-list').isVisible(),false);await t.done();}
 {// Whoever comes after a sign-out finds neither the text about the private game nor its ideas nor a draft.
  const u=await open(desktop,'/',['named','named']),q=u.p,nothingLeft=async()=>{await editor(q);await q.locator('#ow-input').fill('a private draft');await q.locator('#ow-btn-auth').click();
   await q.locator('#ow-btn-auth').filter({hasText:'Sign In'}).waitFor();await q.locator('#ow-ideas-list button').first().waitFor({state:'attached'});
   assert.equal(await q.locator('body').evaluate((b,s)=>b.textContent.includes(s),SAID),false,'nothing about the private game is left on the page');assert.equal(await q.locator('#ow-input').inputValue(),'');};
  await join(q,'castle_fan',true);await wish(q,'Add a castle');await q.waitForURL(/\/v\/[0-9a-f-]{36}$/);await q.locator('#ow-ideas-made').filter({hasText:SAID}).waitFor();
  await q.locator('#ow-ideas-more').click();assert.deepEqual(await ideas(q),IDEAS);
  await nothingLeft();assert.deepEqual(await ideas(q),GENERAL); // signed out while the ideas were open
  await join(q,'castle_fan',true);await wish(q,'Add a castle');await q.locator('#ow-ideas-made').filter({hasText:SAID}).waitFor();
  await nothingLeft();await q.reload();await q.locator('#ow-ideas-list button').first().waitFor({state:'attached'}); // and while the card said what was new
  assert.notEqual(await q.locator('#ow-ideas-title').textContent(),'Your version is ready');await u.done();}
 console.log("The offer of a refused wish: goes on in the visitor's own copy of somebody else's game, stays with the game it was typed for, ends with the click, is not made for an unknown outcome, gives way to other words, says why an image stops it, keeps the keyboard in the editor and is not shown to another person; nothing is sent by itself. The visitor's own game, versions and ideas stay where they are.");
}finally{await browser.close();}
