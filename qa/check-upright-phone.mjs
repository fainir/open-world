// Can the game be steered on a phone, turned or held upright? Real touches on the stick and on the picture, named the way a player sees them.
// node qa/check-upright-phone.mjs <Playwright entry> [game file]. Needs no server and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [entry, game = 'index.html'] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const folder = await mkdtemp(join(tmpdir(), 'ow-upright-'));
// The two pages the server sends for this file: the city on the home page, and a world somebody saved.
execFileSync(process.env.PYTHON || 'python3', ['-c', `
import sys
from pathlib import Path
from app.backend.game_security import game_response
for name, options in (('city', dict(base_demo=True, autoplay=True, guide=True)), ('world', {})):
    Path(sys.argv[1], name + '.html').write_bytes(game_response(sys.argv[2], **options).body)
`, folder, game], { env: { ...process.env, PYTHONPATH: '.' } });

const PHONES = {
  turned: { viewport: { width: 844, height: 390 }, glass: { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] } },
  // Held upright, the picture lies on its side: its upper edge is at the right edge of the glass.
  upright: { viewport: { width: 390, height: 844 }, glass: { up: [1, 0], down: [-1, 0], left: [0, -1], right: [0, 1] } },
};
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  for (const page of ['city', 'world']) for (const [how, { viewport, glass }] of Object.entries(PHONES)) {
    const html = await readFile(join(folder, `${page}.html`), 'utf8'), end = html.lastIndexOf('</script>');
    const body = `${html.slice(0, end)}
window.game={P,V,keys,getH,startGame,get yaw(){return yaw},get pitch(){return pitch},stand(){P.set(-450,getH(-450,862)+1,862);yaw=Math.PI;pitch=-0.1;isFlying=false;mode='walk';V.set(0,0,0)}};R.render=()=>{};
${html.slice(end)}`;
    const context = await browser.newContext({ viewport, hasTouch: true, isMobile: true });
    const tab = await context.newPage(), errors = [];
    tab.on('pageerror', error => errors.push(String(error)));
    await tab.addInitScript(() => {
      let time = 0, waiting = [];
      performance.now = () => time;
      window.requestAnimationFrame = next => waiting.push(next);
      window.play = pictures => { while (pictures--) { time += 1000 / 60; const now = waiting; waiting = []; now.forEach(next => next(time)); } };
      window.middle = id => { const r = document.getElementById(id).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
      window.begin = () => { game.stand(); play(5); window.from = { z: game.P.z, yaw: game.yaw, pitch: game.pitch }; };
    });
    await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body }));
    await tab.goto('https://game.test/');
    await tab.waitForFunction(() => Boolean(window.game?.startGame));
    await tab.evaluate(() => { play(2); game.startGame(); play(60); });
    const finger = await context.newCDPSession(tab);
    const touch = (type, at) => finger.send('Input.dispatchTouchEvent', { type, touchPoints: at ? [{ x: at[0], y: at[1], id: 1 }] : [] });
    const move = async (id, [x, y], far) => {
      await tab.evaluate(() => begin());
      const at = await tab.evaluate(name => middle(name), id);
      await touch('touchStart', at);
      await touch('touchMove', [at[0] + far * x, at[1] + far * y]);
      return at;
    };
    for (const [way, path] of Object.entries(glass)) {
      const base = await move('joy-base', path, 40);
      const stick = await tab.evaluate(() => { const thumb = middle('joy-thumb'); play(60); return { thumb, ahead: game.P.z - from.z, turned: game.yaw - from.yaw }; });
      await touch('touchEnd');
      const followed = (stick.thumb[0] - base[0]) * path[0] + (stick.thumb[1] - base[1]) * path[1];
      await move('mobile-cam-area', path, 60);
      const look = await tab.evaluate(() => ({ turned: game.yaw - from.yaw, up: game.pitch - from.pitch }));
      await touch('touchEnd');
      console.log(`${page}, phone ${how}, ${way}: stick walks ${stick.ahead.toFixed(1)} and turns ${stick.turned.toFixed(1)}, the thumb follows ${Math.round(followed)} px; a drag turns ${look.turned.toFixed(2)} and looks up ${look.up.toFixed(2)}`);
      const walks = { up: stick.ahead > 3, down: stick.ahead < -1, left: stick.turned > 1, right: stick.turned < -1 }[way];
      const looks = { up: look.up > .1, down: look.up < -.1, left: look.turned > .1, right: look.turned < -.1 }[way];
      assert.ok(walks, `${page}, phone ${how}: the stick goes ${way}`);
      assert.ok(way === 'up' || way === 'down' ? Math.abs(stick.turned) < .1 : true, `${page}, phone ${how}: pushing ${way} does not turn the player`);
      assert.ok(followed > 30, `${page}, phone ${how}: the thumb stays under the finger`);
      assert.ok(looks && Math.min(Math.abs(look.turned), Math.abs(look.up)) < .01, `${page}, phone ${how}: the view follows a drag ${way} and nothing else`);
    }
    assert.deepEqual(errors, []);
    await context.close();
  }
  console.log('The stick and the picture follow the finger, also on a phone held upright.');
} finally {
  await browser.close();
  await rm(folder, { recursive: true, force: true });
}
