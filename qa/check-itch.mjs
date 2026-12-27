// The itch.io upload the way itch.io shows it: in a frame of another site that blocks storage. Every world is chosen, started, paused and left again.
// node qa/check-itch.mjs <Playwright entry> <folder of the unpacked zip> [evidence folder]. Needs no server; any request to another site fails the check.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { join, normalize } from 'node:path';
import { pathToFileURL } from 'node:url';

const [entry, folder, evidence] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const TYPES = { html: 'text/html', js: 'text/javascript', webp: 'image/webp', txt: 'text/plain' };
const serve = handler => new Promise(done => { const server = createServer(handler); server.listen(0, '127.0.0.1', () => done(server)); });
const files = await serve(async (request, response) => {
  const name = normalize(new URL(request.url, 'http://x').pathname);
  try {
    const body = await readFile(join(folder, name));
    response.writeHead(200, { 'content-type': TYPES[name.split('.').pop()] || 'application/octet-stream', 'access-control-allow-origin': '*' }).end(body);
  } catch { response.writeHead(404).end(); }
});
const zip = `http://127.0.0.1:${files.address().port}/`;
const host = await serve((_, response) => response.writeHead(200, { 'content-type': 'text/html' }).end(
  `<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><body style="margin:0;overflow:hidden"><iframe src="${zip}index.html" scrolling="no" sandbox="allow-scripts allow-popups allow-pointer-lock" allow="fullscreen" style="border:0;display:block;width:100vw;height:100vh"></iframe>`));
const page = `http://localhost:${host.address().port}/`;

const SIZES = [
  { name: 'computer', viewport: { width: 960, height: 600 } },
  { name: 'sideways', viewport: { width: 780, height: 360 }, hasTouch: true, isMobile: true },
  { name: 'upright', viewport: { width: 375, height: 667 }, hasTouch: true, isMobile: true },
];
const phone = 'Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/160.0.0.0 Mobile Safari/537.36';
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--mute-audio'] });
const problems = [];
try {
  for (const { name: size, ...options } of SIZES) {
    const context = await browser.newContext({ ...options, ...(options.isMobile ? { userAgent: phone } : {}) });
    const tab = await context.newPage(), press = target => options.hasTouch ? target.tap() : target.click();
    tab.on('pageerror', error => { if (!/pointer lock/i.test(String(error))) problems.push(`${size}: ${error}`); });
    tab.on('request', request => { if (!request.url().startsWith(zip) && !request.url().startsWith(page) && !/^(data|blob):/.test(request.url())) problems.push(`${size}: asks ${request.url()}`); });
    await tab.goto(page);
    const frame = tab.frames()[1], tiles = frame.locator('nav a:not(.own)');
    await tiles.first().waitFor();
    const worlds = await tiles.evaluateAll(all => all.map(tile => tile.getAttribute('href')));
    assert(worlds.length > 10, 'too few worlds');
    for (const world of worlds) {
      const name = world.replace('.html', '');
      await press(frame.locator(`nav a[href="${world}"]`));
      await frame.waitForURL(zip + world);
      const start = frame.locator('#overlay'), links = start.locator('.ow-editor');
      await links.nth(1).waitFor();
      await tab.waitForTimeout(300);
      // Everything on the start screen is inside the frame and nothing lies on something else. The game itself turns an upright phone's picture.
      const report = await frame.evaluate(({ width, height }) => {
        const box = node => { const r = node.getBoundingClientRect(); return { left: r.left, top: r.top, right: r.right, bottom: r.bottom }; };
        const title = document.querySelector('#overlay h1'), range = document.createRange(); range.selectNodeContents(title);
        const parts = [box(range), ...[...document.querySelectorAll('#overlay .ow-editor')].map(box)];
        const outside = parts.filter(r => r.left < -1 || r.top < -1 || r.right > width + 1 || r.bottom > height + 1).length;
        let over = 0;
        parts.forEach((a, i) => parts.slice(i + 1).forEach(b => { if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) over++; }));
        return { name: title.innerText, outside, over };
      }, options.viewport);
      if (evidence) await tab.screenshot({ path: join(evidence, `${size}-${name}.jpg`), type: 'jpeg', quality: 70 });
      if (report.outside || report.over) problems.push(`${size}, ${name}: ${report.outside} parts of the start screen outside, ${report.over} on top of each other`);
      if (size !== 'computer' && !['city.html', worlds[1]].includes(world)) { await press(links.first()); await frame.waitForURL(zip + 'index.html'); continue; }
      // Read the start screen for two seconds like a person, start, get the first hint, pause, and go back to all worlds from there.
      await tab.waitForTimeout(2000);
      await press(frame.getByText(options.isMobile ? /tap to play|start/i : /start/i).first());
      await frame.waitForFunction(() => getComputedStyle(document.getElementById('overlay')).display === 'none', null, { timeout: 60000 });
      await frame.waitForFunction(() => document.getElementById('tip').style.opacity === '1', null, { timeout: 30000, polling: 100 }).catch(() => problems.push(`${size}, ${name}: no first hint after the start`));
      const hint = await frame.evaluate(() => { const r = document.getElementById('tip').getBoundingClientRect(); return { words: document.getElementById('tip').textContent, inside: r.left >= 0 && r.top >= 0 && r.right <= document.documentElement.clientWidth + 1 && r.bottom <= document.documentElement.clientHeight + 1 }; });
      if (!hint.inside || hint.words.length < 10) problems.push(`${size}, ${name}: the first hint "${hint.words}" is cut off`);
      if (options.isMobile) await frame.locator('#btn-pause').tap(); else { await frame.evaluate(() => document.exitPointerLock?.()); if (!await frame.locator('#pause-screen').isVisible()) await tab.keyboard.press('Escape'); }
      const back = frame.locator('#pause-screen .ow-editor').first();
      await back.waitFor({ timeout: 15000 });
      if (evidence && ['city', 'dragon'].includes(name)) await tab.screenshot({ path: join(evidence, `${size}-${name}-paused.jpg`), type: 'jpeg', quality: 70 });
      await press(back);
      await frame.waitForURL(zip + 'index.html');
    }
    console.log(`${size}: ${worlds.length} worlds chosen${size === 'computer' ? ', started, paused' : ''} and left again`);
    await context.close();
  }
} finally { await browser.close(); files.close(); host.close(); }
assert.deepEqual(problems, []);
console.log('PASS');
