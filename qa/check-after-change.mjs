// What a player sees when a change is finished, against `python qa/local.py --lightweight-game --included-beta --network-tries 40`.
// The card over the game says what Claude built and how to play it, the editor shows the whole answer with the edit box and
// the closing cross in sight, and the next ideas are the ones Claude named for this world. Synthetic provider only.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-after-change.mjs http://127.0.0.1:PORT
import assert from 'node:assert/strict';import {mkdir} from 'node:fs/promises';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);await mkdir('qa/after-change',{recursive:true});
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const SAID='A stone castle now stands on the meadow just ahead of you, with a gate, four corner towers and a tall keep in the middle. Walk through the gate, or climb its walls to reach the top.';
const IDEAS=['Add a moat with a drawbridge in front of the gate','Put guards on the towers that shoot at the player','Add a flag on top of the keep that waves in the wind'];
const box=l=>l.evaluate(e=>{const r=e.getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,height:r.height}});
async function onTop(l,label){ // inside the window, large enough for a finger, and nothing lies on top of its middle
 const r=await box(l),v=l.page().viewportSize();assert.ok(r.top>=0&&r.left>=0&&r.bottom<=v.height&&r.right<=v.width,label+' inside the window '+JSON.stringify(r));
 assert.ok(r.height>=44,label+' is '+r.height+' px high');
 assert.equal(await l.evaluate(e=>{const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return t===e||e.contains(t)}),true,label+' is covered');
}
try{for(const [w,h] of [[320,568],[375,812],[667,375],[812,375],[1280,720],[1440,900]]){
 const at=w+'x'+h+' ',touch=w<900,c=await browser.newContext({viewport:{width:w,height:h},isMobile:touch,hasTouch:touch}),errors=[],posts=[],external=[];
 await c.addInitScript(()=>{if(window===top)localStorage.setItem('openworld.analytics.v1','off')});
 await c.route('**/*',async route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base){external.push(u.hostname);return route.abort();}
  if(r.method()!=='POST'||!u.pathname.startsWith('/api/chat'))return route.continue();
  posts.push([u.pathname,JSON.parse(r.postData()).message]);
  if(posts.length>1)return route.fulfill({status:503,json:{detail:'Stopped by this check.',code:'budget_paused',dispatched:false}});
  const answer=await route.fetch();return route.fulfill({response:answer,json:{...await answer.json(),description:SAID,suggestions:IDEAS}});});
 const p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));
 await p.goto(base+'/');await p.locator('#ow-fab').click();await p.locator('#ow-input').fill('add a castle');
 await p.getByRole('button',{name:'Send game change',exact:true}).click();await p.waitForURL(/\/v\/[0-9a-f-]{36}$/);
 // 1. The card over the game.
 const card=p.locator('#ow-ideas-card'),made=p.locator('#ow-ideas-made');await p.locator('#ow-ideas-title').filter({hasText:'Your version is ready'}).waitFor();
 assert.equal(await made.textContent(),SAID);assert.equal(await made.isVisible(),true,at+'what is new stands on the card');
 assert.equal(await made.evaluate(e=>e.scrollHeight>e.clientHeight+1),false,at+'all of it can be read');
 const whole=await box(card);assert.ok(whole.top>=0&&whole.bottom<=h&&whole.left>=0&&whole.right<=w,at+'card inside the window '+JSON.stringify(whole));
 await p.screenshot({path:`qa/after-change/card-${w}.png`});
 // 2. The editor. On a computer it opens by itself, on a phone with the button in the corner.
 const cross=p.locator('#ow-panel-close');if(touch){assert.equal(await cross.isVisible(),false);await p.locator('#ow-fab').tap();}
 await p.waitForFunction(()=>document.getElementById('ow-panel').getBoundingClientRect().right<=innerWidth);
 if(h>=600)assert.equal(await p.locator('#ow-panel').evaluate(e=>e.scrollTop),0,at+'the editor opens at its top');
 const answer=p.locator('.ow-msg-assistant .ow-bubble').last();assert.equal(await answer.textContent(),SAID);
 const chat=await box(p.locator('#ow-messages')),read=await box(answer),edit=await box(p.locator('.ow-input-area'));
 assert.ok(chat.height>=200,at+'the chat is '+chat.height+' px high');
 if(h>=700)assert.ok(read.top>=chat.top&&read.bottom<=Math.min(chat.bottom,edit.top),at+'the whole answer can be read '+JSON.stringify({chat,read,edit}));
 await onTop(p.locator('#ow-input'),at+'edit box');await onTop(cross,at+'closing cross');
 const signIn=await box(p.locator('#ow-btn-auth')),x=await box(cross);assert.ok(signIn.right<=x.left||signIn.top>=x.bottom||signIn.bottom<=x.top,at+'the cross lies over a button '+JSON.stringify({signIn,x}));
 if(w<=600)assert.ok((await box(p.locator('#ow-panel'))).top>=52,at+'the editor starts below the buttons in the corners');
 if(w>600){const beside=await box(card);assert.ok(beside.left>=0&&beside.right<=w-300,at+'the card fits beside the editor '+JSON.stringify(beside));}
 assert.deepEqual(await p.locator('#ow-sugg-list button').allTextContents(),IDEAS);
 if(h>=700)await onTop(p.locator('#ow-sugg-list button').first(),at+'first idea');
 await p.screenshot({path:`qa/after-change/editor-${w}.png`});
 await p.locator('#ow-panel').evaluate(e=>{e.scrollTop=e.scrollHeight});await onTop(cross,at+'closing cross at the end of the editor');
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,at+'horizontal overflow');
 await cross.click();await p.locator('#ow-panel.ow-open').waitFor({state:'detached'});assert.equal(await cross.isVisible(),false);
 await p.waitForFunction(()=>document.getElementById('ow-panel').getBoundingClientRect().left>=innerWidth); // slid away
 // 3. The next ideas are Claude's for this world, one click each; somebody else's game gets the general ones.
 await p.locator('#ow-ideas-more').click();const list=p.locator('#ow-ideas-list button');
 assert.deepEqual((await list.allTextContents()).slice(0,3),IDEAS);assert.equal(await list.count(),4);
 const tall=await box(card);assert.ok(tall.top>=0&&tall.bottom<=h,at+'ideas inside the window '+JSON.stringify(tall));await p.screenshot({path:`qa/after-change/ideas-${w}.png`});
 const kept=await list.first().textContent();await list.first().evaluate(b=>{b.textContent='x'.repeat(480)});
 assert.equal(await card.evaluate(e=>e.scrollWidth>e.clientWidth),false,at+'a word without an end makes the card wider');await list.first().evaluate((b,t)=>{b.textContent=t},kept);
 await list.nth(1).click();await p.locator('#ow-ideas-title').filter({hasText:'That edit did not finish'}).waitFor();
 assert.deepEqual(posts,[['/api/chat','add a castle'],['/api/chat/idea',IDEAS[1]]]);
 if(w===375){
  const slug=await p.evaluate(async id=>(await (await fetch('/api/versions/share',{method:'POST',headers:{'Content-Type':'application/json','X-OpenWorld-Guest':localStorage.getItem('ow_guest_token')},body:JSON.stringify({version_id:id})})).json()).share_slug,p.url().split('/').pop());
  const other=await c.newPage();await other.goto(base+'/remix/'+slug);await other.locator('#ow-ideas-list button').first().waitFor();
  assert.deepEqual((await other.locator('#ow-ideas-list button').allTextContents()).map(t=>t.split(' ').slice(1).join(' ')),['Make it snow','Turn the sky purple','Add a dragon','Write your own']);
  // Somebody else in this browser does not find the text about the private change.
  assert.equal(await p.evaluate(()=>sessionStorage.getItem('ow_preview_what_is_new')),SAID);
  await other.evaluate(()=>localStorage.setItem('ow_guest_token','another-guest-in-the-same-browser-000000000'));
  await p.waitForFunction(()=>sessionStorage.getItem('ow_preview_what_is_new')===null);
 }
 assert.deepEqual(errors,[]);assert.deepEqual(external,[]);await c.close();
}
console.log('After a change: the card says what is new and how to play it, the editor shows the whole answer, the edit box and the cross stay in sight, the next ideas are the ones for this world; 320x568, 375x812, 667x375, 812x375, 1280x720 and 1440x900, no page errors or external requests.');
}finally{await browser.close();}
