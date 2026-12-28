// A wish whose answer could not be used, against `python qa/local.py --lightweight-game --included-beta --network-tries 40`.
// Synthetic provider only: "fixture misfit" and "fixture cut off" fail once, then work when the request says what was wrong
// with the last answer; "fixture never fits" always fails. Sends 9 of the 10 edits an hour that one address has.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-try-again.mjs http://127.0.0.1:PORT
import assert from 'node:assert/strict';import {mkdir} from 'node:fs/promises';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);await mkdir('qa/try-again',{recursive:true});
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const NO_FIT="Claude's change did not fit into your game, so nothing was saved and your game is as it was. The same wish often works on the next try.";
const CUT_OFF='Claude could not finish this change, so nothing was saved and your game is as it was. The next try makes a smaller version of it.';
const AGAIN='Try the same wish again';
async function open(options,path){
 const c=await browser.newContext(options),errors=[],posts=[],external=[];
 await c.addInitScript(()=>{if(window===top)localStorage.setItem('openworld.analytics.v1','off')});
 await c.route('**/*',async route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base){external.push(u.hostname);return route.abort();}
  if(r.method()==='POST'&&u.pathname.startsWith('/api/chat'))posts.push({path:u.pathname,...JSON.parse(r.postData())});
  return route.continue();});
 const p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));await p.goto(base+path);
 return {c,p,posts,errors,external,async done(){assert.deepEqual(errors,[]);assert.deepEqual(external,[]);await c.close();}};
}
const send=async(p,text)=>{if(!await p.locator('#ow-panel.ow-open').count())await p.locator('#ow-fab').click();await p.locator('#ow-panel.ow-open').waitFor();
 await p.waitForFunction(()=>document.getElementById('ow-panel').getBoundingClientRect().right<=innerWidth);
 await p.locator('#ow-input').fill(text);await p.getByRole('button',{name:'Send game change',exact:true}).click();};
const refused=async(p,why,left)=>{await p.locator('#ow-ideas-title').filter({hasText:'That edit did not finish'}).waitFor({state:'attached'});
 await p.locator('#ow-included-status').filter({hasText:why+' '+left}).waitFor({state:'attached'});};
