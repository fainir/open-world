// Is it true what app/backend/agent.py tells the model about the start of the game, about directions, sizes and places?
// node qa/check-first-sight.mjs <Playwright entry> [game file]. Needs python3, no server, and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
// Every number is read out of the text and measured in the game. What a model makes of the text is not checked here.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [entry, game = 'index.html'] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const told = JSON.parse(execFileSync(process.env.PYTHON ?? 'python3', ['-c', `
import ast, json, sys
known = {}
def value(n):
    return known[n.id] if isinstance(n, ast.Name) else value(n.left) + value(n.right) if isinstance(n, ast.BinOp) else n.value
for n in ast.parse(open(sys.argv[1], encoding='utf-8').read()).body:
    if isinstance(n, ast.Assign) and n.targets[0].id in ('FIRST_SIGHT', 'START', 'ON_FOOT', 'PLACES', 'CITY_START', 'OTHER_START', 'OTHER_PLACE'):
        known[n.targets[0].id] = value(n.value)
print(json.dumps(known))`, fileURLToPath(new URL('../app/backend/agent.py', import.meta.url))], { encoding: 'utf8' }));
const numbers = (text, pattern) => (text.match(pattern) ?? assert.fail(`agent.py no longer says: ${pattern}`)).slice(1).map(Number);
const turn = words => ({ 'yaw=0': 0, 'yaw=Math.PI': Math.PI, 'yaw=Math.PI/2': Math.PI / 2, 'yaw=-Math.PI/2': -Math.PI / 2 }[words] ?? assert.fail(`no such direction: ${words}`));

const [startX, startY, startZ, seconds, landZ] = numbers(told.CITY_START, /glides from x=(-?\d+), y=(\d+), z=(-?\d+) .*? after (\d+) seconds near z=(\d+)/);
const [flyX, flyLow, flyHigh, flyFrom, flyTo] = numbers(told.CITY_START, /What flies is around x=(-?\d+), y from (\d+) to (\d+), z from (\d+) to (\d+)/);
const [otherSeconds, otherLands, otherNear, otherFrom, otherTo, otherLow, otherHigh] = numbers(told.OTHER_START, /for (\d+) seconds and land about (\d+) units ahead: .*? near side (\d+) units .*? is (\d+) to (\d+) ahead and (\d+) to (\d+) above/);
const [smallNear, smallFar] = numbers(told.FIRST_SIGHT, /Small things .*? stand (\d+) to (\d+) units ahead/);
const [houseNear] = numbers(told.FIRST_SIGHT, /at least (\d+) units ahead, at least as far as it is wide, and at least twice as far as it is high/);
const [flat] = numbers(told.FIRST_SIGHT, /Something flat .*? begins (\d+) units ahead/);
const [least] = numbers(told.FIRST_SIGHT, /one and a half times its length but at least (\d+) units/);
const [person, car, houseLow, houseHigh] = numbers(told.FIRST_SIGHT, /person is ([\d.]+) tall, a car ([\d.]+) long, most houses are (\d+) to (\d+) high/);
const [crowd, vanish] = numbers(told.FIRST_SIGHT, /at most (\d+) more people, and those more than (\d+) units/);
const side = /`rgt\(\)` points to the player's (LEFT|RIGHT)/.exec(told.FIRST_SIGHT)[1];
const ways = [...told.FIRST_SIGHT.matchAll(/`(yaw=0|-?Math\.PI(?:\/2)?)` (?:looks )?toward ([+-][xz])/g)].map(([, yaw, way]) => [turn(yaw.startsWith('yaw') ? yaw : `yaw=${yaw}`), way]);
assert.equal(ways.length, 4, 'four directions are named');
assert.deepEqual([otherSeconds, otherLands, otherFrom, otherTo, otherLow, otherHigh], [seconds, landZ, flyFrom, flyTo, flyLow, flyHigh], 'the general rule has the measured numbers of the city');

// Each place: where the player stands, where they look, and the free ground ahead.
const place = (name, line) => {
  const [, x, z, yaw] = line.match(/x=(-?\d+), z=(-?\d+) with `(yaw=[^`]+)`/), [x1, x2, z1, z2] = numbers(line, /ahead: .*?x from (-?\d+) to (-?\d+), z from (-?\d+) to (-?\d+)/);
  return { name, x: +x, z: +z, yaw: turn(yaw), free: [Math.min(x1, x2), Math.max(x1, x2), Math.min(z1, z2), Math.max(z1, z2)] };
};
const places = [place('the meadow', told.CITY_START.match(/^3\..*$/m)[0]), ...['The beach', 'The desert', 'The middle of the city'].map(name => place(name, told.PLACES.match(new RegExp(`^- ${name}: .*$`, 'm'))[0]))];
const sides = [...told.CITY_START.matchAll(/(?:both sides, |and )x? ?from (-?\d+) to (-?\d+)/g)].map(m => [Math.min(+m[1], +m[2]), Math.max(+m[1], +m[2])]);
assert.equal(told.ON_FOOT, `  P.set(${places[0].x},getH(${places[0].x},${places[0].z})+1,${places[0].z});\n  yaw=Math.PI; pitch=-0.1;\n  isFlying=false;mode='walk';\n  V.set(0,0,0);\n`, 'the lines to copy have the numbers of the meadow');
assert.equal(places[0].yaw, Math.PI);

