// Is it true what app/backend/agent.py tells the model about the first seconds of the game, about directions, sizes and places?
// node qa/check-first-sight.mjs <Playwright entry> [game file]. Needs no server and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
// Every number is read out of the text and compared with the game. What a model makes of the text is not checked here.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';

const [entry, game = 'index.html'] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const agent = await readFile(new URL('../app/backend/agent.py', import.meta.url), 'utf8');
const text = name => agent.match(new RegExp(`^${name} = """(.*?)"""`, 'ms'))[1];
const [rules, city, other] = ['FIRST_SIGHT', 'CITY_START', 'OTHER_START'].map(text);
const numbers = (told, pattern) => (told.match(pattern) ?? assert.fail(`agent.py no longer says: ${pattern}`)).slice(1).map(Number);
const [startX, startY, startZ] = numbers(city, /starts at x=(-?\d+), y=(\d+), z=(-?\d+)/);
const [seconds, landZ] = numbers(city, /lands after (\d+) seconds near z=(\d+)/);
const [groundX, groundZ] = numbers(city, /on the ground: around x=(-?\d+), its near side at z=(\d+)/);
const [low, lowX, high, highX] = numbers(city, /slopes from (\d+) high at x=(-?\d+) to (\d+) at x=(-?\d+)/);
const [freeZ] = numbers(city, /free up to z=(\d+)/);
const [flyX, flyLow, flyHigh, flyFrom, flyTo] = numbers(city, /What flies: around x=(-?\d+), y from (\d+) to (\d+), z from (\d+) to (\d+)/);
const [otherSeconds, otherLands, otherNear, otherFrom, otherTo, otherLow, otherHigh] = numbers(other, /for (\d+) seconds and land about (\d+) units ahead: .*? near side (\d+) units .*? is (\d+) to (\d+) ahead and (\d+) to (\d+) above/);
const [person, car, houseLow, houseHigh] = numbers(rules, /person is ([\d.]+) tall, a car ([\d.]+) long, most houses are (\d+) to (\d+) high/);
const [vanish] = numbers(rules, /vanish when they are more than (\d+) units/);
const [least] = numbers(rules, /one and a half times its length but at least (\d+) units/);
const [before] = numbers(rules, /start there on foot, (\d+) units before/);
const [street, block] = numbers(rules, /x or z = (\d+) plus any multiple of (\d+)/);
const side = /`rgt\(\)` points to the player's (LEFT|RIGHT)/.exec(rules)[1];
const turns = [...rules.matchAll(/`(yaw=0|-?Math\.PI(?:\/2)?)` (?:looks )?toward ([+-][xz])/g)].map(([, yaw, way]) => [{ 'yaw=0': 0, 'Math.PI': Math.PI, 'Math.PI/2': Math.PI / 2, '-Math.PI/2': -Math.PI / 2 }[yaw], way]);
assert.equal(turns.length, 4, 'four directions are named');

