// In the editor three buttons of the site lie over the upper edge of the game. What a changed game writes there must stand clear of them.
// python qa/local.py   (the real game, no flags: the ready-made worlds are there)
// PLAYWRIGHT_MODULE=<Playwright entry> node qa/check-editor-buttons.mjs <base-url> [folder for pictures]
import assert from 'node:assert/strict';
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
let looked = 0;
try {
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
        const arrow = await frame.evaluate(() => new Promise(done => { const seen = []; const look = setInterval(() => { seen.push(document.getElementById('arrow').style.marginTop); if (seen.length > 12) { clearInterval(look); done([...new Set(seen)]); } }, 100); }));
        assert.ok(turned || arrow.join() === '-23px', 'an arrow that wanders over the screen is left alone');
      }
      assert.deepEqual(errors, []); looked++;
      await context.close();
    }
  }
  console.log(`${looked} looks into the editor: the site's buttons cover nothing that a world writes.`);
} finally { await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); }
process.exit();
