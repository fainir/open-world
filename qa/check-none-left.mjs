// What a visitor sees when no free edit is left, against `python qa/local.py --lightweight-game --included-beta`.
// The button rests, the reason stands right above it, no press asks the server for anything, and the button comes back by
// itself when the next free edit does. Allowance and answers are this check's own words, so nothing is counted or called.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-none-left.mjs http://127.0.0.1:PORT
import assert from 'node:assert/strict';import {mkdir} from 'node:fs/promises';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);await mkdir('qa/none-left',{recursive:true});
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const none=hours=>({enabled:true,paused:false,remaining:0,next:`in ${hours} hours`}),ONE={enabled:true,paused:false,remaining:1,next:null};
const why=hours=>`No free AI edit left right now. The next one comes back in ${hours} hours.`,STAYS=' Your text stays here while this page is open.';
const box=l=>l.evaluate(e=>{const r=e.getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right}});
async function inSight(l,label){ // inside the window, and nothing lies on top of its middle
 const r=await box(l),v=l.page().viewportSize();assert.ok(r.top>=0&&r.left>=0&&r.bottom<=v.height&&r.right<=v.width,label+' inside the window '+JSON.stringify(r));
 assert.equal(await l.evaluate(e=>{const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return t===e||e.contains(t)}),true,label+' is covered');
}
async function until(what,label){for(const end=Date.now()+20000;!await what();await new Promise(r=>setTimeout(r,25)))if(Date.now()>end)assert.fail('never: '+(typeof label==='string'?label:await label()))}
async function visit(w,h,free,path='/'){
 const touch=w<900,c=await browser.newContext({viewport:{width:w,height:h},isMobile:touch,hasTouch:touch}),t={c,free,errors:[],external:[],posts:[],looks:0,previous:{status:'unknown'}};
 t.answer=route=>route.fulfill({status:503,json:{detail:'Stopped by this check.',code:'unavailable',dispatched:false}});
 await c.addInitScript(()=>{if(window===top)localStorage.setItem('openworld.analytics.v1','off')});
 await c.route('**/*',route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base){t.external.push(u.hostname);return route.abort();}
  if(u.pathname==='/api/creation-allowance'){t.looks++;return route.fulfill({json:t.free});}
  if(u.pathname==='/api/creation-result')return route.fulfill({json:t.previous});
  if(r.method()==='POST'&&u.pathname.startsWith('/api/chat')){t.posts.push(JSON.parse(r.postData()));return t.answer(route);}
  return route.continue();});
 const p=t.p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>t.errors.push(e.message));await p.clock.install();
 Object.assign(t,{send:p.getByRole('button',{name:'Send game change',exact:true}),note:p.locator('#ow-none-left'),words:p.locator('#ow-input'),told:p.locator('#ow-included-status')});
 t.says=text=>until(async()=>await t.note.textContent()===text,async()=>`"${text}", it says "${await t.note.textContent()}"`); // the exact words, nothing more
 t.rests=async()=>assert.equal(await t.send.isDisabled(),true,'the button rests');t.ready=()=>until(()=>t.send.isEnabled(),'the button comes back');
 t.minute=()=>p.clock.fastForward(60000);
 // A forced press does not wait for the editor to stop sliding in, so the button's place is waited for first.
 t.press=async n=>{for(let i=0;i<n;i++)await t.words.press('Enter');await t.send.scrollIntoViewIfNeeded();await inSight(t.send,'the button');await t.send.click({force:true});};
 t.done=async()=>{assert.deepEqual(t.errors,[]);assert.deepEqual(t.external,[]);await c.close()};
 await p.goto(base+path);if(path==='/'){await p.locator('#ow-fab').click();await t.told.filter({hasText:'included attempts'}).waitFor();}
 return t;
}
try{for(const [w,h] of [[320,568],[375,812],[667,375],[812,375],[1280,720],[1440,900]]){
 const at=w+'x'+h+' ',t=await visit(w,h,none(14)),{p,send,note,words}=t;await t.says(why(14));await t.rests();
 // An idea from the list fills the box and is not sent. Nor is anything else, however often somebody presses.
 await p.locator('#ow-examples button').first().click();const wish=await words.inputValue();assert.match(wish,/^Make it snow/);await t.says(why(14)+STAYS);
 assert.equal(await words.evaluate(e=>{e.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));return document.getElementById('ow-status').textContent}),'No free edit left');
 await t.press(5);assert.deepEqual(t.posts,[],at+'nothing was sent');assert.equal(await words.inputValue(),wish);assert.equal(await p.locator('.ow-msg-assistant').count(),0,at+'no error lines');
 // The reason stands where people press, in sight together with the box, and can be read.
 await words.scrollIntoViewIfNeeded();await inSight(note,at+'the reason');await inSight(words,at+'the edit box');
 const reason=await box(note),button=await box(send);assert.ok(reason.bottom<=button.top&&button.top-reason.bottom<80,at+'right above the button '+JSON.stringify({reason,button}));
 const ratio=await note.evaluate(e=>{const n=s=>s.match(/[\d.]+/g).map(Number),mix=(f,b)=>f.slice(0,3).map((v,i)=>v*(f[3]??1)+b[i]*(1-(f[3]??1))),
  light=c=>c.map(v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
  const under=mix(n(getComputedStyle(e).backgroundColor),[12,15,22]),a=light(mix(n(getComputedStyle(e).color),under)),b=light(under);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)});
 assert.ok(ratio>=4.5,at+'contrast '+ratio.toFixed(1));assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,at+'horizontal overflow');
 await p.screenshot({path:`qa/none-left/editor-${w}.png`});
 // While the editor is open the page looks again every minute: the time moves on, then the button comes back with the words still in the box.
 t.free=none(13);await t.minute();await t.says(why(13)+STAYS);await t.rests();
 t.free=ONE;await t.minute();await t.ready();await t.says('');assert.deepEqual(t.posts,[],at+'nothing goes out by itself');
 await send.click();await until(()=>t.posts.length,'the wish goes out');assert.equal(t.posts[0].message,wish);assert.equal(t.posts.length,1);await t.done();
}
{// The page believes in one more edit, the connection has used it: one request, then the same quiet button.
 const t=await visit(375,812,ONE),{p,words,told}=t,USED='The free edits are used up for now, yours or those of your internet connection.';
 t.answer=route=>{t.free=none(14);return route.fulfill({status:429,json:{detail:USED,code:'daily_limit',dispatched:false,included_remaining:0}})};
 await words.fill('Add a red barn');await t.send.click();await t.says(why(14)+STAYS);await t.press(5);assert.equal(t.posts.length,1);assert.equal(await words.inputValue(),'Add a red barn');assert.equal(await told.textContent(),USED);
 // A closed editor asks nothing. Opening it looks at once, and what was said about the limit goes with the limit.
 await p.locator('#ow-panel-close').click();const before=t.looks;await p.clock.fastForward(1800000);await p.waitForTimeout(300);assert.equal(t.looks,before);
 t.free=ONE;await p.locator('#ow-fab').click();await t.ready();await told.filter({hasText:/^1 included attempts left/}).waitFor();assert.equal(await words.inputValue(),'Add a red barn');
 assert.equal(await p.locator('#ow-ideas-title').textContent(),'Change this game with words','the card over the game does not say it any more');
 // An own key is never held up. Back on the free edits the page looks at once as well.
 const source=p.locator('#ow-funding');t.free=none(9);await p.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));await t.says(why(9)+STAYS);
 await source.selectOption('byok');await t.says('');await t.ready();await source.selectOption('included');await t.says(why(9)+STAYS);await t.rests();
 await source.selectOption('byok');t.free=ONE;await source.selectOption('included');await t.ready();await t.says('');
 // Another person signs in beside this window: their free edits count here at once.
 t.free=none(9);await p.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));await t.says(why(9)+STAYS);t.free=ONE;
 const other=await t.c.newPage();await other.goto(base+'/privacy');await other.evaluate(()=>localStorage.setItem('ow_guest_token','another-guest-in-the-same-browser-000000000'));await t.ready();await t.says('');await t.done();}
{// The answer to the last free edit was lost on the way. Words sent again would only come back as an error, so the button rests, and the line names the one that fetches the result.
 const t=await visit(375,812,ONE),{p,words}=t;t.answer=route=>{t.free=none(24);return route.abort('timedout')};await words.fill('Add a windmill');await t.send.click();
 await t.says(why(24)+' Your last edit may be saved: press Check previous edit above.'+STAYS);await t.rests();await t.press(5);assert.equal(t.posts.length,1);
 const check=p.locator('#ow-check-previous'),saved='22222222-2222-4222-8222-222222222222';await check.click();await t.told.filter({hasText:'The previous result is unconfirmed'}).waitFor();await t.rests();
 t.previous={status:'complete',version_id:saved};await check.click();await p.locator(`#ow-open-previous[href="/v/${saved}"]`).waitFor();assert.equal(t.posts.length,1);await t.done();}
{// A wish typed on the page of the world maker: it waits in the editor, is not sent, and the button says why.
 const t=await visit(375,812,none(5),'/ai-open-world-game-maker'),{p,words}=t;await p.locator('#wish').fill('A city on clouds');await p.locator('#make').evaluate(f=>f.requestSubmit());await p.waitForURL('**/?preview=base');
 await p.locator('#ow-panel.ow-open').waitFor();await t.says(why(5)+STAYS);await t.rests();await t.press(3);assert.equal(await words.inputValue(),'A city on clouds');assert.deepEqual(t.posts,[]);await t.done();}
console.log('None left: the reason stands right above the resting button, no press is sent, the words stay, the button comes back by itself, when the editor opens and when another person signs in, an own key is not held up, a lost last answer can be fetched; 320x568, 375x812, 667x375, 812x375, 1280x720 and 1440x900, no page errors or external requests.');
}finally{await browser.close();}
