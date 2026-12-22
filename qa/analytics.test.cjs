const {test}=require('node:test');
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
function fixture({path='/',choice=null,blocked=false,dnt=false,gpc=false,configured=true}={}) {
 let writesBlocked=false;
 const store=new Map(choice?[['openworld.analytics.v1',choice]]:[]),session=new Map([['_fp_sid','synthetic-session']]),callbacks={},scripts=[],requests=[],sdk=[];
 const buttons={},dialog={querySelector:s=>buttons[s]||=( {textContent:'',addEventListener:(e,f)=>callbacks[s]=f,focus(){}}),addEventListener(){},close(){},showModal(){}};
 const document={cookie:'_ga=synthetic; unrelated=keep',head:{appendChild:x=>scripts.push(x)},createElement:()=>({dataset:{}}),getElementById:()=>dialog,querySelectorAll:()=>[],addEventListener:(e,f)=>callbacks[e]=f};
 const localStorage={getItem:k=>{if(blocked)throw Error('blocked');return store.get(k)},setItem:(k,v)=>{if(blocked||writesBlocked)throw Error('blocked');store.set(k,v)},removeItem:k=>store.delete(k)};
 const window={SiteAnalyticsConfig:configured?{gaId:'G-SYNTHETIC',mixpanelToken:'a'.repeat(32),betterloopKey:'bl_synthetic_public_key'}:{},addEventListener:(e,f)=>callbacks[e]=f,
 Betterloop:{init:o=>sdk.push(['init',o]),shutdown:o=>sdk.push(['shutdown',o]),track:e=>sdk.push(['track',e])}};
 const location={origin:'https://open-world.gg',hostname:'open-world.gg',pathname:path,search:'?private=sentinel-DO-NOT-SEND',hash:'#secret-sentinel'};
 vm.runInNewContext(fs.readFileSync('app/static/analytics.js','utf8'),{window,document,localStorage,sessionStorage:{removeItem:k=>session.delete(k)},navigator:{doNotTrack:dnt?'1':'0',globalPrivacyControl:gpc},location,crypto,URLSearchParams,Date,fetch:(url,o)=>{requests.push([url,o]);return Promise.resolve({ok:true})}});
 callbacks.DOMContentLoaded(); return {store,session,callbacks,scripts,requests,sdk,window,location,buttons,blockWrites(){writesBlocked=true},restoreWrites(){writesBlocked=false}};
}
test('all providers and device ids stay absent before explicit permission',()=>{const a=fixture();assert.equal(a.scripts.length,0);assert.equal(a.requests.length,0);assert.equal(a.store.has('openworld.analytics.v1.device'),false);a.window.SiteAnalytics.track('store_opened');assert.equal(a.requests.length,0);});
test('configured providers receive fixed events only after consent, without text or URL context',()=>{const a=fixture();a.callbacks['[data-analytics-allow]']();assert.equal(a.scripts.length,2);assert.ok(a.scripts.every(s=>s.referrerPolicy==='no-referrer'));const better=a.scripts.find(s=>s.src.includes('betterloop'));assert.equal(better.dataset.key,undefined);assert.equal(new URL(better.src).searchParams.get("v"),"20261030");better.onload();a.window.SiteAnalytics.track('store_opened',{prompt:'sentinel-DO-NOT-SEND',email:'private@example.invalid'});a.window.SiteAnalytics.track('arbitrary_private_event');assert.equal(a.requests.length,2);const data=JSON.parse(new URLSearchParams(a.requests[1][1].body).get('data'));assert.equal(data.event,'store_opened');assert.equal(data.properties.path,'/');assert.equal(a.requests[1][1].credentials,'omit');assert.equal(a.requests[1][1].referrerPolicy,'no-referrer');assert.equal(new URL(a.requests[1][0]).searchParams.get('ip'),'0');assert.ok(!/sentinel|private@example|arbitrary_private/.test(JSON.stringify(a.requests)+JSON.stringify(a.window.dataLayer)));assert.equal(a.sdk.filter(x=>x[0]==='track').length,1);assert.equal(a.sdk.find(x=>x[0]==='init')[1].captureText,false);});
test('withdrawal discards queues, clears identifiers and blocks later/custom events',()=>{const a=fixture();a.callbacks['[data-analytics-allow]']();a.scripts.find(s=>s.src.includes('betterloop')).onload();const before=a.requests.length;a.callbacks['[data-analytics-off]']();assert.equal(a.store.has('openworld.analytics.v1.device'),false);assert.equal(a.session.has('_fp_sid'),false);assert.equal(a.window['ga-disable-G-SYNTHETIC'],true);assert.equal(a.window.dataLayer.length,0);assert.equal(a.sdk.at(-1)[1].discard,true);a.window.SiteAnalytics.track('store_opened');assert.equal(a.requests.length,before);});
test('opening edit ideas reaches each configured provider only with permission',()=>{
 const a=fixture(),event='edit_ideas_opened';
 a.window.SiteAnalytics.track(event);
 assert.equal(a.requests.length,0);
 a.callbacks['[data-analytics-allow]']();
 a.scripts.find(s=>s.src.includes('betterloop')).onload();
 a.window.SiteAnalytics.track(event);
 assert.equal(a.window.dataLayer.filter(x=>x[0]==='event'&&x[1]===event).length,1);
 assert.equal(a.requests.filter(([,options])=>JSON.parse(new URLSearchParams(options.body).get('data')).event===event).length,1);
 assert.deepEqual(a.sdk.filter(x=>x[0]==='track'),[['track',event]]);
 a.callbacks['[data-analytics-off]']();
 a.window.SiteAnalytics.track(event);
 assert.equal(a.requests.length,2);
});
test('a delayed SDK cannot initialize after withdrawal or movement to a sensitive route',()=>{for(const move of [false,true]){const a=fixture();a.callbacks['[data-analytics-allow]']();if(move)a.location.pathname='/contact';else a.callbacks['[data-analytics-off]']();a.scripts.find(s=>s.src.includes('betterloop')).onload();assert.equal(a.sdk.filter(x=>x[0]==='init').length,0);}});
test('sensitive, unknown, identity-bearing and contact routes never load vendors despite saved consent',()=>{for(const path of ['/contact','/contact.html','/account','/owner.html','/v/private-id','/unknown']){const a=fixture({path,choice:'allowed'});assert.equal(a.scripts.length,0,path);assert.equal(a.requests.length,0,path);}});
test('Do Not Track, GPC and storage failures stay closed',()=>{for(const options of [{dnt:true},{gpc:true},{blocked:true}]){const a=fixture({...options,choice:'allowed'});a.callbacks['[data-analytics-allow]']();assert.equal(a.scripts.length,0);assert.equal(a.requests.length,0);}const a=fixture({blocked:true});a.callbacks['[data-analytics-allow]']();assert.match(a.buttons['[data-analytics-status]'].textContent,/Analytics remains off/);});
test('missing configuration makes no vendor requests and repeat pageshow never duplicates a pageview',()=>{const empty=fixture({configured:false});empty.callbacks['[data-analytics-allow]']();assert.equal(empty.scripts.length,0);assert.equal(empty.requests.length,0);const a=fixture({choice:'allowed'});a.callbacks.pageshow();a.callbacks.pageshow();assert.equal(a.requests.length,1);assert.equal(a.window.dataLayer.filter(x=>x[0]==='event'&&x[1]==='page_view').length,1);});

test('a failed withdrawal stays off through late SDK, focus and pageshow until a successful fresh choice',()=>{
 const a=fixture({choice:'allowed'});a.blockWrites();a.callbacks['[data-analytics-off]']();
 const count=a.requests.length;a.scripts.find(s=>s.src.includes('betterloop')).onload();
 a.callbacks.pageshow();a.callbacks.focus();a.window.SiteAnalytics.track('store_opened');
 assert.equal(a.requests.length,count);assert.equal(a.sdk.filter(c=>c[0]==='init').length,0);assert.equal(a.window['ga-disable-G-SYNTHETIC'],true);
 a.restoreWrites();a.callbacks['[data-analytics-allow]']();assert.equal(a.sdk.filter(c=>c[0]==='init').length,1);assert.ok(a.requests.length>count);
});