async function seen(p,locator,label){ // whole inside the window, large enough for a finger, and nothing lies on top of it
 const r=await locator.boundingBox(),v=p.viewportSize();assert.ok(r&&r.x>=0&&r.y>=0&&r.x+r.width<=v.width&&r.y+r.height<=v.height,label+' inside the window '+JSON.stringify(r));
 assert.ok(r.height>=44,label+' is '+r.height+'px high');
 assert.equal(await locator.evaluate(e=>{const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return t===e||e.contains(t)}),true,label+' is covered');
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,label+': the page is wider than the window');
}
function again(posts,wish){ // the second request is the visitor's own new try: a new reference, the same words, the same chat
 const [first,second]=posts.slice(-2);assert.equal(first.path,'/api/chat');assert.equal(second.path,'/api/chat/again');
 assert.equal(first.message,wish);assert.equal(second.message,wish);assert.notEqual(second.request_id,first.request_id);assert.match(second.session_id,/^[0-9a-f-]{36}$/);
}
const phone={viewport:{width:375,height:812},isMobile:true,hasTouch:true};
try{
 {// Phone: typed in the editor, which covers the game. The words and the button stand in the chat.
  const t=await open(phone,'/'),p=t.p;await send(p,'fixture misfit');await refused(p,NO_FIT,'1 free AI edit left.');
  const button=p.locator('#ow-again');assert.equal(await p.locator('.ow-msg-assistant .ow-bubble').last().textContent(),NO_FIT);await seen(p,button,'375 editor button');
  assert.equal(await p.locator('#ow-input').inputValue(),'fixture misfit');assert.equal(await p.locator('#ow-check-previous').isVisible(),false);
  await p.waitForTimeout(400);assert.equal(t.posts.length,1,'nothing is sent by itself');await p.screenshot({path:'qa/try-again/editor-375.png'});
  await button.tap();await p.waitForURL(/\/v\/[0-9a-f-]{36}$/);again(t.posts,'fixture misfit');await t.done();}
 {// The smallest phone: the same, and after a reload the offer waits in the small button over the game.
  const t=await open({...phone,viewport:{width:320,height:568}},'/'),p=t.p;await send(p,'fixture misfit');await refused(p,NO_FIT,'1 free AI edit left.');
  await seen(p,p.locator('#ow-again'),'320 editor button');await p.waitForTimeout(400);await p.screenshot({path:'qa/try-again/editor-320.png'});await p.reload();
  const pill=p.locator('#ow-ideas-pill');await pill.filter({hasText:'Try your wish again'}).waitFor();await p.waitForTimeout(500);await pill.tap();
  await seen(p,p.locator('#ow-ideas-again'),'320 card button after a reload');assert.equal(await p.locator('#ow-ideas-sub').textContent(),NO_FIT);
  await p.screenshot({path:'qa/try-again/card-320.png'});assert.equal(t.posts.length,1,'a reload sends nothing');await t.done();}
 {// Computer: the card over the game has the same words and the button above the ideas.
  const t=await open({viewport:{width:1440,height:900}},'/'),p=t.p;await send(p,'fixture misfit');await refused(p,NO_FIT,'1 free AI edit left.');
  const button=p.locator('#ow-ideas-again');assert.equal(await p.locator('#ow-ideas-sub').textContent(),NO_FIT);await seen(p,button,'1440 card button');
  assert.equal(await p.locator('#ow-ideas-left').textContent(),'1 free AI edit left');assert.equal(await p.locator('#ow-ideas-list button').count(),4);
  await p.screenshot({path:'qa/try-again/card-1440.png'});await button.click();await p.waitForURL(/\/v\/[0-9a-f-]{36}$/);again(t.posts,'fixture misfit');
  await p.locator('#ow-ideas-title').filter({hasText:'Your version is ready'}).waitFor();await p.frameLocator('#ow-game').getByText('Claude created a small blue zone.',{exact:true}).waitFor();
  const chat=await p.locator('.ow-msg .ow-bubble').allTextContents();assert.deepEqual(chat,['fixture misfit',NO_FIT,'fixture misfit','A small blue zone appeared.']);
  assert.equal(await p.getByRole('button',{name:AGAIN}).count(),0,'offered no more');await t.done();}
 {// Phone on its side, a preview of the city, an answer that was cut off: still offered after a reload.
  const t=await open({viewport:{width:812,height:375},isMobile:true,hasTouch:true},'/?preview=base'),p=t.p;await send(p,'fixture cut off');await refused(p,CUT_OFF,'1 free AI edit left.');
  await p.locator('#ow-panel-close').click();await p.waitForFunction(()=>document.getElementById('ow-panel').getBoundingClientRect().left>=innerWidth);
  for(const when of ['','after a reload ']){
   const button=p.locator('#ow-ideas-again');
   if(when){const pill=p.locator('#ow-ideas-pill');await pill.filter({hasText:'Try your wish again'}).waitFor();await p.waitForTimeout(500);await pill.tap();} // the game plays by itself, the card is folded
   await button.waitFor();assert.equal(await p.locator('#ow-ideas-sub').textContent(),CUT_OFF);
   assert.equal(await p.locator('#ow-ideas-sub').isVisible(),true,when+'the reason is readable on a low screen');await seen(p,button,when+'812x375 card button');
   if(!when){await p.screenshot({path:'qa/try-again/card-812x375.png'});await p.reload();}
  }
  assert.equal(t.posts.length,1,'a reload sends nothing');await p.locator('#ow-ideas-again').tap();await p.waitForURL(/\/v\/[0-9a-f-]{36}$/);again(t.posts,'fixture cut off');await t.done();}
 {// The same words sent with the normal button are a new try as well. With no try left there is no button any more.
  const t=await open(phone,'/'),p=t.p;await send(p,'fixture never fits');await refused(p,NO_FIT,'1 free AI edit left.');
  await p.getByRole('button',{name:'Send game change',exact:true}).tap();await refused(p,NO_FIT,'No free AI edits left right now.');
  assert.equal(t.posts.length,2);assert.notEqual(t.posts[0].request_id,t.posts[1].request_id);assert.equal(t.posts[1].path,'/api/chat');
  assert.deepEqual(await p.locator('.ow-msg .ow-bubble').allTextContents(),['fixture never fits',NO_FIT,'fixture never fits',NO_FIT]);
  assert.equal(await p.locator('#ow-again').isVisible(),false);await p.locator('#ow-panel-close').click();
  assert.equal(await p.locator('#ow-ideas-again').isVisible(),false);await p.locator('#ow-ideas-left').filter({hasText:'No free AI edits left right now'}).waitFor();
  await p.screenshot({path:'qa/try-again/none-left-375.png'});await t.done();}
 console.log('A refused wish: plain words in the chat and on the card, one button that sends the same words as a new try with a new reference, nothing sent by itself or by a reload, the normal button works too, no button without a free try; 320, 375, 812x375 and 1440, no page errors or external requests.');
}finally{await browser.close();}
