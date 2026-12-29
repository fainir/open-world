// Does a changed game start in front of the wish, wherever the model built it and whatever it said about the start?
// node qa/check-wish-start.mjs <Playwright entry> [game file]. Needs python3, no server, and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
// Boxes of many sizes are put where a wish may stand; the finder of app/backend/wish_start.py runs, three seconds are
// played, and then the box is looked for in the picture. The last part starts a saved game the way the server sends it.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [entry, game = 'index.html'] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const html = await readFile(game, 'utf8');
const [starts, stands, finder, sent, dragon] = JSON.parse(execFileSync(process.env.PYTHON ?? 'python3', ['-c', `
import importlib.util, json, re, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location('wish_start', sys.argv[1]); wish = importlib.util.module_from_spec(spec); spec.loader.exec_module(wish)
castle = "const castle=new THREE.Mesh(new THREE.BoxGeometry(70,40,50),new THREE.MeshLambertMaterial());castle.position.set(-450,getH(-450,1180)+20,1180);scene.add(castle);\\n"
game = sys.stdin.read(); end = game.rindex('</script>')
ours = Path(sys.argv[1]).parents[2]; dragon = (ours / 'index.html').read_text(encoding='utf-8')
edits = re.findall(r'<<<SEARCH\\n(.*?)\\n===\\n(.*?)\\n?>>>', (ours / 'app/worlds/dragon.txt').read_text(encoding='utf-8'), re.S); assert edits
for before, after in edits:
    assert dragon.count(before) == 1; dragon = dragon.replace(before, after)
print(json.dumps([{name: wish.start_lines(name) for name in ('air', *wish.PLACES)}, {name: stand for name, (_, _, stand) in wish.PLACES.items()}, [wish.FINDER.replace('__ONLY__', only) for only in ('false', 'true')], wish.looks_for_the_wish(wish.with_start(game[:end] + castle + game[end:], '')), wish.looks_for_the_wish(wish.with_start(dragon, ''))]))`,
  fileURLToPath(new URL('../app/backend/wish_start.py', import.meta.url))], { encoding: 'utf8', input: html, maxBuffer: 1e8 }));
const page = html => { const end = html.lastIndexOf('</script>'); return `${html.slice(0, end)}
window.game={scene,cam,P,V,getH,colBldg,_addBldg,startGame,THREE,keys,targets,stop(){V.set(0,0,0);if(typeof hVel!=='undefined')hVel.set(0,0)},get yaw(){return yaw},get isFlying(){return isFlying},find:{${Object.entries(starts).flatMap(([name, lines]) => [`${name}(){${lines}${finder[0]}}`, `${name}Chosen(){${lines}${finder[1]}}`])}}};
${html.slice(end)}`; };
assert.equal(html.split(starts.air).length, 2, 'the usual start stands in the game once');
const at = Object.fromEntries(Object.entries(starts).slice(1).map(([name, lines]) => [name, lines.match(/P\.set\((-?\d+),.*?,(-?\d+)\);/).slice(1).map(Number)]));
const turns = Object.fromEntries(Object.entries(starts).slice(1).map(([name, lines]) => [name, lines.match(/yaw=(-?)(Math\.PI)?(\/2)?(0)?;/).slice(1)]).map(([name, [minus, pi, half]]) => [name, (minus ? -1 : 1) * (pi ? Math.PI : 0) / (half ? 2 : 1)]));

