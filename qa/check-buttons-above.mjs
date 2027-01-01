// In the editor our own buttons stand above a changed game and never over it: a game may write its clock, points and hearts anywhere.
// python qa/local.py   (the real game, no flags: the ready-made worlds are there)
// node qa/check-buttons-above.mjs <base-url> <Playwright entry> [folder for pictures]
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';

const [address, entry, folder] = process.argv.slice(2), origin = new URL(address).origin;
assert.equal(new URL(origin).hostname, '127.0.0.1');
const { chromium } = await import(pathToFileURL(entry));
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--mute-audio'] });
const sizes = { computer: [1280, 720], 'half a window': [720, 700], 'phone held sideways': [844, 390, 1], 'small phone held sideways': [667, 375, 1], 'computer at 200%': [640, 360], 'upright phone': [390, 844, 1], 'small phone': [320, 568, 1] };
// Every text of the small button in the bar, read from the page itself.
const words = [...(await (await fetch(`${origin}/`)).text()).matchAll(/pillSays\([^;}]*,'([^']+)'(\+clock)?\)/g)].map(([, text, clock]) => JSON.parse(`"${text}"`) + (clock ? '12:34' : ''));
assert.ok(words.length >= 6 && words.includes('Share version') && words.includes('Editing 12:34'), JSON.stringify(words));
const look = page => page.evaluate(() => {
  const box = e => { const b = e.getBoundingClientRect(); return { id: e.id, left: b.left, top: b.top, right: b.right, bottom: b.bottom }; };
  return { game: box(document.getElementById('ow-game')), width: innerWidth, height: innerHeight,
    buttons: ['ow-fs-btn', 'ow-vdrop-btn', 'ow-ideas-pill', 'ow-fab'].map(id => document.getElementById(id)).filter(e => e.getClientRects().length && e.checkVisibility({ visibilityProperty: true })).map(box) };
});
function above(seen, what) {
  assert.deepEqual([seen.game.top, seen.game.bottom], [52, seen.height], `${what}: the game fills everything below the bar`);
  assert.ok(seen.buttons.some(b => b.id === 'ow-vdrop-btn'), `${what}: the list of games is there`);
  seen.buttons.forEach((b, n) => {
    assert.ok(b.top >= 0 && b.bottom <= 52 && b.left >= 0 && b.right <= seen.width, `${what}: ${b.id} stands inside the bar ${JSON.stringify(b)}`);
    assert.ok(b.right - b.left >= 44 && b.bottom - b.top >= 44, `${what}: ${b.id} is big enough for a finger ${JSON.stringify(b)}`);
    if (n) assert.ok(b.left >= seen.buttons[n - 1].right, `${what}: ${b.id} stands beside ${seen.buttons[n - 1].id} ${JSON.stringify([seen.buttons[n - 1], b])}`);
  });
}
try {
  for (const [name, [width, height, touch]] of Object.entries(sizes)) {
    const context = await browser.newContext({ viewport: { width, height }, isMobile: !!touch, hasTouch: !!touch }), errors = [];
    await context.addInitScript(() => { try { localStorage.setItem('openworld.analytics.v1', 'off'); } catch {} // and the game never takes the whole screen, as on an iPhone
      Element.prototype.requestFullscreen = Element.prototype.webkitRequestFullscreen = () => Promise.reject(new Error('not here')); });
    const page = await context.newPage(); page.setDefaultTimeout(60000); page.on('pageerror', e => errors.push(e.message));
    await page.goto(`${origin}/`); await page.frameLocator('#ow-game').locator('canvas').first().waitFor();
    const city = await look(page); assert.equal(city.game.top, 0, `${name}: the city itself keeps the whole screen`);
    await page.goto(`${origin}/remix/taxi`); await page.frameLocator('#ow-game').locator('canvas').first().waitFor(); await page.waitForTimeout(1200);
    const open = await page.locator('#ow-panel').evaluate(e => e.classList.contains('ow-open'));
    if (open) await page.locator('#ow-panel-close').click();
    await page.waitForTimeout(400); above(await look(page), `${name}, a changed game`);
    // The button for a free edit or for sharing is only there at times: with every text, and none of them cut off.
    const say = async (text, what, right = width) => { await page.evaluate(text => { const box = document.getElementById('ow-ideas'), pill = document.getElementById('ow-ideas-pill'); box.hidden = pill.hidden = false; document.getElementById('ow-ideas-card').hidden = true; pill.textContent = text; }, text);
      const seen = await look(page); assert.ok(seen.buttons.some(b => b.id === 'ow-ideas-pill')); above({ ...seen, buttons: seen.buttons.filter(b => right === width || b.id !== 'ow-fab'), width: right }, `${name}, "${text}"${what}`);
      assert.ok(await page.locator('#ow-ideas-pill').evaluate(e => e.scrollWidth <= e.clientWidth), `${name}: "${text}" is cut off`); };
    for (const text of words) await say(text, '');
    if (folder) await page.screenshot({ path: `${folder}/${name.replaceAll(' ', '-')}-with-button.png` });
    if (width > 600) { await page.locator('#ow-fab').click(); await page.waitForTimeout(500); for (const text of words) await say(text, ', beside the open editor', width - 300);
      if (folder) await page.screenshot({ path: `${folder}/${name.replaceAll(' ', '-')}-editor.png` }); await page.locator('#ow-panel-close').click(); await page.waitForTimeout(400); }
    else { const place = await page.locator('#ow-ideas-pill').boundingBox(); await page.locator('#ow-fab').click(); await page.waitForTimeout(500);
      assert.notEqual(await page.evaluate(([x, y]) => document.elementFromPoint(x, y)?.id, [place.x + place.width / 2, place.y + place.height / 2]), 'ow-ideas-pill', `${name}: nothing unseen can be pressed beside the editor`);
      await page.locator('#ow-panel-close').click(); await page.waitForTimeout(400); }
    // The clock of the taxi was the reason: whatever is at its place in the page is the game, not a button.
    await page.evaluate(() => { document.getElementById('ow-ideas').hidden = true; });
    const around = await page.locator('#ow-game').boundingBox(), middle = [around.x + around.width / 2, around.y + around.height / 2];
    if (touch) await page.touchscreen.tap(...middle); else await page.mouse.click(...middle);
    // It comes when the game has started and, on an upright phone, has turned its view: on a busy computer later than any fixed time.
    const game = page.frames().find(f => f !== page.mainFrame());
    await game.waitForFunction(() => { const b = document.getElementById('taxi-hud')?.getBoundingClientRect(); return b?.width > 0 && b.left >= 0 && b.top >= 0; });
    await page.waitForTimeout(3000);
    const clock = await game.evaluate(() => { const b = document.getElementById('taxi-hud').getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; });
    const free = await page.evaluate(([l, t, r, b]) => { const y = document.getElementById('ow-game').getBoundingClientRect(); let free = true;
      for (let i = 0; i <= 8; i++) for (let k = 0; k <= 2; k++) free &&= document.elementFromPoint(Math.min(innerWidth - 1, y.left + l + (r - l) * i / 8), y.top + t + (b - t) * k / 2)?.id === 'ow-game'; return free; }, clock);
    assert.ok(clock[3] > clock[1] && free, `${name}: the clock of the taxi is uncovered ${JSON.stringify(clock)}`);
    if (folder) await page.screenshot({ path: `${folder}/${name.replaceAll(' ', '-')}-taxi.png` });
    assert.deepEqual(errors, []); await context.close(); console.log(`${name}: the buttons stand above the game, with every text of the small button${width > 600 ? ' and beside the open editor' : ''}; the clock is uncovered.`);
  }
  console.log('done');
} finally { await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); }
process.exit();
