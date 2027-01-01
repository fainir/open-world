// The list of games as a visitor of the city meets it, against `python qa/local.py --lightweight-game`.
// The button says that there is more to play, the list says that it is free, each of our worlds says what you do there,
// nobody reads "0 stars", a game somebody made keeps its maker's name, and a press on a picture or on Play opens it.
// Usage: PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node qa/check-games-list.mjs http://127.0.0.1:PORT
import assert from 'node:assert/strict';import {mkdir} from 'node:fs/promises';import {pathToFileURL} from 'node:url';
const base=process.argv[2];assert.equal(new URL(base).hostname,'127.0.0.1');
const {chromium}=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);await mkdir('qa/games-list',{recursive:true});
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const real=await (await fetch(base+'/api/store/versions?sort=picks&page=0&limit=20')).json(),ours=real.versions.filter(v=>v.short);
assert.equal(ours.length,15,'the server names fifteen worlds with a line of their own');
const HARD='"><img src=x onerror=window.bad=1>',theirs={...real.versions[0],id:'33333333-3333-4333-8333-333333333333',title:HARD,picture:null,short:null,username:'somebody',star_count:3,published_at:'2026-11-05T10:00:00'};
const inside=async(l,label)=>{const r=await l.evaluate(e=>{const r=e.getBoundingClientRect();return {top:r.top,left:r.left,bottom:r.bottom,right:r.right,w:innerWidth,h:innerHeight,wide:e.scrollWidth-e.clientWidth}});
 assert.ok(r.top>=0&&r.left>=0&&r.bottom<=r.h&&r.right<=r.w&&r.wide<=0,label+' '+JSON.stringify(r));return r};
const contrast=l=>l.evaluate(e=>{const n=s=>s.match(/[\d.]+/g).map(Number),mix=(f,b)=>f.slice(0,3).map((v,i)=>v*(f[3]??1)+b[i]*(1-(f[3]??1))),light=c=>c.map(v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
 const chain=[];for(let x=e;x;x=x.parentElement)chain.unshift(n(getComputedStyle(x).backgroundColor));const under=chain.reduce((b,f)=>mix(f,b),[12,15,22]),a=light(mix(n(getComputedStyle(e).color),under)),b=light(under);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)});
