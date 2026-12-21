// Run against the studio with synthetic guest games and intercepted model replies.
// node qa/check-guest-return.mjs <base-url> <playwright/index.mjs>
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';

const [address,modulePath]=process.argv.slice(2);
const origin=new URL(address).origin;
const {chromium}=await import(pathToFileURL(modulePath).href);
const browser=await chromium.launch({headless:true,channel:'chrome'});
const catalog=await (await fetch(`${origin}/api/store/versions?sort=recent&page=0&limit=20`)).json();
const shared=catalog.versions.find(version=>version.share_slug);
assert.ok(shared,'a public game is available to remix');

const saved={session:'qa-saved-session',version:'11111111-1111-4111-8111-111111111111',game:'The saved island'};
const created={session:'qa-remix-session',version:'22222222-2222-4222-8222-222222222222',game:'The new remix'};
const branchText='The forest has pine trees.';

function setSaved(state){
  if(window!==top)return;
  localStorage.setItem('openworld.analytics.v1','off');
  if(localStorage.getItem('qa-openworld-seeded'))return;
  localStorage.setItem('qa-openworld-seeded','true');
  localStorage.setItem('ow_session_id',state.session);
  localStorage.setItem('ow_current_version',state.version);
  localStorage.setItem('ow_chat_msgs',JSON.stringify({sid:state.session,items:[{role:'assistant',content:state.game}]}));
  localStorage.setItem('ow_suggestions',JSON.stringify(['Keep the lighthouse']));
}

async function readSaved(page){
  return page.evaluate(()=>{
    const chat=JSON.parse(localStorage.getItem('ow_chat_msgs')||'null');
    return {session:localStorage.getItem('ow_session_id'),version:localStorage.getItem('ow_current_version'),chatSession:chat?.sid};
  });
}

async function openEditor(page){
  const button=page.locator('#ow-fab');
  if(await button.isVisible())await button.click();
}

async function openVersions(page){
  await openEditor(page);
  await page.getByRole('button',{name:'Versions',exact:true}).click();
  return page.getByRole('dialog',{name:'Version History',exact:true});
}

async function returnToSaved(page,width){
  const versions=await openVersions(page);
  await versions.getByText('No versions yet.',{exact:false}).waitFor();
  const link=versions.getByRole('link',{name:'Return to saved game',exact:true});
  const box=await link.boundingBox();
  assert.ok(box&&box.height>=44&&box.x>=0&&box.x+box.width<=width);
  if(width===375)await link.tap();
  else{await link.focus();await page.keyboard.press('Enter');}
  await page.waitForURL(`${origin}/`);
  await page.frameLocator('#ow-game').getByRole('heading',{name:saved.game,exact:true}).waitFor();
  await openEditor(page);
  await page.locator('#ow-messages').getByText(saved.game,{exact:true}).waitFor();
  const oldVersions=await openVersions(page);
  await oldVersions.getByText('Saved island version',{exact:true}).waitFor();
  assert.equal(await oldVersions.getByRole('link',{name:'Return to saved game'}).count(),0);
  await oldVersions.getByRole('button',{name:'Close dialog',exact:true}).click();
}

async function remix(page){
  await page.goto(`${origin}/shared/${shared.share_slug}`,{waitUntil:'domcontentloaded'});
  await page.getByRole('link',{name:'Remix this',exact:true}).click();
  await page.waitForURL(`${origin}/v/${shared.id}`);
  await page.frameLocator('#ow-game').getByRole('heading',{name:'Public forest',exact:true}).waitFor();
}