const html = await readFile(game, 'utf8');
const end = html.lastIndexOf('</script>');
const body = `${html.slice(0, end)}
window.game={scene,cam,P,V,getH,colBldg,isOnWater,startGame,spawnNPC,npcs,bldgs,mkCar,charG,fwd,rgt,THREE,get flying(){return isFlying},set flying(v){isFlying=v},get yaw(){return yaw},set yaw(v){yaw=v}};R.render=()=>{};
${html.slice(end)}`;
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const tab = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await tab.addInitScript(() => {
    let time = 0, waiting = [];
    performance.now = () => time;
    window.requestAnimationFrame = next => waiting.push(next);
    window.play = pictures => { while (pictures--) { time += 1000 / 60; const now = waiting; waiting = []; now.forEach(next => next(time)); } };
    // Is a thing of this height in the picture? Its middle has to be. How many pixels tall is it?
    window.seen = (x, y, z, size) => {
      game.cam.updateMatrixWorld();
      const [low, high] = [y - size / 2, y + size / 2].map(y => new game.THREE.Vector3(x, y, z).project(game.cam));
      return { inside: Math.abs(low.x) < 1 && Math.abs(low.y + high.y) < 2 && low.z < 1, left: low.x < 0, pixels: Math.round((high.y - low.y) * 360) };
    };
  });
  await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body }));
  await tab.goto('https://game.test/');
  await tab.waitForFunction(() => Boolean(window.game));
  await tab.evaluate(() => { play(2); game.startGame(); });
  const where = () => tab.evaluate(() => ({ x: game.P.x, y: game.P.y, z: game.P.z, high: game.P.y - game.getH(game.P.x, game.P.z) }));

  const start = await where();
  assert.ok(Math.hypot(start.x - startX, start.y - startY, start.z - startZ) < 5, 'the start is where the text says');
  const views = [];
  let landed;
  for (let second = 1; second <= 30 && !landed; second++) {
    views.push({ second, ...await tab.evaluate(([groundX, groundZ, flyX, flyY, flyZ, least, side]) => {
      play(60);
      // A companion of 2, 14 and 30 units, where the text puts it.
      const along = Math.abs(game.fwd().z), friends = [2, 14, 30].map(long => {
        const ahead = Math.max(least, 1.5 * long), at = game.P.clone().addScaledVector(game.fwd(), ahead).addScaledVector(game.rgt(), ahead / 2);
        return seen(at.x, at.y, at.z, long / 2);
      });
      return { z: Math.round(game.P.z), high: game.P.y - game.getH(game.P.x, game.P.z), along, castle: seen(groundX, game.getH(groundX, groundZ + 20) + 20, groundZ + 20, 40), whale: seen(flyX, flyY, flyZ, 30),
        friends: friends.every(f => f.inside), sides: friends.every(f => f.left === (side === 'LEFT')) };
    }, [groundX, groundZ, flyX, (flyLow + flyHigh) / 2, (flyFrom + flyTo) / 2, least, side]) });
    if (views.at(-1).high < 3) landed = { ...await where(), second };
  }
  for (const v of views) console.log(`${v.second} s: z ${v.z}, ${Math.round(v.high)} above the ground; on the ground ${v.castle.inside ? 'in view' : 'NOT in view'}, ${v.castle.pixels} px; in the air ${v.whale.inside ? 'in view' : 'NOT in view'}, ${v.whale.pixels} px; companions ${v.friends ? 'in view' : 'NOT in view'}`);
  assert.ok(landed, 'the player lands within half a minute');
  assert.ok(Math.abs(landed.second - seconds) <= 2 && Math.abs(landed.z - landZ) <= 20, 'the landing is when and where the text says');
  assert.ok(Math.abs(landed.x - groundX) < 60 && landed.z < groundZ && landed.z > groundZ - 60, 'the player lands just in front of the recommended place');
  assert.ok(views.every(v => v.castle.inside), 'what stands on the recommended ground is in view from the first second to the landing');
  assert.ok(views.filter(v => v.whale.inside).length >= views.length - 3, 'what flies at the recommended place is in view nearly all the time');
  assert.ok(views.every(v => v.friends), 'a companion of any size is in view all the time');
  assert.ok(views.every(v => v.sides), `rgt() points to the player's ${side}`);
  assert.deepEqual([otherSeconds, otherLands, otherNear, otherFrom, otherTo, otherLow, otherHigh], [seconds, landZ, groundZ, flyFrom, flyTo, flyLow, flyHigh], 'the general rule has the measured numbers of the city');

  const strip = await tab.evaluate(([fromX, toX, fromZ, toZ, lowX, highX]) => {
    const box = new game.THREE.Box3(), things = [], blocked = [];
    game.scene.updateMatrixWorld();
    game.scene.traverse(o => {
      if (!o.isMesh || !o.visible) return;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      box.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
      if (box.max.x - box.min.x > 300 || box.max.z - box.min.z > 300) return; // the ground, the sky, the water and merged scenery
      if (box.max.y - box.min.y < 3) return; // a passer-by or a car, which moves on
      if (box.max.x > fromX && box.min.x < toX && box.max.z > fromZ && box.min.z < toZ && box.max.y < 200) things.push([box.min.x, box.max.x, box.min.z, box.max.z, box.max.y - box.min.y].map(Math.round).join(' '));
    });
    for (let x = fromX; x <= toX; x += 5) for (let z = fromZ; z <= toZ; z += 5) if (game.colBldg(x, z, 1) || game.isOnWater(x, z)) blocked.push([x, z]);
    const slope = x => [0, 30, 60, 90].map(z => game.getH(x, fromZ + z)).reduce((a, b) => a + b) / 4;
    return { things, blocked, low: slope(lowX), high: slope(highX) };
  }, [groundX - 35, groundX + 35, groundZ, freeZ, lowX, highX]);
  console.log('strip', JSON.stringify(strip));
  assert.deepEqual(strip.blocked, [], 'no house and no water on the recommended ground');
  assert.deepEqual(strip.things, [], 'nothing stands on the recommended ground');
  assert.ok(Math.abs(strip.low - low) < 2 && Math.abs(strip.high - high) < 3, 'the strip slopes as the text says');

  const facts = await tab.evaluate(([vanish, street, block]) => {
    const size = o => new game.THREE.Box3().setFromObject(o).getSize(new game.THREE.Vector3()), streets = [0, 0], old = game.yaw;
    const ways = [0, Math.PI, Math.PI / 2, -Math.PI / 2].map(yaw => { game.yaw = yaw; const f = game.fwd(); return [yaw, Math.abs(f.x) > Math.abs(f.z) ? (f.x > 0 ? '+x' : '-x') : (f.z > 0 ? '+z' : '-z')]; });
    game.yaw = old;
    for (let n = Math.ceil((-740 - street) / block); street + n * block <= 740; n++) for (let along = -700; along <= 700; along += 7) for (const [x, z] of [[street + n * block, along], [along, street + n * block]]) { streets[0] += !game.colBldg(x, z, 1); streets[1]++; }
    const stay = away => { game.npcs.length = 0; for (let i = 0; i < 5; i++) game.spawnNPC('festivalGoer', game.P.x + away, game.P.z, 0); const made = game.npcs.slice(); play(1); return made.filter(n => game.npcs.includes(n)).length; };
    const houses = game.bldgs.map(b => b.h ?? b.height).filter(Boolean), car = size(game.mkCar());
    return { ways, streets: streets[0] / streets[1], near: stay(vanish - 20), far: stay(vanish + 20), houses, car: Math.max(car.x, car.z), person: size(game.charG).y };
  }, [vanish, street, block]);
  const usual = facts.houses.filter(h => h >= houseLow && h <= houseHigh).length / facts.houses.length;
  console.log(JSON.stringify({ ...facts, houses: `${facts.houses.length}, ${Math.round(100 * usual)}% from ${houseLow} to ${houseHigh}` }));
  for (const [yaw, way] of turns) assert.ok(facts.ways.some(([y, w]) => y === yaw && w === way), `yaw ${yaw} looks toward ${way}`);
  assert.ok(facts.streets > .93, `streets run at ${street} plus a multiple of ${block}`);
  assert.deepEqual([facts.near, facts.far], [5, 0], `people from spawnNPC vanish beyond ${vanish} units`);
  assert.ok(usual > .7, 'most houses are as high as the text says');
  assert.ok(Math.abs(facts.car - car) < .2 && Math.abs(facts.person - person) < .2, 'a car and a person are as big as the text says');

  // The game starts on foot in front of a far place: something 16 high there is in view (in the first second
  // the camera may still be turning), and the player stands on dry, free ground.
  for (const [place, x, z, yaw] of [['the beach', 820, 300, -Math.PI / 2], ['the beach group', 1400, -1400, -Math.PI / 2], ['the desert', 0, -1800, 0], ['the hills', 0, 1300, Math.PI], ['the middle of the city', street, street, Math.PI]]) {
    const foot = await tab.evaluate(([x, z, yaw, before]) => {
      game.yaw = yaw;
      const from = new game.THREE.Vector3(x, 0, z).addScaledVector(game.fwd(), -before);
      game.P.set(from.x, game.getH(from.x, from.z) + 1, from.z); game.V.set(0, 0, 0); game.flying = false;
      let views = 0;
      for (let s = 0; s < 10; s++) { play(60); views += seen(x, game.getH(x, z) + 8, z, 16).inside; }
      return { views, house: !!game.colBldg(from.x, from.z, .5), high: +(game.P.y - game.getH(game.P.x, game.P.z)).toFixed(1), ground: +game.getH(from.x, from.z).toFixed(1), moved: +Math.hypot(game.P.x - from.x, game.P.z - from.z).toFixed(1) };
    }, [x, z, yaw, before]);
    console.log(`on foot, ${before} before ${place}`, JSON.stringify(foot));
    assert.ok(foot.views >= 9 && !foot.house && foot.ground > -.8 && foot.moved < 3 && foot.high < 3, `a start on foot in front of ${place} shows it`);
  }
  console.log('Everything the text says about the start, the free ground, directions, sizes and far places is true for this game.');
} finally {
  await browser.close();
}
