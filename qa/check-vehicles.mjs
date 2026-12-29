// Does every vehicle of the list start where it works, wherever the player stands, and does a car keep its direction when somebody gets in again?
// node qa/check-vehicles.mjs <Playwright entry> [game file] [folder for pictures]. Needs no server and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
// LOOK=1 lists what is wrong and goes on; RAW=1 takes the file as it is, without what the server adds.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import vm from 'node:vm';

const [entry, game = 'index.html', pictures] = process.argv.slice(2);
const { chromium } = await import(pathToFileURL(entry).href);
const folder = await mkdtemp(join(tmpdir(), 'ow-vehicles-'));
execFileSync(process.env.PYTHON || 'python3', ['-c', `
import sys
from pathlib import Path
from app.backend.game_security import game_response
Path(sys.argv[1], 'world.html').write_bytes(Path(sys.argv[2]).read_bytes() if ${process.env.RAW ? 'True' : 'False'} else game_response(sys.argv[2]).body)
`, folder, game], { env: { ...process.env, PYTHONPATH: '.' } });

const PLACES = { 'a street': [-418, 75], 'the beach': [790, -500], 'the sea': [1000, -400], 'the foot of the mountain': [-700, 300], 'the town in the north': [0, 2690], 'the desert': [0, -1200], 'dry sand at the water': [815, 150], 'the coast in the far south': [820, -3000], 'the middle of the city': [10, 10] };
const html = await readFile(join(folder, 'world.html'), 'utf8'), end = html.lastIndexOf('</script>');
const body = `${html.slice(0, end)}
window.game={R,P,V,VDEFS,THREE,terrain,getH,isOnSnow,colBldg,colBldgY,startGame,spawnAndMount,mountVehicle,dismountVehicle,keys,hVel,get currentVeh(){return currentVeh},get isFlying(){return isFlying},get yaw(){return yaw},
  stand(x,z,turn=0){if(currentVeh)dismountVehicle();P.set(x,getH(x,z)+1,z);yaw=turn;pitch=-0.1;isFlying=false;mode='walk';V.set(0,0,0);if(typeof hVel!=='undefined')hVel.set(0,0);document.getElementById('tip').textContent=''}};
${html.slice(end)}`.replace(/hVel,get currentVeh/, html.includes('hVel=') ? 'hVel,get currentVeh' : 'get currentVeh');
// A saved world is an edited file, and it is repaired while it is sent. Every one must still be a program, and its ground a number everywhere.
if (!process.env.RAW) {
  const source = await readFile(game, 'utf8'), top = 'function getH(x,z){\n', mesh = '\nconst tG=new THREE.PlaneGeometry(', older = !source.includes('exactGroundH'), last = /\n  return lerp\(mt.*\n/.exec(source)[0], hill = '100*Math.max(0,1-Math.hypot(x+1250,z-50)/300)';
  const edits = {
    'a level field as a new first line': [[top, `${top}  if(x>-480&&x<-420&&z>855&&z<985)return 3.5;\n`]],
    ...older && { 'a hill declared in the first line': [[top, `${top}  const hill=${hill};\n`], [last, last.replace('return ', 'return hill+')]] },
    'a hill around a renamed getH': [[top, 'function baseH(x,z){\n'], [mesh, `\nfunction getH(x,z){return baseH(x,z)+${hill}}${mesh}`]],
    'a flat world': [[last, '\n  return 0;\n']],
    'a ground drawn from other points': [['PlaneGeometry(10000,10000,220,220)', 'PlaneGeometry(10000,10000,100,100)']],
    'a line of its own in the formula': [['  const cityB=1-', '  if(x<-3000)return 5;\n  const cityB=1-']],
    'another number in the drawn mountain': [['x<-CH-23?h:', 'x<-CH-33?h:']],
    'its own height for planes': [["P.y+10):null;", "P.y+40):null;"], ["roofAhead+8):null;", "roofAhead+30):null;"]],
    ...older && { 'our names used for something else': [["  // Spawn vehicle near player, avoid buildings\n", "  const roofAhead=1,drawnMountain=2;\n"]] },
  };
  const names = [];
  for (const [name, pairs] of Object.entries(edits)) { const known = pairs.filter(([before]) => source.split(before).length === 2); if (!known.length) continue;
    await writeFile(join(folder, `edit-${names.push(name) - 1}.html`), known.reduce((text, [before, after]) => text.replace(before, () => after), source)); }
  execFileSync(process.env.PYTHON || 'python3', ['-c', `
import sys
from pathlib import Path
from app.backend.game_security import game_response
for file in Path(sys.argv[1]).glob('edit-*.html'):
    file.write_bytes(game_response(str(file)).body)
`, folder], { env: { ...process.env, PYTHONPATH: '.' } });
  for (const [i, name] of names.entries()) {
    const sent = await readFile(join(folder, `edit-${i}.html`), 'utf8'), script = [...sent.matchAll(/<script type="module">([\s\S]*?)<\/script>/g)].map(m => m[1]).sort((p, q) => q.length - p.length)[0];
    await writeFile(join(folder, `edit-${i}.mjs`), script); execFileSync(process.execPath, ['--check', join(folder, `edit-${i}.mjs`)]);
    const lines = script.split('\n'), first = lines.findIndex(line => /^function (getH|baseH)\(x,z\)\{/.test(line)), end = lines.findIndex(line => line.startsWith(mesh.trim()) || line.startsWith('const tG='));
    const code = [...lines.filter(line => /^(const (lerp|smoothstep|hash2|CS)=|function (noise2|fbm)\()/.test(line)), ...lines.slice(first, end)].join('\n');
    const at = (x, z) => vm.runInNewContext(`${code}\ngetH(${x},${z})`, { Math, Map }), heights = [[-1250, 50], [-1010, 333], [-840, -20], [-450, 900], [0, 0], [-4999, 4999], [-5001, 0], [1000, 0]].map(([x, z]) => at(x, z));
    assert.ok(heights.every(Number.isFinite), `${name}: ${heights}`);
    if (name.startsWith('a level field')) assert.equal(heights[3], 3.5, name);
    if (name === 'a flat world') assert.ok(heights.every(high => high === 0), name);
    if (name.includes('hill')) { const twice = heights[0] - at(-1250, 351); assert.ok(twice > 0 && twice < 190, `${name}: the hill counts once, ${twice}`); }
  }
  console.log(`${names.length} edited games are still programs with a ground: ${names.join(', ')}`);
}
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const wrong = [];
try {
  const tab = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage(), errors = [];
  tab.on('pageerror', error => { if (!/pointer lock/i.test(error)) errors.push(String(error)); });
  // Time runs by pictures, not by the clock, and nothing is drawn while it runs: a slow computer changes nothing.
  await tab.addInitScript(() => { let time = 0, waiting = []; performance.now = () => time; window.requestAnimationFrame = next => waiting.push(next);
    window.play = frames => { while (frames--) { time += 1000 / 60; const now = waiting; waiting = []; for (const next of now) next(time); } }; });
  await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body }));
  await tab.goto('https://game.test/'); await tab.waitForFunction(() => Boolean(window.game?.startGame), null, { polling: 100 });
  await tab.evaluate(() => { play(2); game.startGame(); play(5); const draw = game.R.render.bind(game.R); game.drawing = on => { game.R.render = on ? draw : () => {}; }; game.drawing(false); });
  const types = await tab.evaluate(() => Object.keys(game.VDEFS));
  for (const [place, [x, z]] of Object.entries(PLACES)) for (const type of types) {
    const seen = await tab.evaluate(([type, x, z]) => {
      game.stand(x, z); play(5); game.spawnAndMount(type); const kind = game.VDEFS[type].pt, at = [game.P.x, game.P.z]; play(30);
      const sits = type === 'wingsuit' ? game.isFlying : game.currentVeh?.type === type, ground = game.getH(...at), house = game.colBldg(...at, 1), snow = game.isOnSnow(...at);
      // Planes go on by themselves: nobody steers for three seconds, and no house may be in the way.
      let wall = 0; if (kind === 'air') for (let i = 0; i < 180; i++) { play(1); wall += Boolean(game.colBldgY(game.P.x, game.P.z, game.P.y, 1)); }
      else { game.keys.KeyW = true; play(150); game.keys.KeyW = false; }
      const way = Math.hypot(game.P.x - at[0], game.P.z - at[1]);
      return { kind, sits, wall, high: Math.round(game.P.y - ground), at: at.map(Math.round), ground: +ground.toFixed(1), house, snow, way: Math.round(way), away: Math.round(Math.hypot(at[0] - x, at[1] - z)), says: document.getElementById('tip').textContent };
    }, [type, x, z]);
    const faults = [!seen.sits && 'nobody sits in it', seen.house && 'inside a house', seen.kind === 'water' && seen.ground > -.8 && 'on dry ground', seen.kind === 'snow' && !seen.snow && 'not on snow',
      !['water', 'snow'].includes(seen.kind) && seen.away > 25 && 'far from the player', seen.way < 8 && 'does not move', seen.wall && 'flies into a house', /Need snow/.test(seen.says) && 'says "Need snow!"'].filter(Boolean);
    if (faults.length) wrong.push(`${type} chosen in ${place}: ${faults.join(', ')} ${JSON.stringify(seen)}`);
    if (pictures && place === 'a street' && ['ski', 'boat', 'airplane', 'helicopter'].includes(type)) { await tab.evaluate(([type, x, z]) => { game.stand(x, z); play(5); game.spawnAndMount(type); play(150); game.drawing(true); play(1); game.drawing(false); }, [type, x, z]); await tab.screenshot({ path: join(pictures, `${type}.png`) }); }
  }
  console.log(`${types.length} vehicles, each chosen in ${Object.keys(PLACES).length} places: ${wrong.length ? wrong.length + ' faults' : 'every one starts where it works'}`);
  const turned = await tab.evaluate(() => { const rows = []; for (const type of ['car', 'motorcycle', 'horse']) for (let i = 0; i < 12; i++) {
    game.stand(-450, 1000, i * Math.PI / 6); play(3); game.spawnAndMount(type); play(40); const was = game.yaw, same = game.currentVeh; game.dismountVehicle(); play(3); game.mountVehicle(same);
    const apart = (a, b) => Math.round(Math.abs(((a - b) * 180 / Math.PI % 360 + 540) % 360 - 180)); if (apart(game.yaw, was) > 8) rows.push(`${type} at ${i * 30} degrees: ${apart(game.yaw, was)} off`);
    // A game that starts somebody again puts the car back with rotation.y, as the taxi world does.
    play(40); game.dismountVehicle(); play(3); same.mesh.rotation.y = 1; game.mountVehicle(same); if (apart(game.yaw, 1 - Math.PI / 2) > 8) rows.push(`${type} left at ${i * 30} degrees and put back: ${apart(game.yaw, 1 - Math.PI / 2)} off`); } return rows; });
  console.log(`getting in again and being put back, 72 tries: ${turned.length ? turned.length + ' look another way' : 'every one looks the right way'}`); wrong.push(...turned);
  const words = await tab.evaluate(() => document.querySelector('#veh-menu .subtitle')?.textContent); if (!/tap/i.test(words || '')) wrong.push('the list says: ' + words);
  // The ground is drawn from points 45 m apart. On the mountain one must stand on what is drawn, not in it or above it.
  const apart = await tab.evaluate(() => { const ray = new game.THREE.Raycaster(), down = new game.THREE.Vector3(0, -1, 0), far = []; game.terrain.updateMatrixWorld();
    for (let i = 0; i < 300; i++) { const x = -775 - 1225 * (i * .754877666 % 1), z = -700 + 1400 * (i * .569840291 % 1); ray.set(new game.THREE.Vector3(x, 2000, z), down); const hit = ray.intersectObject(game.terrain)[0]; far.push(Math.abs(hit.point.y - game.getH(x, z))); }
    const edge = []; for (let i = 0; i < 100; i++) { const x = -730 - 42 * (i * .754877666 % 1), z = -700 + 1400 * (i * .569840291 % 1); ray.set(new game.THREE.Vector3(x, 2000, z), down); edge.push(Math.abs(ray.intersectObject(game.terrain)[0].point.y - game.getH(x, z))); }
    return [Math.max(...far), Math.max(...edge)]; });
  console.log(`the mountain, 300 places: at most ${apart[0].toFixed(2)} m between the ground one stands on and the ground one sees; the last strip before the city: ${apart[1].toFixed(2)} m`); if (apart[0] > .3 || apart[1] > .7) wrong.push(`the drawn mountain is ${Math.max(...apart).toFixed(1)} m away`);
  if (errors.length) wrong.push(...errors);
  if (process.env.LOOK) console.log(wrong.map(line => '  ' + line).join('\n')); else assert.deepEqual(wrong, []);
} finally { await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); await rm(folder, { recursive: true, force: true }); }
process.exit();