try{
  for(const width of [375,1440]){
    const context=await browser.newContext({viewport:{width,height:width===375?812:900},isMobile:width===375,hasTouch:width===375});
    const errors=[],writes=[],edits=[];
    let nextHistoryRead;
    let finishHeldEdit;
    const heldEdit=new Promise(resolve=>{finishHeldEdit=resolve;});
    const page=await context.newPage();
    page.on('pageerror',error=>errors.push(error.message));
    await context.addInitScript(setSaved,saved);
    await context.route('**/*',async route=>{
      const request=route.request();
      const {origin:host,pathname}=new URL(request.url());
      if(host!==origin)return route.abort();
      if(pathname==='/api/chat'&&request.method()==='POST'){
        const body=request.postDataJSON();
        edits.push(body);
        if(body.message==='Describe the forest')return route.fulfill({json:{session_id:created.session,message:branchText}});
        if(body.message==='Wait on an edit'){
          await heldEdit;
          return route.fulfill({json:{session_id:created.session,message:'Earlier viewer reply'}}).catch(()=>{});
        }
        if(body.message==='Try an edit that fails')return route.fulfill({status:503,json:{detail:'Fixture edit failed',code:'budget_paused',dispatched:false}});
        if(body.message==='Repeat this idea')return route.fulfill({status:409,json:{detail:'Fixture edit is pending',code:'request_pending'}});
        return route.fulfill({json:{session_id:created.session,version_id:created.version,version_number:1,description:created.game,suggestions:[]}});
      }
      if(!['GET','HEAD'].includes(request.method())){
        writes.push(`${request.method()} ${pathname}`);
        return route.abort();
      }
      if(pathname==='/api/creation-allowance')return route.fulfill({json:{enabled:true,remaining:2}});
      if(pathname===`/api/versions/${saved.session}`){
        if(nextHistoryRead){
          const held=nextHistoryRead;
          nextHistoryRead=null;
          held.started();
          await held.release;
        }
        return route.fulfill({json:[{id:saved.version,version_number:1,description:'Saved island version'}]});
      }
      if(pathname.startsWith('/api/versions/info/'))return route.fulfill({json:{description:'Previewed game'}});
      if(pathname.startsWith('/game/')){
        const title=pathname.endsWith(saved.version)?saved.game:pathname.endsWith(created.version)?created.game:'Public forest';
        return route.fulfill({contentType:'text/html',body:`<!doctype html><h1>${title}</h1>`});
      }
      return route.continue();
    });

    const original={session:saved.session,version:saved.version,chatSession:saved.session};
    await remix(page);
    await page.reload({waitUntil:'domcontentloaded'});
    await page.frameLocator('#ow-game').getByRole('heading',{name:'Public forest',exact:true}).waitFor();
    assert.deepEqual(await readSaved(page),original);
    await returnToSaved(page,width);

    // Leave a newer tab's chat intact if it wins the race with an older recovery read.
    let releaseRecovery,noticeRecovery;
    const recoveryHeld=new Promise(resolve=>{releaseRecovery=resolve;});
    const recoveryStarted=new Promise(resolve=>{noticeRecovery=resolve;});
    nextHistoryRead={started:noticeRecovery,release:recoveryHeld};
    await page.evaluate(()=>localStorage.removeItem('ow_session_id'));
    await page.reload({waitUntil:'domcontentloaded'});
    const duringRecovery=await openVersions(page);
    const competingTab=await context.newPage();
    try{
      await recoveryStarted;
      await competingTab.goto(`${origin}/shared/${shared.share_slug}`,{waitUntil:'domcontentloaded'});
      await competingTab.evaluate(()=>{
        localStorage.setItem('ow_session_id','qa-newer-tab');
        localStorage.setItem('ow_chat_msgs',JSON.stringify({sid:'qa-newer-tab',items:[{role:'assistant',content:'Newer tab reply'}]}));
      });
      releaseRecovery();
      await duringRecovery.getByText('No versions yet.',{exact:false}).waitFor();
      assert.deepEqual(await readSaved(page),{session:'qa-newer-tab',version:saved.version,chatSession:'qa-newer-tab'});
    }finally{
      releaseRecovery();
      await competingTab.close();
    }

    // Older builds could clear the session pointer while retaining the game and chat.
    await page.evaluate(state=>{
      localStorage.removeItem('ow_session_id');
      localStorage.setItem('ow_chat_msgs',JSON.stringify({sid:state.session,items:[{role:'assistant',content:state.game}]}));
    },saved);
    await page.reload({waitUntil:'domcontentloaded'});
    const repaired=await openVersions(page);
    await repaired.getByText('Saved island version',{exact:true}).waitFor();
    assert.deepEqual(await readSaved(page),original);
    await repaired.getByRole('button',{name:'Close dialog',exact:true}).click();
    await page.locator('#ow-messages').getByText(saved.game,{exact:true}).waitFor();

    await page.locator('#ow-vdrop-btn').click();
    await page.locator(`[data-slug="${shared.share_slug}"]`).click();
    await page.waitForURL(`${origin}/v/${shared.id}`);
    assert.deepEqual(await readSaved(page),original);
    await returnToSaved(page,width);

    await page.locator('#ow-vdrop-btn').click();
    await page.locator('.ow-store-card').filter({hasText:'Open World (Main Version)'}).getByRole('button',{name:'Play',exact:true}).click();
    await page.waitForURL(`${origin}/?preview=base`);
    assert.equal(await page.locator('#ow-game').getAttribute('src'),'/game/base?autoplay=1');
    assert.deepEqual(await readSaved(page),original);
    await returnToSaved(page,width);

    await remix(page);
    await openEditor(page);
    const input=page.getByRole('textbox',{name:'Describe a game change',exact:true});
    const send=page.locator('#ow-send');
    await input.fill('Describe the forest');
    await send.click();
    await page.getByText(branchText,{exact:true}).waitFor();
    assert.deepEqual(await readSaved(page),original);
    await page.reload({waitUntil:'domcontentloaded'});
    await openEditor(page);
    await page.getByText(branchText,{exact:true}).waitFor();
    assert.deepEqual(await readSaved(page),original);
    await input.fill('Try an edit that fails');
    await send.click();
    await page.getByText(/Fixture edit failed/).first().waitFor();
    assert.deepEqual(await readSaved(page),original);
    await input.fill('Save my forest edit');
    await send.click();
    await page.waitForURL(`${origin}/v/${created.version}`);
    await page.frameLocator('#ow-game').getByRole('heading',{name:created.game,exact:true}).waitFor();
    assert.deepEqual(edits.map(({session_id,current_version_id})=>[session_id,current_version_id]),[
      [null,shared.id],[created.session,null],[created.session,null],
    ]);
    assert.deepEqual(await readSaved(page),{session:created.session,version:created.version,chatSession:created.session});

    async function requestPendingEdit(){
      await openEditor(page);
      await input.fill('Repeat this idea');
      const pending=page.waitForResponse(response=>response.url()===`${origin}/api/chat`&&response.status()===409);
      await send.click();
      await pending;
      await page.getByRole('button',{name:'Check previous edit',exact:true}).waitFor();
      return edits.at(-1).request_id;
    }
    await remix(page);
    const firstRequest=await requestPendingEdit();
    await page.reload({waitUntil:'domcontentloaded'});
    assert.equal(await requestPendingEdit(),firstRequest,'reload retains the retry for this preview');
    await remix(page);
    assert.notEqual(await requestPendingEdit(),firstRequest,'a new preview can request the same edit independently');

    await remix(page);
    await openEditor(page);
    await input.fill('Describe the forest');
    await send.click();
    await page.getByText(branchText,{exact:true}).waitFor();
    await input.fill('Wait on an edit');
    const heldRequest=page.waitForRequest(request=>request.url()===`${origin}/api/chat`&&request.postDataJSON().message==='Wait on an edit');
    await send.click();
    await heldRequest;
    const otherTab=await context.newPage();
    try{
      await otherTab.goto(`${origin}/shared/${shared.share_slug}`,{waitUntil:'domcontentloaded'});
      await otherTab.evaluate(()=>localStorage.removeItem('ow_guest_token'));
      await page.getByText(branchText,{exact:true}).waitFor({state:'hidden'});
      await page.locator('.ow-thinking').waitFor({state:'hidden'});
      assert.equal(await input.inputValue(),'');
      assert.equal(await page.locator('#ow-status').textContent(),'');
    }finally{
      finishHeldEdit();
      await otherTab.close();
    }
    await page.reload({waitUntil:'domcontentloaded'});
    await openEditor(page);
    assert.equal(await page.getByText(branchText,{exact:true}).count(),0);
    assert.equal(await page.getByText('Earlier viewer reply',{exact:true}).count(),0);

    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no horizontal overflow');
    assert.deepEqual(writes,[]);
    assert.deepEqual(errors,[]);
    console.log(`${width}px: saved history and legacy recovery pass. Preview reloads retain chat and retry scope. A separate saved edit opens its own branch. A viewer change clears the preview and aborts the browser wait. No live writes.`);
    await context.close();
  }
}finally{
  await browser.close();
}
