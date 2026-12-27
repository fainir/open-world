// Can everything the game says be read? The key help, messages, hints, points and buttons must not lie on each other,
// and the first hint must come after the start, not after the page has loaded.
// node qa/check-messages.mjs <Playwright entry> [game file] [folder for pictures]. Needs no server and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
// LOOK=1 lists what covers what and goes on.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [entry, game = 'index.html', pictures] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const folder = await mkdtemp(join(tmpdir(), 'ow-messages-'));
// The three pages the server sends for this file: the city on the home page, a published world, and a saved or shared one.
const pages = { home: 'dict(base_demo=True, autoplay=True, guide=True)', published: 'dict(base_demo=True)', world: '{}' };
execFileSync(process.env.PYTHON || 'python3', ['-c', `
import sys
from pathlib import Path
from app.backend.game_security import game_response
for name, options in {${Object.entries(pages).map(([name, options]) => `'${name}': ${options}`).join(', ')}}.items():
    Path(sys.argv[1], name + '.html').write_bytes(game_response(sys.argv[2], **options).body)
`, folder, game], { env: { ...process.env, PYTHONPATH: '.' } });

const WINDOWS = { computer: [1440, 900], 'small computer': [1280, 720], 'beside the chat': [980, 720], 'small, beside the chat': [724, 680], phone: [844, 390], 'small phone': [667, 375], 'phone held upright': [390, 844] };
// The longest message among the worlds of this repository, and the longest hint.
const SAYS = { tip: 'A green dragon waits ahead! Tap ENTER to ride it, hold SHOOT to breathe fire', 'vehicle-prompt': 'Press E - Remote control helicopter', 'zone-prompt': 'Press E - Bouncy trampoline park', score: '12400 PTS', combo: 'COMBO x12' };
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  for (const page of Object.keys(pages)) for (const [name, [width, height]] of Object.entries(WINDOWS)) {
    const html = await readFile(join(folder, `${page}.html`), 'utf8'), end = html.lastIndexOf('</script>'), phone = name.includes('phone');
    const body = `${html.slice(0, end)}
window.game={P,V,getH,startGame,showTip,fires:()=>[Boolean(shooting),Boolean(keys['mouse0'])],stand(){P.set(-450,getH(-450,862)+1,862);yaw=Math.PI;pitch=-0.1;isFlying=false;mode='walk';V.set(0,0,0)}};
{const draw=R.render.bind(R);R.render=(...all)=>{if(window.drawing)draw(...all)}}
${html.slice(end)}`;
    const context = await browser.newContext({ viewport: { width, height }, hasTouch: phone, isMobile: phone });
    const tab = await context.newPage(), errors = [];
    tab.on('pageerror', error => { if (!/pointer lock/i.test(error)) errors.push(String(error)); });
    await tab.addInitScript(() => {
      let time = 0, waiting = [];
      performance.now = () => time;
      window.requestAnimationFrame = next => waiting.push(next);
      window.play = pictures => { while (pictures--) { time += 1000 / 60; const now = waiting; waiting = []; now.forEach(next => next(time)); } };
    });
    await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body }));
    await tab.goto('https://game.test/');
    await tab.waitForFunction(() => Boolean(window.game?.startGame));
    // Somebody reads the start screen first and presses start after two seconds. (On the home page the guide speaks instead.)
    const reads = page !== 'home' && ['computer', 'phone'].includes(name);
    await tab.evaluate(() => play(2));
    if (reads) await tab.waitForTimeout(2000);
    await tab.evaluate(() => { game.startGame(); play(30); });
    if (reads) await tab.waitForFunction(() => document.getElementById('tip').textContent.length > 20, null, { polling: 100, timeout: 5000 }).catch(() => assert.fail(`${page}, ${name}: the first hint never came`));
    // Where the help promises the X key, it has to be the same as a click, also for what a world brings itself (its robot, its snowmen).
    const x = await tab.evaluate(() => {
      if (!['bottom-bar', 'ow-play-guide'].some(id => /\bX\b/.test(document.getElementById(id)?.textContent))) return null;
      const press = type => { document.dispatchEvent(new KeyboardEvent(type, { code: 'KeyX', key: 'x', bubbles: true })); return game.fires(); };
      return [press('keydown'), press('keyup')];
    });
    if (x) assert.deepEqual(x, [[true, true], [false, false]], `${page}, ${name}: X shoots like a click`);
    if (page !== 'world' && !phone) assert.ok(x, `${page}, ${name}: the help names the X key`);
    await tab.evaluate(() => { game.stand(); play(30); });
    await tab.waitForTimeout(300); // the browser reports the height of the key help
    const seen = await tab.evaluate(says => {
      // Where the instructions for the model put a counter: at the top in the middle. Worlds with two things to count put the second one below it.
      const counter = document.createElement('div'); counter.textContent = 'RINGS 12/12'; counter.style.cssText = 'position:fixed;top:14px;left:50%;transform:translateX(-50%);font:bold 24px monospace;color:#fff'; document.body.append(counter);
      const bar = document.createElement('div'); bar.innerHTML = 'PIRATE SHIP<div style="height:12px;background:#f35"></div>'; bar.style.cssText = 'position:fixed;top:46px;left:50%;transform:translateX(-50%);width:40%;max-width:340px;text-align:center;font:bold 14px/1.3 monospace;color:#fff'; document.getElementById('hud').append(bar); // some worlds hang theirs into the game's own display, others into the page
      game.showTip(says.tip);
      const boxes = {}, add = (id, element) => { const r = element?.getBoundingClientRect(); if (r?.width && r.height && getComputedStyle(element).visibility !== 'hidden') boxes[id] = [r.left, r.top, r.right, r.bottom].map(Math.round); };
      for (const [id, words] of Object.entries(says)) { const e = document.getElementById(id); e.textContent = words; e.style.transition = 'none'; e.style.opacity = '1'; add(id, e); }
      for (const id of ['controls-bar', 'ow-play-guide', 'btn-pause', 'btn-fs', 'joy-base', 'mobile-center-btns', 'weapon-hud']) add(id, document.getElementById(id));
      for (const e of document.querySelectorAll('#mobile-btns .m-btn')) add(e.id, e);
      add('a counter', counter); add('a health bar', bar);
      return boxes;
    }, SAYS);
    if (pictures) { await tab.evaluate(() => { window.drawing = true; play(1); }); await tab.screenshot({ path: join(pictures, `${page}-${name.replace(/\W+/g, '-')}.jpg`), type: 'jpeg', quality: 80 }); }
    const over = ([a, b, c, d], [e, f, g, h]) => a + 2 < g && e + 2 < c && b + 2 < h && f + 2 < d, names = Object.keys(seen), wrong = [];
    for (let i = 0; i < names.length; i++) {
      const box = seen[names[i]];
      if (box[0] < 0 || box[1] < 0 || box[2] > width || box[3] > height) wrong.push(`${names[i]} reaches out of the window`);
      for (const other of names.slice(i + 1)) {
        // The two hints share a place and never show together; a round button's box has empty corners.
        if (names[i] === 'vehicle-prompt' && other === 'zone-prompt' || names[i].startsWith('btn-') && other.startsWith('btn-')) continue;
        if (over(box, seen[other])) wrong.push(`${names[i]} and ${other}`);
      }
    }
    console.log(`${page}, ${name} (${width} x ${height}): ${names.length} things, ${wrong.length ? `NOT readable: ${wrong.join('; ')}` : 'nothing covers anything'}`);
    for (const id of phone ? ['tip', 'vehicle-prompt', 'score', 'btn-pause', 'joy-base'] : ['tip', 'vehicle-prompt', 'zone-prompt', 'score', page === 'home' ? 'ow-play-guide' : 'controls-bar']) assert.ok(seen[id], `${page}, ${name}: ${id} is there`);
    if (!process.env.LOOK) { assert.deepEqual(wrong, [], `${page}, ${name}`); assert.deepEqual(errors, []); }
    await context.close();
  }
  if (!process.env.LOOK) console.log('Every message, hint and number can be read, none of them lies on a button, the first hint waits for the start, and X shoots like a click.');
} finally {
  await browser.close();
  await rm(folder, { recursive: true, force: true });
}