// What stands there: [wide, high, deep, x, z, how high above the ground, how many parts], the start in the saved game
// ("Chosen": an answer chose this place later), where the player must be, the least share of the last thing that is in the
// picture, and how many pixels it is wide or high at least (the picture is 680 high).
const people = [[-466, 1000], [-456, 1012], [-438, 1004], [-430, 1018], [-470, 1030], [-444, 1034]].map(([x, z]) => [.6, 1.9, .5, x, z]);
const old = [70, 40, 50, -450, 1180, 0, 40], away = ({ z, flies }) => !flies && z < at.meadow[1] - 20; // a castle of forty parts, far out
const cases = {
  'a castle far out on the meadow, no place named': [[[70, 40, 50, -450, 1180]], 'air', 'meadow', .95, 250],
  'the same castle, and the answer named the meadow': [[[70, 40, 50, -450, 1180]], 'meadow', 'meadow', .95, 250],
  'a castle where the text wants it': [[[70, 40, 50, -450, 957]], 'meadow', at.meadow, .95, 250],
  'a giant where the text wants it': [[[50, 100, 30, -383, 1077]], 'meadow', at.meadow, .8, 200],
  'a chest in the grass': [[[1, 1, 1, -430, 1100]], 'air', 'meadow', .95, 12],
  'six people': [people, 'air', 'meadow', .5, 30], // the camera of the older city stands a little farther back
  'a dinosaur on each side': [[[12, 14, 30, -490, 1100], [12, 14, 30, -410, 1100]], 'air', 'meadow', .9, 60],
  // From afar something flat is only a line, so the last number is how high it must look.
  'a football field where the text wants it': [[[60, .4, 120, -450, 925]], 'meadow', at.meadow, .4, 400, 100],
  'a race track with a gate where the text wants it': [[[132, .3, 110, -440, 922], [30, 11.7, 1, -470, 872]], 'meadow', at.meadow, .1, 250, 40],
  'a football field far out on the meadow': [[[60, .4, 120, -590, 1290]], 'air', 'meadow', .6, 300, 40],
  'a pool in the desert': [[[24, .5, 12, 300, -1000]], 'desert', 'desert', .8, 150, 30],
  'a football field beside the strip': [[[120, .4, 60, -625, 915]], 'air', 'meadow', .4, 550, 40], // wider than the picture, and nobody starts on the field itself
  'something to the side of the picture': [[[10, 10, 10, -395, 905]], 'meadow', 'meadow', .95, 60],
  'something behind the start': [[[10, 10, 10, -450, 815]], 'meadow', 'meadow', .95, 60], // the picture never turns around: the player steps back
  // The model does not always keep to the strip that its rules name.
  'the first castle of a visitor, 100 units beside the strip': [[[80, 28, 80, -300, 1050]], 'meadow', 'meadow', .95, 250],
  'a castle at the western end of the meadow': [[[70, 40, 50, -640, 1000]], 'meadow', 'meadow', .95, 250],
  "a house with one of the city's own trees before it": [[[10, 12, 9, -540, 960]], 'meadow', ({ x, z, flies }) => !flies && !(z > 893 && z < 928 && Math.abs(x + 521) < 9), .95, 60],
  'a dog near the houses': [[[1, 1.2, 2.5, -300, 830]], 'meadow', 'meadow', .95, 12],
  'a pyramid far west in the desert': [[[60, 40, 60, -620, -1000]], 'desert', 'desert', .95, 200],
  'a camel far east in the desert': [[[3, 4, 6, 520, -1000]], 'desert', 'desert', .95, 40],
  'a house far down the beach': [[[15, 10, 15, 805, -380]], 'beach', 'beach', .95, 80],
  'a ship far down the coast': [[[15, 25, 60, 1000, -300]], 'sea', 'sea', .95, 80],
  'a ship on the sea': [[[15, 25, 60, 1050, -600]], 'air', 'sea', .95, 100],
  'a small boat close ahead of the start': [[[6, 3, 3, 874, -620]], 'sea', ({ x, z, flies }) => !flies && x === 860 && z !== -620, .95, 60], // one step aside, or the player hides it
  'a house on the beach': [[[15, 10, 15, 800, -650]], 'air', 'beach', .95, 80],
  'a pyramid in the desert': [[[60, 40, 60, -280, -960]], 'air', 'desert', .95, 200],
  'a house in the empty block': [[[15, 12, 15, -471, 75]], 'air', 'city', .95, 80],
  'a crate that the city itself put into the empty block': [[[1, 1, 1, -471, 75, 0, 1, 'crate']], 'air', 'air', 0, 0], // it puts 25 to 41 down at random
  'such a crate, put on the meadow by a wish': [[[1, 1, 1, -430, 1100, 0, 1, 'crate']], 'air', 'meadow', .95, 12],
  'the answer named the meadow and built on the beach': [[[15, 10, 15, 800, -650]], 'meadow', 'beach', .95, 80],
  'a castle on the meadow and the answer named the sea, where a boat lies': [[[70, 40, 50, -450, 1180], [4, 3, 10, 890, -610]], 'sea', at.sea, 0, 0],
  'a tower in the city': [[[20, 80, 20, -730, 520]], 'air', 'air', 0, 0],
  'an airship high above the meadow': [[[80, 12, 30, -450, 1000, 200]], 'air', 'air', 0, 0],
  'an old castle far out, and a new dragon where the text wants it': [[old, [20, 10, 18, -440, 890]], 'meadow', at.meadow, .8, 200],
  'an old castle far out, and a new chest where the text wants it': [[old, [1, 1, 1, -444, 882]], 'meadow', at.meadow, .95, 12],
  'an old castle far out, and a new one beside it': [[old, [40, 40, 40, -380, 1180, 0, 20]], 'meadow', 'meadow', .8, 100],
  'an old castle on the meadow, and the beach was chosen later': [[old], 'beachChosen', at.beach, 0, 0],
  'an old castle on the meadow, and the air was chosen later for a tower': [[old, [20, 80, 20, -730, 520]], 'airChosen', 'air', 0, 0],
  'a ship on the sea, chosen later, with an old castle on the meadow': [[old, [15, 25, 60, 1050, -600]], 'seaChosen', 'sea', .95, 100],
  'a house close to the start and far to the side': [[[14, 10, 14, -400, 885]], 'air', 'meadow', .95, 100],
  'a castle built over the start': [[[70, 30, 70, -450, 880, 0, 1, 'solid']], 'meadow', away, .5, 300],
  'a castle on the mountain': [[[40, 30, 40, -890, 450]], 'air', 'air', 0, 0],
  // An independent reader of the finder built these.
  'an old castle on the sand, and a ship chosen later': [[[70, 40, 50, 800, -640, 0, 40], [12, 12, 5, 890, -620]], 'seaChosen', ({ x, z, flies }) => !flies && (x === 860 || z > -613 || z < -667), .8, 60],
  'an old castle on the sand, and a ship far down the coast chosen later': [[[70, 40, 50, 800, -380, 0, 40], [15, 25, 60, 1000, -300]], 'seaChosen', ({ z, flies }) => !flies && (z > -350 || z < -410), .8, 60],
  'a robot in the desert, with six rocks around it': [[...[[-236, -842], [-27, -1083], [-31, -957], [-19, -1084], [-282, -802], [-117, -852]].map(([x, z]) => [5, 4, 5, x, z, 0, 1]), [6, 10, 18, -190, -969]], 'desert', at.desert, .95, 200],
  'a castle and three balloons, no place named': [[...[[-640, 1100], [-280, 850], [-300, 1400]].map(([x, z]) => [14, 18, 14, x, z, 80, 1]), [70, 40, 50, -450, 957]], 'air', 'meadow', .8, 250],
  'a sail close beside the start of the sea': [[[3, 12, 10, 877.5, -600]], 'sea', ({ x, z, flies }) => !flies && x >= 840 && Math.abs(z + 620) <= 16, .8, 90],
  'balloons over the whole land': [Array.from({ length: 24 }, (_, k) => [8, 10, 8, 900 * Math.cos(k * Math.PI / 12), 900 * Math.sin(k * Math.PI / 12), 35]), 'air', 'air', 0, 0],
  'forty cactuses over the whole desert': [Array.from({ length: 40 }, (_, k) => [1.5, 5, 1.5, -720 + k * 97 % 1440, -1280 + k * 61 % 490]), 'desert', at.desert, 0, 0],
  'nothing, no place named': [[], 'air', 'air', 0, 0],
  ...Object.fromEntries(Object.keys(at).map(name => [`nothing, and the answer named ${name}`, [[], name, at[name], 0, 0]])),
};
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const troubles = [];
const open = async (body, width, height) => {
  const tab = await browser.newPage({ viewport: { width, height } });
  tab.on('console', m => m.text().includes('The start stays where it was') && troubles.push(m.text()));
  tab.on('pageerror', e => !/ointer/.test(e) && troubles.push(String(e)));
  await tab.addInitScript(() => {
    let time = 0, waiting = [];
    performance.now = () => time;
    window.requestAnimationFrame = next => waiting.push(next);
    window.play = pictures => { while (pictures--) { time += 1000 / 60; const now = waiting; waiting = []; now.forEach(next => next(time)); } };
    // Which share of these boxes is in the picture, and how many pixels does the largest one measure?
    window.look = boxes => {
      const { cam, THREE } = game; cam.updateMatrixWorld(); let shown = 0, all = 0, pixels = 0, high = 0;
      for (const { min, max } of boxes) {
        const seen = new THREE.Box2();
        for (let i = 0; i < 2197; i++) { // 13 points along each side: with fewer, most of a wide field lies between two of them
          const p = new THREE.Vector3(...[[i % 13, 'x'], [Math.floor(i / 13) % 13, 'y'], [Math.floor(i / 169), 'z']].map(([n, way]) => min[way] + (max[way] - min[way]) * n / 12)).project(cam);
          all++; if (p.z < 1 && Math.abs(p.x) < 1 && Math.abs(p.y) < 1) { shown++; seen.expandByPoint(new THREE.Vector2(p.x * innerWidth / 2, p.y * innerHeight / 2)); }
        }
        if (!seen.isEmpty()) { pixels = Math.max(pixels, seen.max.x - seen.min.x, seen.max.y - seen.min.y); high = Math.max(high, seen.max.y - seen.min.y); }
      }
      const middle = boxes.reduce((whole, box) => whole.union(box), new THREE.Box3()).getCenter(new THREE.Vector3()).project(cam);
      return { shown: all ? shown / all : 0, pixels, high, beside: Math.abs(middle.x) };
    };
  });
  await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body: page(body) }));
  await tab.goto('https://game.test/');
  await tab.waitForFunction(() => Boolean(window.game?.startGame), null, { polling: 100 });
  return tab;
};
const place = ({ x, z, yaw, flies }) => flies ? 'air' : Object.keys(stands).find(name => { const [x0, x1, z0, z1] = stands[name]; return Math.abs(yaw - turns[name]) < .01 && x >= x0 && x <= x1 && z >= z0 && z <= z1; });
try {
  for (const [width, height] of [[724, 680], [844, 390]]) {
    const tab = await open(html, width, height);
    // The game sends people and cars to wherever the player is. They came for the last case, so they leave before the next one.
    await tab.evaluate(() => { play(2); const city = new Set(game.scene.children); game.startGame(); play(60); window.tidy = () => { for (const o of [...game.scene.children]) if (!city.has(o)) game.scene.remove(o); }; });
    let slowest = 0;
    for (const [name, [boxes, start, where, share, pixels, high = 0]] of Object.entries(cases)) {
      const r = await tab.evaluate(([boxes, start]) => {
        const { scene, P, THREE, getH, colBldg, _addBldg, keys, find, targets } = game; tidy();
        const made = boxes.map(([w, h, d, x, z, up = 0, parts = 1, solid]) => {
          const thing = new THREE.Group(), paint = new THREE.MeshLambertMaterial({ color: 0xcc3333 });
          for (let i = 0; i < parts; i++) { const box = new THREE.Mesh(new THREE.BoxGeometry(w / parts, h, d), paint); box.position.set(((i + .5) / parts - .5) * w, h / 2, 0); thing.add(box); }
          thing.position.set(x, Math.max(getH(x, z), -.8) + up, z); scene.add(thing);
          if (solid === 'crate') targets.push({ mesh: thing, hp: 50, r: .7, alive: true });
          thing.wall = solid === 'solid' && _addBldg({ minX: x - w / 2, maxX: x + w / 2, minZ: z - d / 2, maxZ: z + d / 2, h: getH(x, z) + h });
          return thing;
        });
        targets.push(null, {}, { mesh: {} }); // odd entries do no harm
        let took = 1e9; for (let i = 0; i < 3; i++) { const began = Date.now(); find[start](); took = Math.min(took, Date.now() - began); } // the best of three: other programs run too
        targets.splice(-3);
        const { x, z } = P, { yaw, isFlying: flies } = game, inside = !flies && colBldg(x, z, 1);
        play(180);
        const all = made.map(thing => new THREE.Box3().setFromObject(thing)), r = { x, z, yaw, flies, took, inside, ...look(all.slice(boxes.length > 1 && boxes[0].length === 7 ? -1 : 0)) };
        r.covers = all.some(b => !flies && P.x > b.min.x - 1 && P.x < b.max.x + 1 && P.z > b.min.z - 1 && P.z < b.max.z + 1);
        if (!flies) { keys.KeyW = true; play(90); keys.KeyW = false; r.walked = Math.hypot(P.x - x, P.z - z); } game.stop(); // on the shallow water the walk goes on by itself for seconds, into the next case
        made.forEach(thing => { scene.remove(thing); const n = targets.findIndex(crate => crate.mesh === thing); if (n >= 0) targets.splice(n, 1); if (thing.wall) { thing.wall.minX = thing.wall.maxX = thing.wall.minZ = thing.wall.maxZ = 9e4; } });
        return r;
      }, [boxes, start]);
      slowest = Math.max(slowest, r.took);
      console.log(`${width} x ${height}, ${name}: starts at ${place(r)} (${r.x.toFixed(0)} ${r.z.toFixed(0)}), ${Math.round(100 * r.shown)}% in the picture, ${Math.round(r.pixels)} px, ${Math.round(r.high)} px high, ${Math.round(100 * r.beside)}% beside the middle, ${r.took} ms${r.flies ? '' : `, walks ${r.walked.toFixed(1)}`}${troubles.length ? ` ${troubles}` : ''}`);
      if (typeof where === 'function') assert.ok(where(r), `${name}: the player stands before it, not in it`);
      else if (Array.isArray(where)) assert.deepEqual([r.x, r.z, r.flies], [...where, false], `${name}: the start of the place stays exactly`);
      else assert.equal(place(r), where, `${name}: the player stands where the wish is`);
      assert.ok(r.shown >= share, `${name}: it is in the picture`);
      assert.ok(r.pixels >= pixels * (height === 390 ? .5 : 1) && r.high >= high * (height === 390 ? .5 : 1), `${name}: it is large enough to notice`);
      assert.ok(!r.inside && !r.covers && (r.flies || r.walked > (r.x > 800 ? .5 : 3)), `${name}: the player stands free and can walk`); // in the water one wades
    }
    // Things that are not plain boxes: a wood in one InstancedMesh, one large shape, a broken shape, and one as large as the world.
    const odd = await tab.evaluate(() => {
      const { scene, THREE, getH, find, P } = game, out = {}, paint = new THREE.MeshLambertMaterial();
      const run = (name, thing, x, z) => { tidy(); thing.position.set(x, 0, z); scene.add(thing); find.air(); out[name] = [game.isFlying, Math.round(P.x), Math.round(P.z)]; play(180); out[name].push(look([new THREE.Box3().setFromObject(thing)]).shown); scene.remove(thing); };
      const wood = new THREE.InstancedMesh(new THREE.ConeGeometry(3, 12, 8), paint, 200);
      for (let i = 0; i < 200; i++) wood.setMatrixAt(i, new THREE.Matrix4().setPosition(-80 + i % 20 * 8, 8, -100 + Math.floor(i / 20) * 20));
      run('a wood', wood, -450, 1150);
      const knot = new THREE.Mesh(new THREE.TorusKnotGeometry(12, 4, 300, 24), paint); knot.geometry.translate(0, 20, 0); run('a large shape', knot, -450, 1200);
      const broken = new THREE.BufferGeometry(); broken.setAttribute('position', new THREE.BufferAttribute(new Float32Array(90).fill(NaN), 3)); broken.boundingSphere = new THREE.Sphere(); run('a broken shape', new THREE.Mesh(broken, paint), -450, 1000);
      run('a dome over everything', new THREE.Mesh(new THREE.SphereGeometry(2000, 12, 8), paint), -450, 1000);
      run('an empty group', new THREE.Group(), -450, 1000);
      return out;
    });
    console.log(JSON.stringify(odd));
    for (const name of ['a wood', 'a large shape']) assert.ok(!odd[name][0] && odd[name][3] > .5, `${name} is found`);
    for (const name of ['a broken shape', 'a dome over everything', 'an empty group']) assert.equal(odd[name][0], true, `${name} moves nobody`);
    assert.ok(slowest < 250, 'the finder is quick');
    await tab.close();
  }
  // A saved game as the server sends it, whose answer forgot to name a place.
  const tab = await open(sent, 724, 680);
  const real = await tab.evaluate(() => { play(2); game.startGame(); const { x, z } = game.P, flies = game.isFlying; play(180); return { x, z, flies, ...look([new game.THREE.Box3(new game.THREE.Vector3(-485, 2, 1155), new game.THREE.Vector3(-415, 42, 1205))]) }; });
  console.log(`a saved game with a castle: ${JSON.stringify(real)}`);
  assert.ok(!real.flies && real.shown > .95 && real.pixels > 250, 'the player stands in front of the castle');
  // Our own dragon world, once somebody has changed it: the dragon stands close beside the start and eight rings hang far behind it.
  // On a wide picture it is in view, so the start stays. (In a square window half of it is outside, and the player steps back.)
  for (const [width, height] of [[1280, 720], [844, 390]]) {
    const tab = await open(dragon, width, height);
    const start = await tab.evaluate(() => { play(2); game.startGame(); return [game.P.x, game.P.z, game.isFlying]; });
    console.log(`${width} x ${height}, our dragon world after a change: starts at ${start}`);
    assert.deepEqual(start, [...at.meadow, false], 'the start beside the dragon stays');
    await tab.close();
  }
  assert.deepEqual(troubles, [], 'no error');
  console.log('A changed game starts in front of the wish.');
} finally {
  await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); // now and then it never answers, although Chrome has gone
}
process.exit();
