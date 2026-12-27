// Is the quicker start the same game? The same random numbers and the same clock in both, step by step.
// node qa/check-quick-start.mjs <Playwright entry> [evidence folder] [game file]. Needs no server and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [entry, evidence = 'qa/quick-start', game = 'index.html'] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const folder = await mkdtemp(join(tmpdir(), 'ow-quick-'));
await mkdir(evidence, { recursive: true });
// The four pages the server would send: the city and a changed world, before and after.
execFileSync(process.env.PYTHON || 'python3', ['-c', `
import sys
from pathlib import Path
from app.backend import base_game_startup, game_security
def pages(name):
    for page, options in (('city', dict(base_demo=True, autoplay=True, guide=True)), ('world', {})):
        Path(sys.argv[1], page + '-' + name + '.html').write_bytes(game_security.game_response(sys.argv[2], **options).body)
pages('after')
base_game_startup.LARGE_FIRST = ''
game_security.with_quick_start = lambda html: html
pages('before')
`, folder, game]);
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });

function sameNumbersAndClock() {
  let seed = 1, time = 1000, waiting = [], id = 0;
  Math.random = () => { seed = seed * 16807 % 2147483647; return (seed - 1) / 2147483646; };
  performance.now = () => time;
  Date.now = () => 1.7e12 + time;
  window.requestAnimationFrame = step => { waiting.push([++id, step]); return id; };
  window.cancelAnimationFrame = gone => { waiting = waiting.filter(([one]) => one !== gone); };
  const later = setTimeout;
  window.setInterval = () => 0;
  window.setTimeout = (run, wait, ...rest) => wait > 5 ? 0 : later(run, wait, ...rest);
  window.check = {
    seed: value => { const old = seed; if (value) seed = value; return old; },
    step: () => { time += 16; const now = waiting; waiting = []; for (const [, step] of now) step(time); },
  };
}

function lookAtTheWorld() {
  const { scene, cam, P, R } = check.game, known = new Map();
  const sum = array => { const bytes = new Uint8Array(array.buffer, array.byteOffset, array.byteLength); let hash = 2166136261; for (const byte of bytes) hash = Math.imul(hash ^ byte, 16777619); return hash >>> 0; };
  const shape = g => {
    if (!known.has(g)) known.set(g, Object.keys(g.attributes).sort().map(name => name + g.attributes[name].itemSize + ':' + g.attributes[name].count + ':' + sum(g.attributes[name].array)).join() + (g.index ? sum(g.index.array) : '') + JSON.stringify(g.groups));
    return known.get(g);
  };
  const look = m => [m.type, m.color?.getHex(), m.roughness, m.metalness, m.emissive?.getHex(), m.emissiveIntensity, m.transparent, m.opacity, m.side, m.visible, m.depthWrite].join();
  scene.updateMatrixWorld();
  const things = [], shown = [];
  scene.traverse(o => {
    things.push([o.type, o.visible, o.castShadow, o.receiveShadow, o.renderOrder, o.matrixWorld.elements.join(), o.geometry ? shape(o.geometry) + [].concat(o.material).map(look).join('/') : ''].join('#'));
    shown.push(o.layers.mask);
  });
  R.render(scene, cam);
  return { things, waiting: shown.filter(mask => mask !== 1).length, camera: cam.matrixWorld.elements.join(), player: [P.x, P.y, P.z].join(), numbers: check.seed(), picture: R.domElement.toDataURL('image/jpeg', .85) };
}

async function play(page, name, steps) {
  const context = await browser.newContext({ viewport: { width: 900, height: 500 } });
  const tab = await context.newPage(), errors = [];
  tab.on('pageerror', error => errors.push(error.message));
  await tab.addInitScript(sameNumbersAndClock);
  // A picture uses random numbers too. It gets its own, so that one picture less changes nothing else.
  const hook = `check.game={scene,cam,P,R};{const draw=R.render.bind(R);R.render=(...all)=>{const kept=check.seed(77);draw(...all);check.seed(kept)}}\n`;
  const html = (await readFile(join(folder, `${page}-${name}.html`), 'utf8')).replace(/<\/script>\s*<\/body>\s*<\/html>\s*$/, end => hook + end);
  await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body: html }));
  await tab.goto('https://game.test/', { waitUntil: 'load' });
  await tab.evaluate(() => check.seed(4242));
  const seen = [await tab.evaluate(lookAtTheWorld)];
  let done = 0;
  for (const step of steps) {
    if (page === 'world' && done === steps[0]) await tab.keyboard.press('Enter'); // its own start screen
    await tab.evaluate(count => { while (count--) check.step(); }, step - done);
    done = step;
    seen.push(await tab.evaluate(lookAtTheWorld));
  }
  await context.close();
  assert.deepEqual(errors, []);
  return seen;
}

// Milliseconds until the city is on the screen, on a phone screen with a processor six times slower than this one.
async function firstPicture(name) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  const tab = await context.newPage(), slow = await context.newCDPSession(tab);
  await tab.addInitScript(() => {
    const ask = requestAnimationFrame;
    window.requestAnimationFrame = step => ask(time => { step(time); if (step.name === 'animate') window.drawn ??= performance.now(); });
  });
  const body = await readFile(join(folder, `city-${name}.html`), 'utf8');
  await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body }));
  await slow.send('Emulation.setCPUThrottlingRate', { rate: 6 });
  await tab.goto('https://game.test/', { waitUntil: 'load' });
  await tab.waitForFunction(() => window.drawn);
  const time = await tab.evaluate(() => window.drawn);
  await context.close();
  return time;
}

try {
  for (const [page, steps] of [['city', [1, 3, 30, 200]], ['world', [5, 30, 200]]]) {
    const before = await play(page, 'before', steps), after = await play(page, 'after', steps);
    for (const [n, step] of [0, ...steps].entries()) {
      const [a, b] = [before[n], after[n]];
      assert.deepEqual(b.things, a.things, `${page}: every thing stands, looks and is shaped as before, step ${step}`);
      assert.equal(b.camera, a.camera);
      assert.equal(b.player, a.player);
      if (step) assert.equal(b.numbers, a.numbers, 'the game used the same random numbers');
      if (step >= 30 || page === 'world') {
        assert.equal(b.waiting, 0, 'nothing is still left out');
        if (step) assert.equal(b.picture, a.picture, `${page}: the same picture, step ${step}`);
      }
      if (page === 'city' && step === 1) for (const [name, one] of [['before', a], ['after', b]]) await writeFile(join(evidence, `first-picture-${name}.jpg`), Buffer.from(one.picture.split(',')[1], 'base64'));
      console.log(`${page}, step ${step}: ${a.things.length} things the same, ${b.waiting} of them follow later, ${b.picture === a.picture ? 'same picture' : 'picture not yet complete'}`);
    }
  }
  console.log('The quicker start is the same game.');
  const times = { before: [], after: [] };
  for (let round = 0; round < 3; round++) for (const name of ['before', 'after']) times[name].push(await firstPicture(name));
  const [before, after] = Object.values(times).map(list => Math.round(list.sort((a, b) => a - b)[1]));
  console.log(`First picture on a slow phone: ${before} ms before, ${after} ms now (middle one of three).`);
  assert.ok(after < before * .75, 'the start is clearly quicker');
} finally {
  await browser.close();
  await rm(folder, { recursive: true, force: true });
}