const html = await readFile(game, 'utf8');
assert.equal(html.split(told.START).length, 2, 'the lines to replace stand in the game once');
const end = html.lastIndexOf('</script>');
const body = `${html.slice(0, end)}
window.game={scene,cam,P,V,getH,colBldg,startGame,spawnNPC,npcs,bldgs,mkCar,charG,fwd,rgt,THREE,stand(x,z,turn){${told.ON_FOOT.replace(/-?\d+,getH\(.*?\)\+1,-?\d+/, 'x,getH(x,z)+1,z').replace('Math.PI', 'turn')}},get yaw(){return yaw},set yaw(v){yaw=v}};R.render=()=>{};
${html.slice(end)}`;
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const tab = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await tab.addInitScript(() => {
    let time = 0, waiting = [];
    performance.now = () => time;
    window.requestAnimationFrame = next => waiting.push(next);
    window.play = pictures => { while (pictures--) { time += 1000 / 60; const now = waiting; waiting = []; now.forEach(next => next(time)); } };
    // Is something this wide and tall in the picture, from its foot to its top? How many pixels tall is it?
    window.seen = (x, foot, z, tall, wide = 0) => {
      const { cam, THREE } = game; cam.updateMatrixWorld();
      const right = new THREE.Vector3(1, 0, 0).applyQuaternion(cam.quaternion).multiplyScalar(wide / 2), at = new THREE.Vector3(x, foot, z);
      const [low, top, left, far] = [at, at.clone().setY(foot + tall), at.clone().sub(right), at.clone().add(right)].map(p => p.clone().project(cam));
      return { inside: low.z < 1 && Math.abs(low.y) < 1 && Math.abs(top.y) < 1 && Math.abs(left.x) < 1 && Math.abs(far.x) < 1, left: low.x < 0, pixels: Math.round((top.y - low.y) * 360) };
    };
    // How many things the graphics chip has to draw for this picture. A phone feels it above 2,000.
    window.drawn = () => {
      const { cam, scene, THREE } = game; cam.updateMatrixWorld(); scene.updateMatrixWorld();
      const view = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); let n = 0;
      scene.traverseVisible(o => { if ((o.isMesh || o.isPoints || o.isLine || o.isSprite) && (!o.frustumCulled || view.intersectsObject(o))) n++; });
      return n;
    };
  });
  await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body }));
  await tab.goto('https://game.test/');
  await tab.waitForFunction(() => Boolean(window.game));

  // Before the start, while everything still stands where it was built: is the ground free that the text calls free?
  const ground = await tab.evaluate(areas => {
    const { scene, getH, colBldg, THREE } = game, ray = new THREE.Raycaster(), box = new THREE.Box3(), all = [];
    scene.updateMatrixWorld();
    scene.traverse(o => {
      if (!o.isMesh || !o.geometry) return;
      if (o.isInstancedMesh) { o.computeBoundingBox(); box.copy(o.boundingBox); } else { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.copy(o.geometry.boundingBox); }
      all.push([o, box.applyMatrix4(o.matrixWorld).clone()]);
    });
    return areas.map(([x0, x1, z0, z1]) => {
      const near = all.filter(([, b]) => b.max.x > x0 && b.min.x < x1 && b.max.z > z0 && b.min.z < z1 && b.min.y < 90).map(([o]) => o), on = [], heights = [];
      for (let x = x0; x <= x1; x += 4) for (let z = z0; z <= z1; z += 4) {
        const h = getH(x, z); heights.push(h);
        ray.set(new THREE.Vector3(x, h + 45, z), new THREE.Vector3(0, -1, 0)); ray.far = 43.5; // whatever is higher than a person's hip and lower than 45
        if (h < -.8 || colBldg(x, z, 1) || ray.intersectObjects(near, false).length) on.push([x, z]);
      }
      return { on, rise: +(Math.max(...heights) - Math.min(...heights)).toFixed(1) };
    });
  }, [...places.map(p => p.free), ...sides.map(([a, b]) => [a, b, places[0].free[2], places[0].free[3]])]);
  [...places.map(p => p.name), 'the meadow, one side', 'the meadow, other side'].forEach((name, i) => {
    console.log(`${name}: ${ground[i].on.length ? `NOT free at ${JSON.stringify(ground[i].on.slice(0, 5))}` : 'free'}, rises by ${ground[i].rise}`);
    assert.deepEqual(ground[i].on, [], `${name}: the ground is as free as the text says`);
  });
  assert.equal(ground.length, 6);
  assert.ok(ground[0].rise < 4, 'the meadow is nearly level');

  await tab.evaluate(() => { play(2); game.startGame(); });
  const where = () => tab.evaluate(() => ({ x: game.P.x, y: game.P.y, z: game.P.z, high: game.P.y - game.getH(game.P.x, game.P.z) }));
  // Companions of 2, 14 and 30 units, where the text puts them.
  await tab.evaluate(([least, side]) => {
    window.friends = sizes => sizes.map(long => {
      const ahead = Math.max(least, 1.5 * long), at = game.P.clone().addScaledVector(game.fwd(), ahead).addScaledVector(game.rgt(), ahead / 2), s = seen(at.x, at.y, at.z, long / 2);
      return s.inside && s.left === (side === 'LEFT');
    }).every(Boolean);
  }, [least, side]);

  const start = await where();
  assert.ok(Math.hypot(start.x - startX, start.y - startY, start.z - startZ) < 5, 'the start is where the text says');
  const views = [];
  let landed, usual;
  for (let second = 1; second <= 30 && !landed; second++) {
    views.push({ second, ...await tab.evaluate(([flyX, flyY, flyZ]) => {
      play(60);
      return { z: Math.round(game.P.z), high: game.P.y - game.getH(game.P.x, game.P.z), whale: seen(flyX, flyY - 15, flyZ, 30), friends: friends([2, 14, 30]) };
    }, [flyX, (flyLow + flyHigh) / 2, (flyFrom + flyTo) / 2]) });
    if (second === 3) usual = await tab.evaluate(() => drawn());
    if (views.at(-1).high < 3) landed = { ...await where(), second };
  }
  console.log(`in the air: ${views.map(v => `${v.second} s ${v.whale.inside ? v.whale.pixels + ' px' : 'NOT in view'}`).join(', ')}; ${usual} things to draw`);
  assert.ok(landed, 'the player lands within half a minute');
  assert.ok(Math.abs(landed.second - seconds) <= 2 && Math.abs(landed.z - landZ) <= 20, 'the landing is when and where the text says');
  assert.ok(otherNear > landed.z - startZ && otherNear < landed.z - startZ + 60, 'what stands on the ground is just beyond the landing');
  assert.ok(views.filter(v => v.whale.inside).length >= views.length - 3, 'what flies at the recommended place is in view nearly all the time');
  assert.ok(views.every(v => v.friends), 'a companion of any size is in view all the time, on the side the text names');

  for (const { name, x, z, yaw, free } of places) {
    const r = await tab.evaluate(([x, z, yaw, free, small, houseNear, flat]) => {
      const { P, getH, fwd, rgt } = game; game.stand(x, z, yaw);
      const ahead = (far, aside = 0) => { const at = new game.THREE.Vector3(x, 0, z).addScaledVector(fwd(), far).addScaledVector(rgt(), aside); return [at.x, getH(at.x, at.z), at.z]; };
      const inside = ([x, , z]) => x >= free[0] && x <= free[1] && z >= free[2] && z <= free[3];
      const gap = Math.hypot(...[0, 1].map(i => Math.max(free[2 * i] - [x, z][i], [x, z][i] - free[2 * i + 1], 0))), house = Math.max(houseNear, gap), out = { small: [], house: 0, castle: 0, friends: 0 };
      for (let s = 1; s <= 14; s++) {
        play(60); if (s < 3) continue; // the camera flies here from the title picture
        out.small.push(...small.flatMap(far => [-.45, .45].map(part => { const [a, b, c] = ahead(far, far * part), v = seen(a, b, c, 1.7); return v.inside ? v.pixels : 0; })));
        out.house += seen(...ahead(house), 15, 15).inside; out.castle += seen(...ahead(70), 35, 70).inside; out.friends += friends([2, 14]);
      }
      // A field of 40 by 80 on a level base: how much of the picture lies between its first and its last line?
      const field = []; for (let far = flat; far <= flat + 80; far += 4) for (const aside of [-20, 0, 20]) field.push(ahead(far, aside)[1]);
      const line = far => { const [a, , c] = ahead(far); return new game.THREE.Vector3(a, Math.max(...field), c).project(game.cam).y; };
      return { ...out, field: Math.round((line(flat + 80) - line(flat)) * 360), small: Math.min(...out.small), house: out.house, gap, onFree: inside(ahead(house)), moved: Math.hypot(P.x - x, P.z - z), high: P.y - getH(P.x, P.z), blocked: !!game.colBldg(x, z, 1), wet: getH(x, z) < -.8, drawn: drawn() };
    }, [x, z, yaw, free, [smallNear, 15, smallFar], houseNear, flat]);
    console.log(`on foot at ${name}: a person ${smallNear} to ${smallFar} ahead is at least ${r.small} px tall, a house in view ${r.house} of 12 s, a castle ${r.castle}, companions ${r.friends}, a field is ${r.field} px deep; ${r.drawn} things to draw`);
    assert.ok(!r.blocked && !r.wet && r.moved < 3 && r.high < 3, `${name}: the player stands on free, dry ground`);
    assert.ok(r.small > 15, `${name}: people and animals are in view on both sides`);
    assert.deepEqual([r.house, r.castle, r.friends], [12, 12, 12], `${name}: a house, a castle and companions are in view`);
    assert.ok(r.field > 50, `${name}: a field is seen from its edge`);
    assert.ok(r.onFree && r.gap < 40, `${name}: the free ground begins near the player and where a house may stand`);
    assert.ok(r.drawn < 1.3 * usual, `${name}: the picture is about as light as the usual start`);
  }

  const facts = await tab.evaluate(vanish => {
    const size = o => new game.THREE.Box3().setFromObject(o).getSize(new game.THREE.Vector3()), old = game.yaw;
    const ways = [0, Math.PI, Math.PI / 2, -Math.PI / 2].map(yaw => { game.yaw = yaw; const f = game.fwd(); return [yaw, Math.abs(f.x) > Math.abs(f.z) ? (f.x > 0 ? '+x' : '-x') : (f.z > 0 ? '+z' : '-z')]; });
    game.yaw = old;
    const stay = away => { game.npcs.length = 0; for (let i = 0; i < 5; i++) game.spawnNPC('festivalGoer', game.P.x + away, game.P.z, 0); const made = game.npcs.slice(); play(1); return made.filter(n => game.npcs.includes(n)).length; };
    const houses = game.bldgs.map(b => b.h ?? b.height).filter(Boolean), car = size(game.mkCar());
    return { ways, near: stay(vanish - 20), far: stay(vanish + 20), houses, car: Math.max(car.x, car.z), person: size(game.charG).y };
  }, vanish);
  const usualHouses = facts.houses.filter(h => h >= houseLow && h <= houseHigh).length / facts.houses.length;
  console.log(JSON.stringify({ ...facts, houses: `${facts.houses.length}, ${Math.round(100 * usualHouses)}% from ${houseLow} to ${houseHigh}` }));
  for (const [yaw, way] of ways) assert.ok(facts.ways.some(([y, w]) => y === yaw && w === way), `yaw ${yaw} looks toward ${way}`);
  assert.deepEqual([facts.near, facts.far], [5, 0], `people from spawnNPC vanish beyond ${vanish} units`);
  assert.ok(usualHouses > .7, 'most houses are as high as the text says');
  assert.ok(Math.abs(facts.car - car) < .2 && Math.abs(facts.person - person) < .2, 'a car and a person are as big as the text says');

  // A crowd that an edit makes while the game loads.
  await tab.reload();
  await tab.waitForFunction(() => Boolean(window.game));
  const more = await tab.evaluate(([x, z]) => { const before = game.npcs.length; for (let i = 0; i < 60; i++) game.spawnNPC('festivalGoer', x + i % 9, z + 20, 0); return game.npcs.length - before; }, [places[0].x, places[0].z]);
  assert.equal(more, crowd, 'spawnNPC makes as many people as the text says');
  console.log('Everything the text says about the start, the places, directions and sizes is true for this game.');
} finally {
  await browser.close();
}
