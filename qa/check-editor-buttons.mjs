// In the editor three buttons of the site lie over the upper edge of the game. What a changed game writes there must stand clear of them.
// python qa/local.py   (the real game, no flags: the ready-made worlds are there)
// PLAYWRIGHT_MODULE=<Playwright entry> node qa/check-editor-buttons.mjs <base-url> [folder for pictures]
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';

const origin = new URL(process.argv[2]).origin, folder = process.argv[3];
assert.equal(new URL(origin).hostname, '127.0.0.1');
const { chromium } = await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--mute-audio'] });
// Two rows below each other, an arrow that wanders, a map in the corner: what the worlds do not have.
const extra = `<div id="far" style="position:fixed;top:14px;left:300px;width:30px;height:30px;margin:-5px 0 0">far</div><div id="first" style="position:fixed;top:14px;left:14px;height:20px">first</div>
<div id="second" style="position:fixed;top:40px;left:14px;height:20px">second</div><div id="third" style="position:fixed;top:200px;left:14px;height:20px">third</div>
<div id="arrow" style="position:fixed;top:0;left:0;margin:-23px 0 0 -23px;width:46px;height:46px">up</div>
<script>let turn=0;setInterval(()=>{turn+=.2;document.getElementById('arrow').style.transform='translate(500px,'+(60+40*Math.sin(turn))+'px)'},50)</script>`;
// An AI writes these games, so any arrangement may come. Each on a small page with the script alone: [name, elements, where they stand after two seconds, upright phone].
const box = 'position:fixed;font:20px/24px monospace;', every = (ms, code) => `<script>setInterval(()=>{${code}},${ms})</script>`;
const arrangements = [
  ['a clock in the middle', `<b id=a style="${box}top:14px;left:50%;transform:translateX(-50%)">TIME 58</b>`, { a: 62 }],
  ['two rows, placed in different ways', `<b id=a style="${box}inset:14px auto auto 14px;transition:all .5s">HP</b><b id=b style="${box}bottom:calc(100% - 64px);left:14px;margin:0">LEVEL</b>`, { a: 62, b: 88 }],
  ['a panel that waits above the picture', `<b id=p style="${box}top:-320px;left:50%;height:240px;transition:top .6s">GAME OVER</b><b id=a style="${box}top:14px;left:50%">TIME 58</b>`, { p: -320, a: 62 }],
  ['a message that waits above the picture', `<b id=p style="${box}top:0;left:50%;height:60px;transform:translate(-50%,-150%)">WAVE 1</b><b id=a style="${box}top:14px;left:50%">TIME 58</b>`, { p: -90, a: 62 }],
  ['a bar over the whole width, and hearts below it', `<div id=a style="${box}top:0;left:0;right:0;height:50px">LEVEL 1</div><b id=b style="${box}top:60px;left:14px">HEARTS</b>`, { a: 62, b: 122 }],
  ['a long line close below the hearts', `<b id=a style="${box}top:14px;left:14px">HEARTS</b><div id=b style="${box}top:46px;left:14px;width:75%">MISSION: a long line</div>`, { a: 62, b: 94 }],
  ['no room: a tall list below the hearts', `<b id=a style="${box}top:14px;left:14px">HEARTS</b><div id=b style="${box}top:44px;left:14px;height:400px">QUESTS</div>`, { a: 14, b: 44 }],
  ['a black strip and a shadow without words', `<i id=a style="${box}top:0;left:0;right:0;height:54px;background:#000"></i><i id=b style="${box}top:0;left:0;width:100%;height:320px"></i>`, { a: 0, b: 0 }],
  ['a layer over everything, as the buttons of a phone have it', `<div style="${box}inset:0;pointer-events:none"><b style="position:absolute;bottom:20px">SHOOT</b></div><b id=a style="${box}top:14px;left:14px">HEARTS</b>`, { a: 62 }],
  ['a bar that is called hud itself', `<div id=hud style="${box}top:0;left:0;width:300px;height:50px;backdrop-filter:blur(2px)"><b id=a style="${box}top:10px;left:10px">x</b></div>`, { hud: 62, a: 72 }],
  ['a style that is written anew all the time', `<b id=a style="${box}top:14px;left:14px">HP</b>${every(100, `a.style.cssText='${box}top:14px;left:14px'`)}`, { a: 62 }],
  ['a panel dragged by offsetTop', `<b id=a style="${box}top:14px;left:14px">panel</b><script>setTimeout(()=>{for(let i=0;i<30;i++)a.style.top=a.offsetTop+1+'px'},900)</script>`, { a: 92 }],
  ['an arrow that wanders', `<b id=a style="${box}top:14px;left:300px">up</b>${every(50, `a.style.top=14+20*Math.sin(performance.now()/200)+'px'`)}`, { a: null }],
  ['upright: hearts at the edge', `<b id=a style="${box}top:80px;left:14px">HEARTS</b>`, { a: 62 }, true],
  ['upright: a panel that waits beside the picture', `<b id=p style="${box}top:80px;left:-300px;width:280px">SETTINGS</b><b id=a style="${box}top:80px;left:14px">HEARTS</b>`, { p: -300, a: 62 }, true],
  ['upright: a bar over the whole length keeps its far end', `<div id=a style="${box}top:0;left:0;width:100%;height:40px">COINS 0/20</div>`, { a: 0 }, true],
];
const turn = `<script>{const b=document.body;Object.defineProperty(window,'innerWidth',{value:844});Object.defineProperty(window,'innerHeight',{value:390});b.style.cssText+=';transform:rotate(90deg);transform-origin:top left;position:fixed;top:0;left:390px;width:844px;height:390px'}</script>`;
const script = (await readFile(new URL('../app/backend/editor_buttons.py', import.meta.url), 'utf8')).match(/<script>\n[^]*?<\/script>/)[0];
let looked = 0;
try {
  await Promise.all(arrangements.map(async ([name, html, places, upright]) => {
    const page = await browser.newPage({ viewport: upright ? { width: 390, height: 844 } : { width: 1280, height: 720 } }), errors = []; page.on('pageerror', e => errors.push(e.message));
    await page.setContent(`<!doctype html><body style="margin:0">${html}${upright ? turn : ''}${script}</body>`);
    await page.waitForTimeout(2300);
    // Ten looks: what stands where it belongs must stay there, without a flicker.
    const seen = await page.evaluate(ids => new Promise(done => { const looks = [], again = setInterval(() => { looks.push(ids.map(id => Math.round(document.getElementById(id).getBoundingClientRect().top))); if (looks.length > 9) { clearInterval(again); done([looks, ids.map(id => document.getElementById(id).hasAttribute('data-below'))]); } }, 37); }), Object.keys(places));
    Object.entries(places).forEach(([id, y], n) => y === null ? assert.equal(seen[1][n], false, `${name}: "${id}" is left alone`) : assert.deepEqual([...new Set(seen[0].map(look => look[n]))], [y], `${name}: "${id}" stands at ${y}`));
    assert.deepEqual(errors, []); await page.close();
  }));
  console.log(`${arrangements.length} arrangements: words stand clear of the buttons, and nothing hidden is pulled into the picture.`);
  for (const [name, size] of [['computer', { viewport: { width: 1280, height: 720 } }], ['phone', { viewport: { width: 844, height: 390 }, isMobile: true, hasTouch: true }],
    ['upright phone', { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }]]) {
    // The first look goes without the repair: if nothing were covered then, this check would prove nothing.
    for (const world of [...name === 'computer' ? ['taxi without the repair'] : [], 'taxi', 'zombie-castle', 'pirates', 'giant-robot']) {
      const raw = world.endsWith('without the repair');
      const context = await browser.newContext(size), errors = [];
      await context.addInitScript(() => { try { localStorage.setItem('openworld.analytics.v1', 'off'); } catch {} // and the game never takes the whole screen, as on an iPhone
        Element.prototype.requestFullscreen = Element.prototype.webkitRequestFullscreen = () => Promise.reject(new Error('not here')); });
      const page = await context.newPage(); page.setDefaultTimeout(60000); page.on('pageerror', e => errors.push(e.message));
      await page.route('**/game/version/**', async route => { const answer = await route.fetch(), html = await answer.text();
        const without = html.replace(/<script>\n\/\/ The editor lays its buttons[^]*?<\/script>/, '');
        assert.notEqual(without, html, 'the editor gets the repair');
        await route.fulfill({ response: answer, body: (raw ? without : html).replace('</body>', extra + '</body>') }); });
      await page.goto(`${origin}/remix/${world.split(' ')[0]}`);
      await page.frameLocator('#ow-game').locator('canvas').first().waitFor();
      await page.waitForTimeout(1500);
      const around = await page.locator('#ow-game').boundingBox(), middle = [around.x + around.width / 2, around.y + around.height / 2];
      if (size.hasTouch) await page.touchscreen.tap(...middle); else await page.mouse.click(...middle);
      await page.waitForTimeout(4000);
      if (folder) await page.screenshot({ path: `${folder}/${name}-${world}.png`.replaceAll(' ', '-') });
      const frame = page.frames().find(f => f !== page.mainFrame());
      const buttons = await page.evaluate(() => ['ow-fs-btn', 'ow-vdrop-btn', 'ow-fab'].map(id => document.getElementById(id)?.getBoundingClientRect()).filter(box => box?.width).map(box => [box.left, box.top, box.right, box.bottom]));
      const words = await frame.evaluate(() => [...document.querySelectorAll('body>*,#hud>*')].filter(e => getComputedStyle(e).position === 'fixed' && getComputedStyle(e).visibility !== 'hidden' && e.offsetHeight && e.offsetHeight < innerHeight * .4 && e.textContent.trim() && e.id !== 'arrow')
        .map(e => { const box = e.getBoundingClientRect(); return [e.id, e.textContent.trim().slice(0, 24), box.left, box.top, box.right, box.bottom]; }).filter(box => box[4] > 0 && box[2] < innerWidth));
      const turned = await frame.evaluate(() => document.body.style.transform === 'rotate(90deg)');
      const covered = words.filter(([, , l, t, r, b]) => buttons.some(([x1, y1, x2, y2]) => l + around.x < x2 && r + around.x > x1 && t + around.y < y2 && b + around.y > y1));
      const at = Object.fromEntries(words.map(([id, , l, t]) => [id, Math.round(t)]));
      console.log(`${name}, ${world}:`, words.filter(([, , , t]) => t < 150).map(([id, text, l, t]) => `${id || '-'} "${text}" ${Math.round(l)},${Math.round(t)}`).join(' | '), covered.length ? `COVERED ${JSON.stringify(covered.map(c => c.slice(0, 2)))}` : '');
      assert.ok(buttons.length, 'at least the list of games is on the page');
      if (raw) assert.ok(covered.some(([id]) => id === 'taxi-hud'), 'without the repair the clock of the taxi is covered');
      if (!raw) {
        assert.equal(turned, name === 'upright phone');
        assert.deepEqual(covered, [], `${name}, ${world}: something stands behind a button`);
        assert.equal(at.second - at.first, turned ? 0 : 26, 'two rows keep their distance');
        const tip = words.find(([id]) => id === 'tip'), behind = tip && words.filter(([id, , l, t, r, b]) => id !== 'tip' && t < 150 && l < tip[4] && r > tip[2] && t < tip[5] && b > tip[3]);
        assert.deepEqual(size.hasTouch && !turned && tip ? behind : [], [], 'a message does not lie on a counter');
        assert.equal(at.third, turned ? at.first : 200, 'what stands lower stays where it is');
        const marked = await frame.evaluate(() => new Promise(done => { const seen = []; const look = setInterval(() => { seen.push(document.getElementById('arrow').hasAttribute('data-below')); if (seen.length > 12) { clearInterval(look); done(seen.includes(true)); } }, 100); }));
        assert.ok(turned || !marked, 'an arrow that wanders over the screen is left alone');
      }
      assert.deepEqual(errors, []); looked++;
      await context.close();
    }
  }
  console.log(`${looked} looks into the editor: the site's buttons cover nothing that a world writes.`);
} finally { await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); }
process.exit();
