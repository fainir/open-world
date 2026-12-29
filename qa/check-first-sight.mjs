// Is it true what app/backend/agent.py tells the model about the start of the game, about directions, sizes and places?
// node qa/check-first-sight.mjs <Playwright entry> [game file]. Needs python3, no server, and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
// The numbers are read out of the text and measured in the game, in the smallest usual window: 1024 pixels wide with the chat
// open beside the game. Not checked: advice (what counts as big, where to put a wish) and what a model makes of the text.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [entry, game = 'index.html'] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const told = JSON.parse(execFileSync(process.env.PYTHON ?? 'python3', ['-c', `
import ast, importlib.util, json, sys
known = {}
def value(n):
    return known[n.id] if isinstance(n, ast.Name) else value(n.left) + value(n.right) if isinstance(n, ast.BinOp) else n.value
for n in ast.parse(open(sys.argv[1], encoding='utf-8').read()).body:
    if isinstance(n, ast.Assign) and n.targets[0].id in ('FIRST_SIGHT', 'PLACES', 'ANOTHER', 'CITY_START', 'OTHER_PLACE', 'FLIES'):
        known[n.targets[0].id] = value(n.value)
spec = importlib.util.spec_from_file_location('wish_start', sys.argv[2]); wish = importlib.util.module_from_spec(spec); spec.loader.exec_module(wish)
print(json.dumps({**known, 'START': wish.START, 'ON_FOOT': wish.start_lines('meadow')}))`, ...['agent', 'wish_start'].map(name => fileURLToPath(new URL(`../app/backend/${name}.py`, import.meta.url)))], { encoding: 'utf8' }));
const numbers = (text, pattern) => (text.match(pattern) ?? assert.fail(`agent.py no longer says: ${pattern}`)).slice(1).map(Number);
const turn = words => ({ 'yaw=0': 0, 'yaw=Math.PI': Math.PI, 'yaw=Math.PI/2': Math.PI / 2, 'yaw=-Math.PI/2': -Math.PI / 2 }[words] ?? assert.fail(`no such direction: ${words}`));

const [startX, startY, startZ, seconds, landZ] = numbers(told.CITY_START, /glides from x=(-?\d+), y=(\d+), z=(-?\d+) .*? after (\d+) seconds near z=(\d+)/);
const [cityLeft, mountainsLeft] = told.CITY_START.match(/with the city on the (left|right) and the mountains on the (left|right)/).slice(1).map(word => word === 'left');
const [otherHigh, otherSeconds, otherLands, otherNear, flyFrom, flyTo, flyLow, flyHigh] = numbers(told.FLIES, /in the air, (\d+) units up, .*? for (\d+) seconds and land about (\d+) units ahead: .*? near side (\d+) units .*? is (\d+) to (\d+) ahead and (\d+) to (\d+) above/);
const [smallNear, smallFar] = numbers(told.FIRST_SIGHT, /Small things .*? are (\d+) to (\d+) units ahead/);
const [around, radius] = numbers(told.FIRST_SIGHT, /goes around a point (\d+) units ahead in a circle with a radius of (\d+)/);
const [skyNear, skyFar, skyLow, skyHigh] = numbers(told.FIRST_SIGHT, /What flies on its own .*? is (\d+) to (\d+) units ahead and (\d+) to (\d+) above the ground/);
const [oneAhead, oneAside] = numbers(told.FIRST_SIGHT, /put one (\d+) units ahead and (\d+) to the side/);
const vehicle = told.FIRST_SIGHT.match(/`spawnV\('(\w+)',x,z,ry\)`\. With `ry` = `yaw` \+ `Math\.PI\/2`/)[1];
const [aside] = numbers(told.FIRST_SIGHT, /nothing reaches farther than ([\d.]+) times its distance ahead/);
const parts = { 'a third': 1 / 3, 'a quarter': 1 / 4, half: 1 / 2 };
const [, part, bigAside] = told.FIRST_SIGHT.match(/Big things .*? are one and a half times as far ahead as they are long, or twice as far as they are high, .*? by (a third|a quarter|half) of that distance but at most (\d+) units, and turn their long side/);
const [bigLong, giantLong] = numbers(told.FIRST_SIGHT, /at least (\d+) units when it is "big" and at least (\d+) when it is "giant"/);
const [chaserHigh, chaserStarts, chaserAside, chaserSpeed, walks, runs, zombieAhead, zombieAside] = numbers(told.FIRST_SIGHT, /What chases the player is at most (\d+) units high, starts (\d+) units ahead and (\d+) to one side, and moves (\d+) units a second \(the player walks (\d+) and runs (\d+)\).*? twice its height ahead and half of that to one side, a zombie (\d+) ahead and (\d+) to one side/);
assert.ok(walks < chaserSpeed && chaserSpeed < runs / 2, 'what chases the player is faster than they walk and much slower than they run');
const [skyEnds, skyLeft, skyUp, skyAhead, planetBig, planetFar] = numbers(told.FIRST_SIGHT.replace(/(\d),(\d{3})\b/g, '$1$2'), /the picture ends about (\d+) degrees above the horizon.*? in the direction \(([\d.]+),([\d.]+),(\d)\)\. A ball in the sky has a radius of \d+ to (\d+) and `fog:false`, and the loop keeps it (\d+) units from the player/);
const planet = [skyAhead, skyUp, skyLeft].map(part => planetFar * part / Math.hypot(skyLeft, skyUp, skyAhead)); // ahead, up and to the left, for a player who looks toward +z
const [behind, shake] = numbers(told.FIRST_SIGHT, /The camera follows (\d+) units behind the player.*? is at most ([\d.]+)\./);
const [margin] = numbers(told.FIRST_SIGHT, /the level ground reaches (\d+) units farther than the flat thing/);
const [mountainX, mountainZ, mountainLow, mountainHigh] = numbers(told.PLACES, /on the mountains: stand it at x=(-?\d+), z=(-?\d+), on a foundation, because the ground there rises from (\d+) to (\d+)/);
const [least60] = numbers(told.PLACES, /It is at least (\d+) high there/);
const [houseNear] = numbers(told.FIRST_SIGHT, /is (\d+) units ahead, or as far as it is wide, or twice as far as it is high, whichever is the most/);
const [flat] = numbers(told.FIRST_SIGHT, /Something flat .*? begins (\d+) units ahead/);
const [least] = numbers(told.FIRST_SIGHT, /one and a half times its length but at least (\d+) units/);
const [person, car, houseLow, houseHigh] = numbers(told.FIRST_SIGHT, /person is ([\d.]+) tall, a car ([\d.]+) long, most houses are (\d+) to (\d+) high/);
const [crowd, vanish] = numbers(told.FIRST_SIGHT, /only (\d+) more are made, and those more than (\d+) units/);
const [groundX1, groundX2, groundZ1, groundZ2, meadowHigh, beachHigh, desertHigh] = numbers(told.FIRST_SIGHT, /`if\(x>(-?\d+)&&x<(-?\d+)&&z>(\d+)&&z<(\d+)\)return ([\d.]+);` \(elsewhere with the height ([\d.]+) on the beach, ([\d.]+) in the desert\)/);
const [higher] = numbers(told.FIRST_SIGHT, /lies ([\d.]+) higher/);
const [harm, reach] = numbers(told.FIRST_SIGHT, /The minigun in the player's hand takes (\d+) health a second, so a single attacker has \d+ and each of several has \d+\. It reaches only (\d+) units/);
const [throwSpeed, throwFall] = numbers(told.FIRST_SIGHT, /starts in front of their chest and flies level, along `fwd\(\)`, with (\d+) units a second and a gravity of (\d+)\. A person in the middle of the picture is then hit between their hips and their chest.*? Along `flyFwd\(\)` it misses/);
const [thrownNear, thrownFar, launch, landsNear, landsFar] = numbers(told.FIRST_SIGHT, /A ramp from `mkRamp` throws a fast car (\d+) to (\d+) units far\. Set `ramps\[ramps\.length-1\]\.launch=(\d+)` right after it: then the car lands (\d+) to (\d+) units ahead/);
assert.match(told.FIRST_SIGHT, /a cone twice as long as the body and at its end as wide as it is long/);
const [flyBehind, flyAbove, rideBehind, rideAbove] = numbers(told.FIRST_SIGHT, /The camera stands (\d+) units behind a rider who flies and (\d+) above them, for other rides (\d+) and (\d+)\./);
const cameraLine = told.FIRST_SIGHT.match(/place of its own in the line `(if\(cv\)\{camD=)`: its `camD` is as long as the ride, its `camH` a third of that/)[1];
const [heartsTop, heartsLeft, heartsBig] = numbers(told.FIRST_SIGHT, /Five hearts stand in the top left corner \(`position:fixed;top:(\d+)px;left:(\d+)px;font-size:(\d+)px;color:#f35`\)/);
const [counterTop] = numbers(told.FIRST_SIGHT, /stands at the top in the middle \(`position:fixed;top:(\d+)px;left:50%;transform:translateX\(-50%\)`\)/);
const [ringsApart, ringsSpeed] = numbers(told.FIRST_SIGHT, /one second apart at its top speed \((\d+) units for `ms:(\d+)`\)/);
const side = /`rgt\(\)` points to the player's (LEFT|RIGHT)/.exec(told.FIRST_SIGHT)[1];
const ways = [...told.FIRST_SIGHT.matchAll(/`(yaw=0|-?Math\.PI(?:\/2)?)` (?:looks )?toward ([+-][xz])/g)].map(([, yaw, way]) => [turn(yaw.startsWith('yaw') ? yaw : `yaw=${yaw}`), way]);
assert.equal(ways.length, 4, 'four directions are named');
assert.deepEqual([otherSeconds, otherLands], [seconds, landZ], 'the general rule has the measured numbers of the city');

// Each place: where the player stands, where they look, and the free ground ahead.
const place = (name, line) => {
  const [, x, z, yaw] = line.match(/x=(-?\d+), z=(-?\d+) with `(yaw=[^`]+)`/), [x1, x2, z1, z2] = numbers(line, /ahead: .*?x from (-?\d+) to (-?\d+), z from (-?\d+) to (-?\d+)/);
  return { name, x: +x, z: +z, yaw: turn(yaw), free: [Math.min(x1, x2), Math.max(x1, x2), Math.min(z1, z2), Math.max(z1, z2)] };
};
const places = [...told.PLACES.matchAll(/^- The (.*?)(?: \(.*?\))?: start at .*$/gm)].map(([line, name]) => place(`the ${name}`, line));
assert.deepEqual(places.map(p => p.name), ['the meadow', 'the beach', 'the sea', 'the desert', 'the city']);
const [treeX, treeZ] = numbers(told.PLACES, /but for one tree at x=(-?\d+), z=(-?\d+)/);
const sea = places[2], [surface, deepest] = numbers(told.PLACES, /surface is at y=(-?[\d.]+), the ground up to (\d+) units lower/);
const [tall, tallX, tallZ] = numbers(told.PLACES, /taller than (\d+): stand it at x=(-?\d+), z=(-?\d+)/);
assert.equal(told.ON_FOOT, `  P.set(${places[0].x},getH(${places[0].x},${places[0].z})+1,${places[0].z});\n  yaw=Math.PI; pitch=-0.1;\n  isFlying=false;mode='walk';\n  V.set(0,0,0);\n`, 'the lines of the start on foot have the numbers of the meadow');
assert.equal(places[0].yaw, Math.PI);

const html = await readFile(game, 'utf8');
assert.equal(html.split(told.START).length, 2, 'the lines of the usual start stand in the game once');
assert.equal(html.split(cameraLine).length, 2, 'the line that places the camera behind a ride stands in the game once');
assert.equal(html.split('id="fight-flash"').length, 2, 'the game has the red flash');
const page = html => { const end = html.lastIndexOf('</script>'); return `${html.slice(0, end)}
window.game={scene,cam,P,V,getH,colBldg,startGame,spawnNPC,mkNPCMesh,npcs,bldgs,mkCar,charG,fwd,rgt,THREE,spawnV,nearestVehicle,mountVehicle,dismountVehicle,keys,terrain,sharks,sunDir,stand(x,z,turn){${told.ON_FOOT.replace(/-?\d+,getH\(.*?\)\+1,-?\d+/, 'x,getH(x,z)+1,z').replace('Math.PI', 'turn')};if(typeof hVel!=='undefined')hVel.set(0,0)},get yaw(){return yaw},set yaw(v){yaw=v},set pitch(v){pitch=v},flyFwd,WEAPONS,get weapon(){return currentWeapon},mkRamp,ramps};R.render=()=>{};
${html.slice(end)}`; };
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const tab = await browser.newPage({ viewport: { width: 724, height: 680 } });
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
      return { inside: low.z < 1 && Math.abs(low.y) < 1 && Math.abs(top.y) < 1 && Math.abs(left.x) < 1 && Math.abs(far.x) < 1, left: low.x < 0, pixels: Math.round((top.y - low.y) * innerHeight / 2) };
    };
    // Which part of a big thing is in the picture and not behind the player? Ahead and aside as the text says, its long side to the player, a third as high as long.
    window.partSeen = (long, far, aside, high = long / 3) => {
      const { P, cam, fwd, rgt, getH, charG, THREE } = game, ray = new THREE.Raycaster(), foot = P.clone().addScaledVector(fwd(), far).addScaledVector(rgt(), aside); let free = 0;
      cam.updateMatrixWorld(); charG.updateMatrixWorld(true); foot.y = Math.max(getH(foot.x, foot.z), -.8);
      for (let i = 0; i < 20; i++) for (let j = 0; j < 5; j++) {
        const at = foot.clone().addScaledVector(rgt(), long * ((i + .5) / 20 - .5)); at.y += high * (j + .5) / 5;
        const drawn = at.clone().project(cam); ray.set(cam.position, at.sub(cam.position).normalize());
        free += Math.abs(drawn.x) < 1 && Math.abs(drawn.y) < 1 && !ray.intersectObject(charG, true).length;
      }
      return free / 100;
    };
    // A ball in the sky: is all of it in the picture?
    window.ball = (far, up, left, radius) => { const { P, fwd, rgt } = game, at = P.clone().addScaledVector(fwd(), far).addScaledVector(rgt(), left); return seen(at.x, P.y + up - radius, at.z, 2 * radius, 2 * radius).inside; };
    // Where the picture ends above the horizon, in degrees, and how far the camera is behind the player.
    window.frame = () => { const { cam, P, THREE } = game; cam.updateMatrixWorld(); const up = new THREE.Vector3(0, 1, .5).unproject(cam).sub(cam.position).normalize(); return [Math.asin(up.y) * 180 / Math.PI, Math.hypot(cam.position.x - P.x, cam.position.z - P.z)]; };
    // How many things the graphics chip has to draw for this picture. A phone feels it above 2,000.
    window.drawn = () => {
      const { cam, scene, THREE } = game; cam.updateMatrixWorld(); scene.updateMatrixWorld();
      const view = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); let n = 0;
      scene.traverseVisible(o => { if ((o.isMesh || o.isPoints || o.isLine || o.isSprite) && (!o.frustumCulled || view.intersectsObject(o))) n++; });
      return n;
    };
  });
  let body = page(html);
  await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body }));
  await tab.goto('https://game.test/');
  await tab.waitForFunction(() => Boolean(window.game?.startGame));

  // Before the start, while everything still stands where it was built: is the ground free that the text calls free?
  const ground = await tab.evaluate(([areas, surface, deepest]) => {
    const { scene, getH, colBldg, THREE, sharks } = game, ray = new THREE.Raycaster(), box = new THREE.Box3(), all = [], swims = new Set();
    for (const shark of sharks) shark.mesh.traverse(o => swims.add(o)); // eight of them, somewhere else each time
    scene.updateMatrixWorld();
    scene.traverse(o => {
      if (!o.isMesh || !o.geometry || swims.has(o)) return;
      if (o.isInstancedMesh) { o.computeBoundingBox(); box.copy(o.boundingBox); } else { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.copy(o.geometry.boundingBox); }
      box.applyMatrix4(o.matrixWorld);
      if (box.max.x - box.min.x < 3000) all.push([o, box.clone()]); // the sea itself and the ground stand in nobody's way
    });
    return areas.map(([x0, x1, z0, z1, wet]) => {
      const near = all.filter(([, b]) => b.max.x > x0 && b.min.x < x1 && b.max.z > z0 && b.min.z < z1 && b.min.y < 90).map(([o]) => o), on = [], heights = [];
      for (let x = x0; x <= x1; x += 4) for (let z = z0; z <= z1; z += 4) {
        const h = getH(x, z); heights.push(h);
        ray.set(new THREE.Vector3(x, h + 45, z), new THREE.Vector3(0, -1, 0)); ray.far = 43.5; // whatever is higher than a person's hip and lower than 45
        if ((wet ? h > surface || h < surface - deepest : h < surface) || colBldg(x, z, 1) || ray.intersectObjects(near, false).length) on.push([x, z]);
      }
      return { on, rise: +(Math.max(...heights) - Math.min(...heights)).toFixed(1) };
    });
  }, [places.map(p => [...p.free, p === sea]), surface, deepest]);
  const isTree = ([x, z]) => Math.hypot(x - treeX, z - treeZ) < 5;
  assert.ok(ground[0].on.some(isTree), 'the one tree on the meadow is where the text says');
  ground[0].on = ground[0].on.filter(at => !isTree(at));
  places.forEach(({ name }, i) => {
    console.log(`${name}: ${ground[i].on.length ? `NOT free at ${JSON.stringify(ground[i].on.slice(0, 5))}` : 'free'}, rises by ${ground[i].rise}`);
    assert.deepEqual(ground[i].on, [], `${name}: the ground is as free, and as dry or wet, as the text says`);
  });

  const [highest, most, houses] = numbers(await readFile(new URL('../app/backend/agent.py', import.meta.url), 'utf8'), /roofs in the city stand at up to (\d+), most below (\d+), the houses on the mountain at up to (\d+)/);
  const roofs = await tab.evaluate(() => [true, false].map(inside => game.bldgs.filter(b => (Math.abs(b.minX) < 750 && Math.abs(b.minZ) < 750) === inside && b.h < 900).map(b => b.h).sort((a, b) => a - b)));
  assert.ok(Math.abs(roofs[0].at(-1) - highest) < 2 && Math.abs(roofs[1].at(-1) - houses) < 2 && roofs[0][Math.floor(roofs[0].length * .85)] < most, `the roofs are as high as the text says (${roofs.map(r => r.at(-1))})`);

  const rock = await tab.evaluate(([x, z]) => { const h = []; for (let i = -15; i <= 15; i += 5) for (let j = -15; j <= 15; j += 5) h.push(game.getH(x + i, z + j)); return [Math.min(...h), Math.max(...h)]; }, [mountainX, mountainZ]);
  assert.ok(Math.abs(rock[0] - mountainLow) < 2 && Math.abs(rock[1] - mountainHigh) < 2, `the ground on the mountain rises as the text says (${rock})`);
  assert.ok(told.OTHER_PLACE.includes(`\`P.set(${startX},${startY},${startZ})\`, \`yaw=Math.PI\`, \`isFlying=true\` and \`V.set(0,8,60)\``), 'the start to put back is the usual one');
  await tab.evaluate(() => { play(2); game.startGame(); });
  const where = () => tab.evaluate(() => ({ x: game.P.x, y: game.P.y, z: game.P.z, high: game.P.y - game.getH(game.P.x, game.P.z) }));
  // Companions of 2, 14 and 30 units, where the text puts them.
  await tab.evaluate(([least, side]) => {
    window.friends = sizes => sizes.filter(long => {
      const ahead = Math.max(least, 1.5 * long), at = game.P.clone().addScaledVector(game.fwd(), ahead).addScaledVector(game.rgt(), ahead / 2), s = seen(at.x, at.y, at.z, long / 2);
      return !(s.inside && s.left === (side === 'LEFT'));
    });
  }, [least, side]);

  const start = await where();
  assert.ok(Math.hypot(start.x - startX, start.y - startY, start.z - startZ) < 5 && Math.abs(start.high - otherHigh) < 10, 'the start is where the text says, and as high');
  const views = [];
  let landed, usual;
  for (let second = 1; second <= 30 && !landed; second++) {
    views.push({ second, ...await tab.evaluate(([flyX, flyUp, flyZ, tallX, tallZ, planet, planetBig, mountainX, mountainZ, mountainHigh, least60]) => {
      play(60);
      const { P, getH } = game, x = P.x + 20, z = P.z + 60;
      return { high: P.y - getH(P.x, P.z), whale: seen(flyX, getH(flyX, flyZ) + flyUp - 15, flyZ, 30), giant: seen(tallX, getH(tallX, tallZ), tallZ, 100, 40), friends: friends([2, 14, 30]),
        moon: ball(...planet, planetBig), top: frame()[0], sun: game.sunDir.dot(game.fwd()), mountain: seen(mountainX, mountainHigh, mountainZ, 30, 30), smallTall: seen(tallX, getH(tallX, tallZ), tallZ, least60, least60 / 3), person: seen(x, getH(x, z), z, 1.9), city: seen(P.x + 500, 0, P.z + 300, 30).left, mountains: seen(P.x - 500, 0, P.z + 300, 30).left };
    }, [startX + 20, (flyLow + flyHigh) / 2, startZ + (flyFrom + flyTo) / 2, tallX, tallZ, planet, planetBig, mountainX, mountainZ, mountainHigh, least60]) });
    if (second === 3) usual = await tab.evaluate(() => drawn());
    if (views.at(-1).high < 3) landed = { ...await where(), second };
  }
  console.log(`in the air: ${views.map(v => `${v.second} s ${v.whale.inside ? v.whale.pixels + ' px' : 'NOT in view'}`).join(', ')}; a person on the ground ${views.map(v => v.person.inside ? v.person.pixels : '-').join(' ')} px; a giant of the city in view ${views.filter(v => v.giant.inside).length} of ${views.length} s; ${usual} things to draw`);
  assert.ok(landed, 'the player lands within half a minute');
  assert.ok(Math.abs(landed.second - seconds) <= 2 && Math.abs(landed.z - landZ) <= 20, 'the landing is when and where the text says');
  assert.ok(otherNear > landed.z - startZ && otherNear < landed.z - startZ + 60, 'what stands on the ground is just beyond the landing');
  assert.ok(views.filter(v => v.whale.inside).length >= views.length - 3, 'what flies at the recommended place is in view nearly all the time');
  console.log(`in the air: the picture ends ${views.map(v => v.top.toFixed(0)).join(' ')} degrees above the horizon; something on the mountain ${views.map(v => v.mountain.inside ? v.mountain.pixels : '-').join(' ')} px, ${least60} high in the city ${views.map(v => v.smallTall.inside ? v.smallTall.pixels : '-').join(' ')} px`);
  assert.ok(views.slice(1).every(v => v.moon && v.top > skyEnds && v.top < skyEnds + 6 && v.sun < 0), 'a planet hangs in the picture all the way, the picture ends where the text says, and the sun is behind the player');
  assert.ok(views.slice(2, 9).every(v => v.mountain.inside && v.mountain.pixels > 25) && views.slice(2).every(v => v.smallTall.inside && v.smallTall.pixels > 25), 'what stands on the mountain or in the city is seen from the air');
  assert.ok(views.slice(2).every(v => v.giant.inside), 'something tall in the city is in view from the third second to the landing');
  const lost = views.slice(1).filter(v => v.friends.length); // in the first second the camera still flies here from the title picture
  assert.deepEqual(lost.map(v => [v.second, v.friends]), [], 'a companion of any size is in view from the second second on, on the side the text names');
  assert.ok(views.slice(1, 4).every(v => v.city === cityLeft && v.mountains === mountainsLeft), 'the city and the mountains are on the sides that the text names');
  assert.ok(views.every(v => !v.person.inside || v.person.pixels < 15) && views.slice(0, 6).every(v => !v.person.inside || v.person.pixels < 10), 'a person is too small to notice from up there');

  for (const { name, x, z, yaw, free } of places) {
    const r = await tab.evaluate(([x, z, yaw, free, small, houseNear, sky, one, around, radius, aside, bigs, planet, planetBig, chaser]) => {
      const { P, getH, fwd, rgt } = game; game.stand(x, z, yaw);
      const ahead = (far, aside = 0) => { const at = new game.THREE.Vector3(x, 0, z).addScaledVector(fwd(), far).addScaledVector(rgt(), aside); return [at.x, getH(at.x, at.z), at.z]; };
      const inside = ([x, , z]) => x >= free[0] && x <= free[1] && z >= free[2] && z <= free[3];
      const gap = Math.hypot(...[0, 1].map(i => Math.max(free[2 * i] - [x, z][i], [x, z][i] - free[2 * i + 1], 0))), house = Math.max(houseNear, gap), out = { small: [], house: 0, castle: 0, sky: 0, friends: 0, circle: 0, beside: 0, planet: 0, chaser: 0, big: [] };
      const edge = ([a, b, c]) => Math.abs(new game.THREE.Vector3(a, b + 1, c).project(game.cam).x);
      for (let s = 1; s <= 14; s++) {
        play(60); if (s < 3) continue; // the camera flies here from the title picture
        out.small.push(...small.flatMap(far => [-aside, aside].map(part => { const [a, b, c] = ahead(far, far * part), v = seen(a, b, c, 1.7); return v.inside ? v.pixels : 0; })));
        out.house += seen(...ahead(house), 15, 15).inside; out.castle += seen(...ahead(70), 35, 70).inside; out.friends += !friends([2, 14]).length;
        out.beside += edge(ahead(small[0], small[0] / 2 - .3)) > edge(ahead(0, .45)); // half a player wide; nearer than that, the player covers it
        out.circle += [0, 1, 2, 3, 4, 5, 6, 7].every(i => { const [a, b, c] = ahead(around + radius * Math.cos(i * Math.PI / 4), radius * Math.sin(i * Math.PI / 4)); return seen(a, b, c, 1.7, 4).inside; });
        out.big.push(...bigs.map(([long, far, right]) => partSeen(long, far, right))); out.planet += ball(...planet, planetBig); out.frame = frame();
        out.chasers = chaser.map(([wide, high, far, right]) => partSeen(wide, far, right, high));
        out.chaser += chaser.every(([wide, high, far, right]) => partSeen(wide, far, right, high) > .7);
        out.sky += sky.every(([far, up]) => { const [a, b, c] = ahead(far); return seen(a, b + up - 15, c, 30, 60).inside; });
      }
      Object.assign(out, { small: Math.min(...out.small), big: Math.min(...out.big), gap, onFree: inside(ahead(house)), moved: Math.hypot(P.x - x, P.z - z), high: P.y - getH(P.x, P.z), blocked: !!game.colBldg(x, z, 1), ground: getH(x, z), drawn: drawn() });
      // One of the things the game has already: in view, near enough for E, and it drives off the way the player looks.
      const [a, , c] = ahead(...one.at); game.spawnV(one.type, a, c, yaw + Math.PI / 2); play(2);
      const thing = game.nearestVehicle(), shown = seen(a, thing?.mesh.position.y ?? 0, c, 1); out.one = [thing?.type, shown.inside];
      if (thing) { game.mountVehicle(thing); play(30); out.turned = Math.abs(game.yaw - yaw); game.keys.KeyW = true; play(120); game.keys.KeyW = false; out.drove = (P.x - a) * fwd().x + (P.z - c) * fwd().z; game.dismountVehicle(); }
      game.stand(x, z, yaw); play(30); game.keys.KeyW = true; play(300); game.keys.KeyW = false; out.walked = Math.hypot(P.x - x, P.z - z); play(60);
      game.stand(x, z, yaw); play(30); game.keys.KeyW = game.keys.ShiftLeft = true; play(60); const [ranX, ranZ] = [P.x, P.z]; play(60); game.keys.KeyW = game.keys.ShiftLeft = false; out.ran = Math.hypot(P.x - ranX, P.z - ranZ); play(60); // the first second is for getting up to speed
      return out;
    }, [x, z, yaw, free, [smallNear, 15, smallFar], houseNear, [[skyNear, skyLow], [skyNear, skyHigh], [skyFar, skyLow], [skyFar, skyHigh]], { type: name === 'the sea' ? 'boat' : vehicle, at: [oneAhead, oneAside] }, around, radius, aside,
      [bigLong, giantLong].map(long => [long, 1.5 * long, Math.min(1.5 * long * parts[part], +bigAside)]), planet, planetBig, [[.8, person, zombieAhead, zombieAside], [chaserHigh / 2, chaserHigh, 2 * chaserHigh, chaserHigh], [chaserHigh / 2, chaserHigh, chaserStarts, chaserAside]]]);
    console.log(`on foot at ${name}: a person ${smallNear} to ${smallFar} ahead is at least ${r.small} px tall, a house in view ${r.house} of 12 s, a castle ${r.castle}, whales ${r.sky}, companions ${r.friends}, a small circle ${r.circle}, the nearest person not covered ${r.beside}, a planet ${r.planet}, all of what chases them ${r.chaser} (${r.chasers}), ${Math.round(100 * r.big)}% of a ship; ${r.one} beside the player drives ${r.drove?.toFixed(0)} in 2 s; walks ${r.walked.toFixed(0)} in 5 s, runs ${r.ran.toFixed(0)} in 1 s; ${r.drawn} things to draw`);
    assert.ok(!r.blocked && r.moved < 3 && r.high < 3, `${name}: the player stands on free ground (moved ${r.moved.toFixed(1)}, ${r.high.toFixed(1)} above the ground)`);
    assert.ok(name === 'the sea' ? Math.abs(r.ground - surface) < 1 : r.ground > surface && r.walked > 25, `${name}: the player stands at the edge of the water there, and on firm, dry ground everywhere else`);
    assert.ok(name === 'the sea' || Math.abs(r.walked / 5 - walks) < 1 && Math.abs(r.ran - runs) < 3, `${name}: the player walks and runs as fast as the text says`);
    assert.ok(r.small > 15, `${name}: people and animals are in view on both sides, as far to the side as the text allows`);
    assert.deepEqual([r.house, r.castle, r.sky, r.friends, r.circle], [12, 12, 12, 12, 12], `${name}: a house, a castle, whales, companions and something small that goes in a circle are in view`);
    assert.equal(r.beside, 12, `${name}: the player does not cover something small at the nearest distance`);
    assert.ok(r.frame[0] > skyEnds && r.frame[0] < skyEnds + 10 && Math.abs(r.frame[1] - behind) < .6 && shake < behind / 4, `${name}: the picture ends, and the camera stands, where the text says (${r.frame})`);
    assert.deepEqual([r.planet, r.chaser], [12, 12], `${name}: a planet, and what chases the player, at the start and when it stops, are in view and not behind them`);
    assert.ok(r.big > .6, `${name}: most of a big thing is seen beside the player`);
    assert.ok(r.one[1] && r.turned < .1 && r.drove > 5, `${name}: a vehicle where the text puts it is in view, E works at once, and it drives straight ahead`);
    assert.ok(r.onFree && r.gap < 40, `${name}: the free ground begins near the player and where a house may stand`);
    assert.ok(r.drawn < 1.3 * usual, `${name}: the picture is about as light as the usual start`);
  }

  const facts = await tab.evaluate(([vanish, meadow]) => {
    const size = o => new game.THREE.Box3().setFromObject(o).getSize(new game.THREE.Vector3()), old = game.yaw;
    const ways = [0, Math.PI, Math.PI / 2, -Math.PI / 2].map(yaw => { game.yaw = yaw; const f = game.fwd(); return [yaw, Math.abs(f.x) > Math.abs(f.z) ? (f.x > 0 ? '+x' : '-x') : (f.z > 0 ? '+z' : '-z')]; });
    game.yaw = old;
    const stay = away => { game.npcs.length = 0; for (let i = 0; i < 5; i++) game.spawnNPC('festivalGoer', game.P.x + away, game.P.z, 0); const made = game.npcs.slice(); play(1); return made.filter(n => game.npcs.includes(n)).length; };
    const houses = game.bldgs.map(b => b.h ?? b.height).filter(Boolean), car = size(game.mkCar());
    // Do people walk away? Ten of them, 15 units ahead of a player on the meadow.
    game.stand(meadow.x, meadow.z, meadow.yaw); play(30); game.npcs.length = 0; for (let i = 0; i < 10; i++) game.spawnNPC('pedestrian', meadow.x - 5 + i, meadow.z + 15, 0);
    const people = game.npcs.slice(), left = () => people.filter(n => Math.hypot(n.x - meadow.x, n.z - meadow.z - 15) > 12).length; play(900);
    return { ways, near: stay(vanish - 20), far: stay(vanish + 20), houses, car: Math.max(car.x, car.z), person: size(game.charG).y, own: size(game.mkNPCMesh(3, false)).y, walkedAway: left() };
  }, [vanish, places[0]]);
  const usualHouses = facts.houses.filter(h => h >= houseLow && h <= houseHigh).length / facts.houses.length;
  console.log(JSON.stringify({ ...facts, houses: `${facts.houses.length}, ${Math.round(100 * usualHouses)}% from ${houseLow} to ${houseHigh}` }));
  for (const [yaw, way] of ways) assert.ok(facts.ways.some(([y, w]) => y === yaw && w === way), `yaw ${yaw} looks toward ${way}`);
  assert.deepEqual([facts.near, facts.far], [5, 0], `people from spawnNPC vanish beyond ${vanish} units`);
  assert.ok(facts.walkedAway > 5, 'people from spawnNPC walk away');
  assert.ok(facts.own > 1.5 && facts.own < 2, 'mkNPCMesh makes a person');
  assert.ok(usualHouses > .7, 'most houses are as high as the text says');
  assert.ok(Math.abs(facts.car - car) < .2 && Math.abs(facts.person - person) < .2, 'a car and a person are as big as the text says');

  // Something thrown from the chest: how high above the ground does it pass where a person in the middle of the picture stands, 8 to 40 units ahead?
  const thrown = await tab.evaluate(([{ x, z, yaw }, speed, fall]) => {
    const { P, fwd, flyFwd, getH } = game, high = { fwd: [], flyFwd: [] };
    for (const pitch of [-.2, 0, .2]) {
      game.stand(x, z, yaw); play(1); game.pitch = pitch; play(90);
      for (const [name, way] of [['fwd', fwd()], ['flyFwd', flyFwd()]]) high[name].push(...[8, 15, 25, 40].map(far => {
        const s = far / speed / way.dot(fwd());
        return +(P.y + 1.4 + way.y * speed * s - fall * s * s / 2 - getH(P.x + fwd().x * far, P.z + fwd().z * far)).toFixed(1);
      }));
    }
    return high;
  }, [places[0], throwSpeed, throwFall]);
  // Fire out of the mouth of something 28 units long and a sixth as thick that the player rides: how much of the cone does the body not hide?
  const fire = await tab.evaluate(([{ x, z, yaw }, body]) => {
    const { P, cam, fwd, THREE } = game, shares = { wide: [], thin: [] };
    game.stand(x, z, yaw); game.spawnV('helicopter', x, z, yaw + Math.PI / 2); play(2); game.mountVehicle(game.nearestVehicle());
    for (const ticks of [60, 300]) {
      play(ticks); cam.updateMatrixWorld();
      const way = fwd(), side = new THREE.Vector3(-way.z, 0, way.x), up = new THREE.Vector3(0, 1, 0), hides = (from, to) => {
        for (let i = 0; i <= 60; i++) { // a point of the body's middle line, and how far the line of sight passes from it
          const at = P.clone().addScaledVector(way, body * (i / 60 - .5)), line = to.clone().sub(from), part = at.clone().sub(from).dot(line) / line.lengthSq();
          if (part > 0 && part < 1 && from.clone().addScaledVector(line, part).distanceTo(at) < body / 12) return true;
        }
        return false;
      };
      for (const [name, wide] of [['wide', 1], ['thin', 1 / 6]]) {
        let shown = 0, all = 0;
        for (let far = .1; far <= 1; far += .1) for (let turn = 0; turn < 12; turn++) {
          const long = 2 * body, round = wide * long / 2 * far, at = P.clone().addScaledVector(way, body / 2 + long * far).addScaledVector(side, round * Math.cos(turn * Math.PI / 6)).addScaledVector(up, round * Math.sin(turn * Math.PI / 6));
          const spot = at.clone().project(cam); all++; if (Math.abs(spot.x) < 1 && Math.abs(spot.y) < 1 && !hides(cam.position, at)) shown++;
        }
        shares[name].push(Math.round(100 * shown / all));
      }
    }
    game.dismountVehicle(); return shares;
  }, [places[0], 28]);
  // A car at full speed on a ramp: how high does it get, and how far from the top of the ramp does it land? As the game builds the ramp, and with the throw that the text sets.
  const jumps = await tab.evaluate(([{ x, z, yaw }, sizes, launch]) => sizes.flatMap(size => [false, true].map(own => {
    const { P, fwd, getH, ramps } = game;
    game.stand(x, z, yaw); game.spawnV('car', x, z, yaw + Math.PI / 2); play(2); const car = game.nearestVehicle(); game.mountVehicle(car);
    const ramp = game.mkRamp(x + fwd().x * (20 + 3 * size), z + fwd().z * (20 + 3 * size), yaw, size); if (own) ramps[ramps.length - 1].launch = launch;
    let high = 0, far = 0; game.keys.KeyW = true; car.speed = car.def.ms;
    for (let ticks = 0; ticks < 1500 && !far; ticks++) { play(1); const on = Math.hypot(P.x - x, P.z - z) - 20 - 6 * size; high = Math.max(high, P.y - getH(P.x, P.z)); if (on > 2 * size && P.y - getH(P.x, P.z) < .3) far = on; }
    game.keys.KeyW = false; game.dismountVehicle(); car.mesh.position.set(9000, -900, 9000); ramps.pop(); game.scene.remove(ramp); return { size, own, high: Math.round(high), far: Math.round(far) };
  })), [places[0], [1, 2, 3], launch]);
  const gun = await tab.evaluate(() => [game.weapon, game.WEAPONS[game.weapon].range, game.WEAPONS[game.weapon].fireRate * game.WEAPONS[game.weapon].dmg]);
  // How far behind and above a rider does the camera stand, and how fast does a ride get that has the top speed of the text?
  const riding = await tab.evaluate(([{ x, z, yaw }, speed]) => {
    const { P, cam, keys } = game, sit = (type, ticks) => { game.stand(x, z, yaw); game.spawnV(type, x, z, yaw + Math.PI / 2); play(2); const ride = game.nearestVehicle(); if (ride.type !== type) throw Error(`sits on ${ride.type}`); game.mountVehicle(ride); play(ticks); return ride; };
    const rest = type => { const ride = sit(type, 1); for (let i = 0; i < 240; i++) { ride.speed = 0; play(1); } const far = [Math.hypot(cam.position.x - P.x, cam.position.z - P.z), cam.position.y - P.y]; game.dismountVehicle(); ride.mesh.position.set(9000, -900, 9000); return far.map(n => +n.toFixed(1)); };
    const air = rest('helicopter'), ground = rest('car'), ride = sit('helicopter', 1), usual = ride.def.ms; ride.def.ms = speed; keys.ShiftLeft = false;
    ride.speed = speed; play(30); const from = P.clone(); play(60); const second = +P.distanceTo(from).toFixed(0); ride.def.ms = usual; game.dismountVehicle(); ride.mesh.position.set(9000, -900, 9000);
    return { air, ground, second };
  }, [places[0], ringsSpeed]);
  console.log(`the camera stands ${riding.air.join(' behind and ')} above a rider who flies, ${riding.ground.join(' behind and ')} above a driver; a ride with ms:${ringsSpeed} flies ${riding.second} units in a second`);
  assert.ok(Math.abs(riding.air[0] - flyBehind) < 3 && Math.abs(riding.air[1] - flyAbove) < 1.5 && Math.abs(riding.ground[0] - rideBehind) < 1.5 && Math.abs(riding.ground[1] - rideAbove) < 1, 'the camera stands behind a rider where the text says');
  assert.ok(Math.abs(riding.second - ringsApart) < ringsApart / 4, 'a ride needs about a second from ring to ring');
  console.log(`something thrown is ${thrown.fwd.join(' ')} above the ground where it reaches a person, along flyFwd() ${thrown.flyFwd.join(' ')}; of a rider's wide fire ${fire.wide.join(' and ')}% is not hidden, of a thin one ${fire.thin.join(' and ')}%; the first gun is the ${gun[0]} and reaches ${gun[1]}`);
  console.log(`a fast car on a ramp of size 1, 2, 3: ${jumps.map(j => `${j.own ? 'with the throw of the text' : 'as built'} ${j.high} high and ${j.far} far`).join(', ')}`);
  assert.ok(Math.min(...thrown.fwd) > .8 && Math.max(...thrown.fwd) < 1.5, 'what a walking player throws level hits a person in the middle of the picture between the hips and the chest');
  assert.ok(Math.min(...thrown.flyFwd) < 0 && Math.max(...thrown.flyFwd) > person, 'along flyFwd() it goes into the ground or over their head');
  assert.ok(Math.min(...fire.wide) > 50 && Math.max(...fire.thin) < Math.min(...fire.wide) / 2, 'a wide fire is seen beside the body that makes it, a thin one is not');
  assert.ok(jumps.every(j => j.own ? j.far >= landsNear && j.far <= landsFar : j.far >= thrownNear && j.far <= thrownFar), 'a car lands behind a ramp where the text says');
  assert.deepEqual(gun, ['minigun', reach, harm], 'the first gun reaches as far and hits as hard as the text says');

  // A crowd that an edit makes while the game loads.
  await tab.reload();
  await tab.waitForFunction(() => Boolean(window.game?.startGame));
  const more = await tab.evaluate(([x, z]) => { const before = game.npcs.length; for (let i = 0; i < 60; i++) game.spawnNPC('festivalGoer', x + i % 9, z + 20, 0); return game.npcs.length - before; }, [places[0].x, places[0].z]);
  assert.equal(more, crowd, 'spawnNPC makes as many people as the text says');

  // Level ground from a new first line in getH: the player stands on it, and no grass comes through the field.
  const first = 'function getH(x,z){\n', levels = [[places[0], [groundX1, groundX2, groundZ1, groundZ2], meadowHigh], ...[[places[1], beachHigh], [places[3], desertHigh]].map(([p, high]) => {
    const ahead = [-Math.sin(p.yaw), -Math.cos(p.yaw)].map(Math.round), ends = i => [p.x, p.z][i] + ahead[i] * -7, far = i => [p.x, p.z][i] + ahead[i] * 90, wide = i => ahead[i] ? 0 : 30;
    return [p, [0, 1].flatMap(i => [Math.min(ends(i), far(i)) - wide(i), Math.max(ends(i), far(i)) + wide(i)]), high];
  })];
  const large = [-500, -400, 865, 1165]; // a track over all of the free meadow
  levels.push([places[0], large.map((at, i) => at + (i % 2 ? margin : -margin)), meadowHigh, large]);
  assert.equal(html.split(first).length, 2, 'the line that the text asks to add has its place once');
  // In the same page a ride 46 units long gets the place for the camera that the text gives it.
  const longRide = 46, own = html.replace(cameraLine, `${cameraLine}cv.type==='helicopter'?${longRide}:`).replace(/(;camH=)(cv\.def\.pt)/, `$1cv.type==='helicopter'?${longRide / 3}:$2`);
  assert.equal(own.length - html.length, 2 * "cv.type==='helicopter'?46:".length + `${longRide / 3}`.length - 2, 'the camera can be placed for one ride');
  body = page(own.replace(first, first + levels.toReversed().map(([, [a, b, c, d], high]) => `  if(x>${a}&&x<${b}&&z>${c}&&z<${d})return ${high};\n`).join('')));
  await tab.reload();
  await tab.waitForFunction(() => Boolean(window.game?.startGame));
  await tab.evaluate(() => { play(2); game.startGame(); play(60); });
  const long = await tab.evaluate(([{ x, z, yaw }, long, [top, left, big], counterTop]) => {
    const { P, cam, fwd, THREE } = game; game.stand(x, z, yaw); game.spawnV('helicopter', x, z, yaw + Math.PI / 2); play(2); const ride = game.nearestVehicle(); game.mountVehicle(ride);
    for (let i = 0; i < 300; i++) { ride.speed = 0; play(1); }
    cam.updateMatrixWorld(); const ends = [-.5, 0, .5].map(part => { const at = P.clone().addScaledVector(fwd(), long * part).project(cam); return at.z < 1 && Math.abs(at.x) < 1 && Math.abs(at.y) < 1; });
    game.dismountVehicle(); ride.mesh.position.set(9000, -900, 9000);
    const taken = [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return !e.children.length && e.textContent.trim() && r.width && s.visibility !== 'hidden' && +s.opacity > .05 && (r.left < left + 7 * big && r.top < top + 1.5 * big || r.right > innerWidth / 2 - 120 && r.left < innerWidth / 2 + 120 && r.top < counterTop + 1.5 * big); }).map(e => e.id || e.textContent.slice(0, 20));
    return { ends, taken };
  }, [places[0], longRide, [heartsTop, heartsLeft, heartsBig], counterTop]);
  console.log(`a ride ${longRide} long, with the camera as far behind as it is long: ${long.ends.every(Boolean) ? 'all of it' : 'NOT all of it'} is in the picture; in the corner of the hearts and in the middle above stands ${long.taken.join(', ') || 'nothing'}`);
  assert.deepEqual(long, { ends: [true, true, true], taken: [] }, 'a long ride is seen from its tail to its head, and the places of the hearts and of a counter are free');
  for (const [{ name, x, z, yaw }, patch, high, [a, b, c, d] = patch] of levels) {
    const r = await tab.evaluate(([x, z, yaw, a, b, c, d, high, higher, flat]) => {
      const { THREE, P, terrain, fwd } = game, ray = new THREE.Raycaster(), top = high + higher; let grass = -1e9; terrain.updateMatrixWorld();
      for (let i = a + 1; i < b; i += 4) for (let j = c + 1; j < d; j += 4) { ray.set(new THREE.Vector3(i, 200, j), new THREE.Vector3(0, -1, 0)); grass = Math.max(grass, ray.intersectObject(terrain, false)[0].point.y); }
      game.stand(x, z, yaw); play(180);
      const line = far => new THREE.Vector3(x + fwd().x * far, top, z + fwd().z * far).project(game.cam).y;
      return { stands: P.y - high, grass: grass - top, field: Math.round((line(flat + 80) - line(flat)) * innerHeight / 2) };
    }, [x, z, yaw, a, b, c, d, high, higher, flat]);
    console.log(`level ground at ${name}: the player stands ${r.stands.toFixed(2)} above it, the grass ends ${(-r.grass).toFixed(2)} under a field, which is ${r.field} px deep`);
    assert.ok(Math.abs(r.stands) < .05 && r.grass < 0, `${name}: the ground is level, for the player and in the picture`);
    assert.ok(r.field > 50, `${name}: a field is seen from its edge`);
  }
  console.log('The places, distances, directions and sizes that this check reads out of the text are true for this game.');
} finally {
  await browser.close();
}
