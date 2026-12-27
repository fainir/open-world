// Is it true what app/backend/agent.py tells the model about the first seconds of the game?
// node qa/check-first-sight.mjs <Playwright entry> [game file]. Needs no server and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';

const [entry, game = 'index.html'] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const agent = await readFile(new URL('../app/backend/agent.py', import.meta.url), 'utf8');
const told = agent.match(/CITY_START = """(.*?)"""/s)[1];
const numbers = pattern => (told.match(pattern) ?? assert.fail(`agent.py no longer says: ${pattern}`)).slice(1).map(Number);
const [startX, startY, startZ] = numbers(/starts at x=(-?\d+), y=(\d+), z=(-?\d+)/);
const [seconds, landZ] = numbers(/lands after (\d+) seconds near z=(\d+)/);
const [groundX, groundFrom, groundTo] = numbers(/on the ground: around x=(-?\d+), z from (\d+) to (\d+)/);
const [flyX, flyLow, flyHigh, flyFrom, flyTo] = numbers(/What flies: around x=(-?\d+), y from (\d+) to (\d+), z from (\d+) to (\d+)/);

const html = await readFile(game, 'utf8');
const end = html.lastIndexOf('</script>');
const body = `${html.slice(0, end)}\nwindow.game={scene,cam,P,V,getH,colBldg,isOnWater,startGame,THREE,get flying(){return isFlying},get yaw(){return yaw}};R.render=()=>{};\n${html.slice(end)}`;
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const tab = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await tab.addInitScript(() => {
    let time = 0, waiting = [];
    performance.now = () => time;
    window.requestAnimationFrame = next => waiting.push(next);
    window.play = pictures => { while (pictures--) { time += 1000 / 60; const now = waiting; waiting = []; now.forEach(next => next(time)); } };
  });
  await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body }));
  await tab.goto('https://game.test/');
  await tab.waitForFunction(() => Boolean(window.game));
  await tab.evaluate(() => { play(2); game.startGame(); });
  const where = () => tab.evaluate(() => ({ x: game.P.x, y: game.P.y, z: game.P.z, high: game.P.y - game.getH(game.P.x, game.P.z), flying: game.flying }));
  // Is this box in the picture? Its middle has to be, and it must be at least this many pixels tall.
  const seen = (x, y, z, size) => tab.evaluate(([x, y, z, size]) => {
    game.cam.updateMatrixWorld();
    const [low, high] = [y - size / 2, y + size / 2].map(y => new game.THREE.Vector3(x, y, z).project(game.cam));
    const middle = (low.y + high.y) / 2;
    return { inside: Math.abs(low.x) < 1 && Math.abs(middle) < 1 && low.z < 1, pixels: Math.round((high.y - low.y) * 360) };
  }, [x, y, z, size]);

  const start = await where();
  console.log('start', start);
  assert.ok(Math.hypot(start.x - startX, start.y - startY, start.z - startZ) < 5, 'the start is where the text says');
  const views = [];
  let landed;
  for (let second = 1; second <= 30 && !landed; second++) {
    await tab.evaluate(() => play(60));
    const now = await where();
    const ground = await tab.evaluate(([x, z]) => game.getH(x, z), [groundX, (groundFrom + groundTo) / 2]);
    views.push({ second, z: Math.round(now.z), high: Math.round(now.high),
      castle: await seen(groundX, ground + 20, (groundFrom + groundTo) / 2, 40), whale: await seen(flyX, (flyLow + flyHigh) / 2, (flyFrom + flyTo) / 2, 30) });
    if (now.high < 3) landed = { ...now, second };
  }
  for (const v of views) console.log(`${v.second} s: z ${v.z}, ${v.high} above the ground; on the ground ${v.castle.inside ? 'in view' : 'NOT in view'}, ${v.castle.pixels} px; in the air ${v.whale.inside ? 'in view' : 'NOT in view'}, ${v.whale.pixels} px`);
  console.log('landed', landed);
  assert.ok(landed, 'the player lands within half a minute');
  assert.ok(Math.abs(landed.second - seconds) <= 2 && Math.abs(landed.z - landZ) <= 20, 'the landing is when and where the text says');
  assert.ok(landed.x < groundX + 60 && landed.x > groundX - 60 && landed.z < groundFrom, 'the player lands in front of the recommended place');
  assert.ok(views.every(v => v.castle.inside), 'what stands on the recommended ground is in view from the first second to the landing');
  assert.ok(views.filter(v => v.whale.inside).length >= views.length - 3, 'what flies at the recommended place is in view nearly all the time');

  const strip = await tab.evaluate(([fromX, toX, fromZ, toZ]) => {
    const box = new game.THREE.Box3(), things = [], blocked = [], heights = [];
    game.scene.updateMatrixWorld();
    game.scene.traverse(o => {
      if (!o.isMesh || !o.visible) return;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      box.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
      if (box.max.x - box.min.x > 300 || box.max.z - box.min.z > 300) return; // the ground, the sky, the water and merged scenery
      if (box.max.y - box.min.y < 3) return; // a passer-by or a car, which moves on
      if (box.max.x > fromX && box.min.x < toX && box.max.z > fromZ && box.min.z < toZ && box.max.y < 200) things.push([box.min.x, box.max.x, box.min.z, box.max.z].map(Math.round).join(' '));
    });
    for (let x = fromX; x <= toX; x += 5) for (let z = fromZ; z <= toZ; z += 5) {
      if (game.colBldg(x, z, 1) || game.isOnWater(x, z)) blocked.push([x, z]);
      heights.push(game.getH(x, z));
    }
    return { things, blocked, low: Math.round(Math.min(...heights)), high: Math.round(Math.max(...heights)) };
  }, [groundX - 35, groundX + 35, groundFrom, groundTo]);
  console.log('strip', strip);
  assert.deepEqual([strip.things, strip.blocked], [[], []], 'nothing stands on the recommended ground');
  console.log('The text for the model is true.');
} finally {
  await browser.close();
}
