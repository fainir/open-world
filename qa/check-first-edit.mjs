// First AI edit over the game, against `python qa/local.py --lightweight-game --included-beta`.
// Synthetic provider only: no model call or real allowance. Check portrait layout at 320 and 375,
// then exercise the edit flow in fresh anonymous contexts at 375 and 1440.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-first-edit.mjs http://127.0.0.1:PORT
import assert from 'node:assert/strict';import {mkdir} from 'node:fs/promises';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);await mkdir('qa/first-edit',{recursive:true});
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const phone={viewport:{width:375,height:812},isMobile:true,hasTouch:true},desktop={viewport:{width:1440,height:900}};
async function fresh(options,setup){
 const c=await browser.newContext(options),errors=[],posts=[],external=[];let hold=null,fail=null;
 // Headless Chrome exposes a share sheet that never opens or settles; check the copy-link dialog here
 // (qa/check-share-prompt.mjs covers the share sheet with a recorder).
 await c.addInitScript(setup=>{if(window!==top)return;Object.defineProperty(Navigator.prototype,'share',{configurable:true,value:undefined});localStorage.setItem('openworld.analytics.v1','off');for(const [k,v] of Object.entries(setup||{}))localStorage.setItem(k,v);},setup);
 await c.route('**/*',async route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base){external.push(u.hostname);return route.abort();}
  if(r.method()==='POST'&&u.pathname.startsWith('/api/')){posts.push({path:u.pathname,body:r.postData()?JSON.parse(r.postData()):null});
   if(u.pathname.startsWith('/api/chat')&&fail){const f=fail;fail=null;return route.fulfill({status:503,json:f});}
   if(u.pathname.startsWith('/api/chat')&&hold){const h=hold;hold=null;return h(route);}}
  return route.continue();});
 const p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));
 return {c,p,errors,posts,external,holdNext(){return new Promise(resolve=>{hold=route=>resolve(route)})},failNext(json){fail=json}};
}
const card=p=>p.locator('#ow-ideas-card'),pill=p=>p.locator('#ow-ideas-pill');
async function openHomeIdeas(p){
 await pill(p).click();await card(p).waitFor();
}
async function noOverflow(p,label){
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,label+' horizontal overflow');
 const box=await card(p).boundingBox(),vw=p.viewportSize().width,vh=p.viewportSize().height;
 assert.ok(box.x>=0&&box.y>=0&&box.x+box.width<=vw&&box.y+box.height<=vh,label+' card inside viewport '+JSON.stringify(box));
 for(const b of await card(p).locator('button:visible').all()){const r=await b.boundingBox();assert.ok(r.height>=44&&r.width>=44,label+' 44px target '+(await b.textContent()));}
}
async function verifyPortraitEditButton(width) {
 const t=await fresh({...phone,viewport:{width,height:phone.viewport.height}});
 try{
  await t.p.goto(base+'/');
  const button=pill(t.p);
  await button.waitFor();
  assert.equal(await button.textContent(),'Try an edit · 2 free AI edits left');
  const box=await button.boundingBox();
  assert.ok(box.x>=width/2&&box.x+box.width<=width,`${width}px edit button stays on the right of the game controls`);
  assert.ok(box.height>=44&&box.width>=44,`${width}px edit button tap target`);
 }finally{await t.c.close();}
}
try{
for(const width of [320,375])await verifyPortraitEditButton(width);
for(const [width,options] of [[375,phone],[1440,desktop]]){
 const t=await fresh(options),p=t.p;const shot=name=>p.screenshot({path:`qa/first-edit/${name}-${width}.png`});
 await p.goto(base+'/');
 await pill(p).waitFor();
 assert.equal(await pill(p).textContent(),'Try an edit · 2 free AI edits left');
 if(width===1440)await p.locator('#ow-fab').click();
 await openHomeIdeas(p);
 assert.equal(await card(p).evaluate(el=>el===document.activeElement),true);
 assert.equal(t.posts.some(post=>post.path.startsWith('/api/chat')),false);
 assert.equal(await p.locator('#ow-ideas-title').textContent(),'Change this game with words');
 assert.equal(await p.locator('#ow-ideas-left').textContent(),'2 free AI edits left');
 const chips=await p.locator('#ow-ideas-list button').allTextContents();
 assert.deepEqual(chips.map(x=>x.split(' ').slice(1).join(' ')),['Make it snow','Turn the sky purple','Add a dragon','Write your own']);
 const panelOpen=await p.locator('#ow-panel.ow-open').count();assert.equal(panelOpen,width===1440?1:0);
 if(width===1440){const box=await card(p).boundingBox();assert.ok(box.x+box.width<=1440-300,'desktop card stays over the game, left of the editor');}
 else{const box=await card(p).boundingBox();assert.ok(box.y>812/2,'phone card sits low, within thumb reach');}
 await noOverflow(p,width+' ideas');await shot('ideas');
 // Hide folds it into a small button that keeps the count; the choice survives a reload.
 await p.locator('#ow-ideas-hide').click();await pill(p).waitFor();assert.equal(await card(p).isVisible(),false);
 assert.equal(await pill(p).textContent(),'Try an edit · 2 free AI edits left');await shot('collapsed');
 await p.reload();await pill(p).waitFor();assert.equal(await card(p).isVisible(),false);await pill(p).click();await card(p).waitFor();
 if(width===1440){// Clicking into the game to play folds the card away.
  await p.mouse.click(300,700);await pill(p).waitFor();await pill(p).click();await card(p).waitFor();}
 // One click: the idea fills and submits the normal included edit, with visible progress.
 const pending=t.holdNext();await p.locator('#ow-ideas-list button',{hasText:'Make it snow'}).click();const route=await pending;
 const sent=t.posts.at(-1);assert.equal(sent.path,'/api/chat/idea');assert.equal(sent.body.funding,'included');assert.equal(sent.body.api_key,undefined);
 assert.match(sent.body.message,/^Make it snow: /);assert.match(sent.body.request_id,/^[0-9a-f-]{36}$/);
 assert.equal(await p.locator('#ow-ideas-title').textContent(),'Claude is editing your game');
 await p.locator('#ow-ideas-time',{hasText:'0:01'}).waitFor();
 assert.match(await p.locator('#ow-ideas-stage').textContent(),/Claude/);
 assert.ok(parseFloat(await p.locator('#ow-ideas-bar').evaluate(e=>e.style.width))>0);
 assert.equal(await p.locator('#ow-ideas-list').isVisible(),false);await noOverflow(p,width+' working');await shot('working');
 await route.continue();
 // Success opens the private version and asks to share it.
 await p.waitForURL(/\/v\/[0-9a-f-]{36}$/);await p.locator('#ow-ideas-title',{hasText:'Your version is ready'}).waitFor();
 await p.locator('#ow-ideas-left',{hasText:'1 free AI edit left'}).waitFor();
 assert.equal(await p.locator('#ow-ideas-share').textContent(),'Share your version');assert.equal(await p.locator('#ow-ideas-more').isVisible(),true);
 await noOverflow(p,width+' ready');await shot('ready');
 await p.locator('#ow-ideas-share').click();await p.locator('#ow-share-modal.ow-show').waitFor();
 assert.equal(t.posts.at(-1).path,'/api/versions/share');assert.match(await p.locator('#ow-share-link').inputValue(),/\/shared\/[A-Za-z0-9_-]+$/);
 await shot('shared');await p.locator('#ow-share-close').click();
 // The share prompt is done after sharing; a reload shows no ideas to a now-returning editor.
 await p.reload();await p.locator('#ow-included-status',{hasText:'1 included attempts'}).waitFor({state:'attached'});await p.waitForTimeout(300);
 assert.equal(await p.locator('#ow-ideas').isVisible(),false);
 assert.deepEqual(t.errors,[]);assert.deepEqual(t.external,[]);await t.c.close();
}
 // Phone: a failure keeps the draft and says why; ideas remain while edits are left; the last edit says none remain.
 {const t=await fresh(phone),p=t.p;await p.goto(base+'/');await openHomeIdeas(p);
  t.failNext({detail:'Shared beta budget is paused. Play stays free.',code:'budget_paused',dispatched:false});
  await p.locator('#ow-ideas-list button',{hasText:'Add a dragon'}).click();
  await p.locator('#ow-ideas-title',{hasText:'That edit did not finish'}).waitFor();
  assert.equal(await p.locator('#ow-ideas-sub').textContent(),'Shared beta budget is paused. Play stays free.');
  assert.equal(await p.locator('#ow-ideas-note').textContent(),'Your text stays in the editor.');
  assert.equal(await p.locator('#ow-ideas-left').isVisible(),false);
  assert.equal(await p.locator('#ow-ideas-list button').count(),4);await noOverflow(p,'375 failed');await p.screenshot({path:'qa/first-edit/failed-375.png'});
  const postsBeforePlay=t.posts.length;
  await p.getByRole('button',{name:'Keep playing',exact:true}).tap();await pill(p).waitFor();
  assert.equal(await card(p).isVisible(),false);
  assert.equal(await p.locator('#ow-panel.ow-open').count(),0);
  assert.equal(t.posts.length,postsBeforePlay);
  await pill(p).click();await card(p).waitFor();
  await p.locator('#ow-ideas-list button',{hasText:'Write your own'}).click();await p.locator('#ow-panel.ow-open').waitFor();
  assert.match(await p.locator('#ow-input').inputValue(),/^Add a big friendly dragon /);await p.locator('#ow-panel-close').click();
  // Typed edits keep the original path.
  t.failNext({detail:'Synthetic typed failure.',dispatched:false});await p.locator('#ow-fab').click();await p.locator('#ow-input').fill('A small typed change');
  await p.getByRole('button',{name:'Send game change',exact:true}).click();await p.locator('#ow-messages',{hasText:'Synthetic typed failure.'}).waitFor();
  assert.equal(await p.getByRole('button',{name:'Keep playing',exact:true}).isVisible(),false);
  assert.equal(t.posts.at(-1).path,'/api/chat');await p.locator('#ow-panel-close').click();
  await p.locator('#ow-ideas-list button',{hasText:'Turn the sky purple'}).click();await p.waitForURL(/\/v\//);
  await p.locator('#ow-ideas-title',{hasText:'Your version is ready'}).waitFor();await p.locator('#ow-ideas-left',{hasText:'1 free AI edit left'}).waitFor();
  const before=p.url();await p.locator('#ow-ideas-more').click();await p.locator('#ow-ideas-list button',{hasText:'Make it snow'}).click();await p.waitForURL(u=>u.href!==before);
  await p.locator('#ow-ideas-left',{hasText:'No free AI edits left right now'}).waitFor();
  assert.equal(await p.locator('#ow-ideas-more').isVisible(),false);assert.match(await p.locator('#ow-ideas-note').textContent(),/^The next one comes back in 24 hours\. You can keep playing/);
  await noOverflow(p,'375 none left');await p.screenshot({path:'qa/first-edit/none-left-375.png'});
  assert.deepEqual(t.errors,[]);assert.deepEqual(t.external,[]);await t.c.close();}
 // Disclose the key requirement before a visitor sends the first image edit.
 for(const [width,options] of [[375,phone],[1440,desktop]]){
  const t=await fresh(options),p=t.p;await p.goto(base+'/');
  const open=p.locator('#ow-fab');
  if(width===375)await open.tap();else await open.press('Enter');
  await p.waitForFunction(()=>document.getElementById('ow-panel').getBoundingClientRect().right<=innerWidth);
  const note=p.locator('#ow-img-key-note');
  assert.equal(await note.textContent(),'');
  const chooser=p.waitForEvent('filechooser');
  const attach=p.getByRole('button',{name:'Attach an image',exact:true});
  if(width===375)await attach.tap();else await attach.press('Enter');
  await (await chooser).setFiles({
   name:'fixture.png',mimeType:'image/png',
   buffer:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aSfoAAAAASUVORK5CYII=','base64')
  });
  await p.locator('#ow-img-preview').waitFor();
  await note.filter({hasText:'Image edits use your Anthropic API key.'}).waitFor();
  const remove=p.getByRole('button',{name:'Remove attached image',exact:true});
  const box=await note.boundingBox(),removeBox=await remove.boundingBox();
  assert.ok(box.x>=0&&box.y>=0&&box.x+box.width<=width&&box.y+box.height<=options.viewport.height);
  assert.ok(removeBox.y+removeBox.height<=box.y,'Remove stays above the notice even for a tiny image');
  await p.locator('#ow-use-own-key').click();
  await p.locator('#ow-apikey-modal.ow-show').waitFor();
  await p.locator('#ow-apikey-close').click();
  assert.equal(await note.isVisible(),true);
  await remove.click();
  assert.equal(await note.textContent(),'');
  assert.equal(await p.locator('#ow-img-preview').isVisible(),false);
  assert.deepEqual(t.posts,[]);assert.deepEqual(t.errors,[]);await t.c.close();
 }
 // A pasted game design: too long says so at once and sends nothing; cut to fit, it goes out whole.
 for(const [width,options] of [[375,phone],[1440,desktop]]){
  // The fixture's four tries for one address are used up above, and with none left the button rests. This visitor has one.
  const t=await fresh(options),p=t.p;await t.c.route('**/api/creation-allowance',route=>route.fulfill({json:{enabled:true,paused:false,remaining:1,next:null}}));
  await p.goto(base+'/');await p.locator('#ow-fab').click();await p.locator('#ow-panel.ow-open').waitFor();
  const box=p.locator('#ow-input'),note=p.locator('#ow-length-note'),send=p.getByRole('button',{name:'Send game change',exact:true});
  await box.fill('A rule of my game. '.repeat(2400));
  assert.equal(await note.textContent(),'This text has 45,599 characters and one edit can read 40,000. Keep the part you want to see first, then send the rest as your next edit.');
  await p.waitForFunction(()=>document.getElementById('ow-panel').getBoundingClientRect().right<=innerWidth);
  const r=await note.boundingBox();assert.ok(r.x>=0&&r.x+r.width<=width&&r.y+r.height<=options.viewport.height,'length note inside the screen '+JSON.stringify(r));
  await p.screenshot({path:`qa/first-edit/too-long-${width}.png`});
  await send.click();await p.waitForTimeout(300);
  assert.equal(t.posts.some(x=>x.path.startsWith('/api/chat')),false);assert.equal((await box.inputValue()).length,45600);
  assert.equal(await p.locator('#ow-messages .ow-msg').count(),0);
  const design='A rule of my game. '.repeat(2100).trim();await box.fill(design);assert.equal(await note.textContent(),'');
  // Look at the request and stop it there.
  const pending=t.holdNext();await send.click();const route=await pending;
  const sent=t.posts.filter(x=>x.path==='/api/chat');assert.equal(sent.length,1);assert.equal(sent[0].body.message,design);await route.abort();
  assert.deepEqual(t.errors,[]);assert.deepEqual(t.external,[]);await t.c.close();
 }
 // Returning editors and own-key mode never see the ideas card.
 for(const setup of [{ow_session_id:'00000000-0000-4000-8000-000000000000'},{ow_ai_funding:'byok'}]){
  const t=await fresh(desktop,setup),p=t.p;await p.goto(base+'/');await p.locator('#ow-included-status').filter({hasText:/attempts|Anthropic/}).waitFor();await p.waitForTimeout(300);
  assert.equal(await p.locator('#ow-ideas').isVisible(),false,JSON.stringify(setup));await t.c.close();}
 console.log('320/375: the portrait edit button stays clear of the game controls and keeps a 44px tap target.');
 console.log('375/1440: ideas over the game with the plain free-edit count, hide/restore, one-click included edit on /api/chat/idea with live progress, private version, share prompt and link, failure detail with ideas kept, typed edits on /api/chat, none-left copy, image-edit key disclosed before sending, no card for returning or own-key editors; no overflow, 44px targets, no page errors or external requests.');
}finally{await browser.close();}