try{for(const [w,h] of [[320,568],[375,812],[812,375],[768,1024],[1280,720]]){
 const touch=w<900,at=w+'x'+h+' ',c=await browser.newContext({viewport:{width:w,height:h},isMobile:touch,hasTouch:touch}),errors=[],external=[],opened=[];
 await c.addInitScript(()=>{if(window===top)localStorage.setItem('openworld.analytics.v1','off')});
 await c.route('**/*',async route=>{const u=new URL(route.request().url());if(u.origin!==base){external.push(u.hostname);return route.abort();}
  if(u.pathname==='/api/store/versions'){const d=await (await route.fetch()).json();d.versions.splice(ours.length,0,theirs);return route.fulfill({json:d});}
  if(u.pathname.startsWith('/v/')){opened.push(u.pathname+u.search);return route.fulfill({contentType:'text/html',body:'<title>opened</title>'});}
  return route.continue();});
 const p=await c.newPage();p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));
 const press=l=>touch?l.tap():l.click(),open=async()=>{await p.goto(base+'/');const b=p.locator('#ow-vdrop-btn');await b.waitFor();await press(b);await p.locator('.ow-store-card-short').first().waitFor();};
 await p.goto(base+'/');const button=p.getByRole('button',{name:'15 more games'});await button.waitFor();await inside(button,at+'the button');
 await open();
 const list=p.getByRole('dialog',{name:'Game Store',exact:true}),says=list.getByText('All free. Pick one and it starts.');await inside(says,at+'the line under the heading');assert.ok(await contrast(says)>=4.5,at+'contrast of that line');
 const cards=list.locator('.ow-store-card'),first=cards.first(),short=first.locator('.ow-store-card-short');
 assert.equal(await short.textContent(),ours[0].short);assert.ok(await contrast(short)>=4.5,at+'contrast on the card');assert.equal(await first.locator('.ow-store-card-author').count(),0);
 assert.deepEqual(await cards.locator('.ow-store-card-short').evaluateAll(l=>l.map(e=>[e.textContent,e.scrollWidth>e.clientWidth])),ours.map(v=>[v.short,false]),at+'each world says what you do there, none cut off');
 const lines=Math.max(...await cards.locator('.ow-store-card-short').evaluateAll(l=>l.map(e=>Math.round(e.getBoundingClientRect().height/parseFloat(getComputedStyle(e).lineHeight)))));assert.ok(lines<=(w<375?3:2),at+lines+' lines');
 // No star yet: no number. Three stars: the number. Either way a screen reader hears whose star it is, and how many there are.
 assert.equal((await first.locator('.ow-store-star').innerText()).trim(),'\u2606',at+'no zero');await list.getByRole('button',{name:'Star '+ours[0].title,exact:true,pressed:false}).waitFor();
 const other=cards.nth(ours.length);assert.match(await other.locator('.ow-store-star').innerText(),/\u2606\s*3/);await other.getByRole('button',{name:'Star '+HARD+', 3 stars',exact:true,pressed:false}).waitFor();assert.match(await other.locator('.ow-store-card-author').textContent(),/^by somebody \u00b7 /);
 assert.equal(await other.locator('.ow-store-card-title').textContent(),HARD);assert.equal(await p.evaluate(()=>window.bad),undefined,'words of a visitor stay words');
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,at+'nothing sticks out');if(w===375||w===1280)await p.screenshot({path:`qa/games-list/list-${w}.png`});
 // Two whole worlds can be seen without scrolling, on every window but the lowest.
 if(h>500)for(const i of [0,1])for(const part of ['.ow-store-picture','.ow-store-play'])await inside(cards.nth(i).locator(part),at+part+' of world '+(i+1));
 await press(first.locator('.ow-store-picture'));await p.waitForURL('**/v/**');await open();await press(first.getByRole('button',{name:'Play',exact:true}));await p.waitForURL('**/v/**');
 assert.deepEqual(opened,Array(2).fill('/v/'+ours[0].id+'?remix=1'));assert.deepEqual(errors,[]);assert.deepEqual(external,[]);await c.close();
}
{// Somebody signed in gives a star and takes it back: the number comes and goes, and a screen reader hears which it is.
 const c=await browser.newContext({viewport:{width:375,height:812},isMobile:true,hasTouch:true}),p=await c.newPage(),errors=[];p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));
 await c.route('**/*',route=>new URL(route.request().url()).origin===base?route.continue():route.abort());await c.addInitScript(()=>{if(window===top)localStorage.setItem('openworld.analytics.v1','off')});await p.goto(base+'/');
 await p.evaluate(async name=>{const r=await fetch('/api/auth/signup',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:name,email:name+'@example.com',password:'Only-for-this-check-1'})}),d=await r.json();
  if(!r.ok)throw new Error(JSON.stringify(d));localStorage.setItem('ow_token',d.access_token||d.token);localStorage.setItem('ow_user',JSON.stringify(d.user))},'stars'+Date.now());
 await p.reload();await p.locator('#ow-vdrop-btn').tap();const star=p.locator('.ow-store-card').first().locator('.ow-store-star'),name='Star '+ours[0].title,says=async()=>[(await star.innerText()).replace(/\s+/g,' ').trim(),await star.getAttribute('aria-pressed'),await star.getAttribute('aria-label')].join(' | ');
 const is=async(...wanted)=>{for(const end=Date.now()+20000;await says()!==wanted.join(' | ');await p.waitForTimeout(50))assert.ok(Date.now()<end,`a star says "${await says()}", not "${wanted.join(' | ')}"`)};
 await is('\u2606','false',name);await star.tap();await is('\u2605 1','true',name+', 1 star');await p.reload();await p.locator('#ow-vdrop-btn').tap();await is('\u2605 1','true',name+', 1 star');await star.tap();await is('\u2606','false',name);assert.deepEqual(errors,[]);await c.close();}
console.log('List of games: the button names fifteen more games, the list says free, every world says what you do there in two lines, no zero stars, a star can be given and taken back, a visitor\'s game keeps its maker, picture and Play both open it; 320, 375, 812x375, 768 and 1280.');
}finally{await browser.close();}
