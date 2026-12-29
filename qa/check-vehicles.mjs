// Does every vehicle of the list start where it works, wherever the player stands, and does a car keep its direction when somebody gets in again?
// node qa/check-vehicles.mjs <Playwright entry> [game file] [folder for pictures]. Needs no server and sends nothing but Three.js requests.
// The city on the live server is an older build than index.html, so check a copy of that file too before a release.
// LOOK=1 lists what is wrong and goes on; RAW=1 takes the file as it is, without what the server adds.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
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
// Edits change the ground. A hill that somebody adds around a renamed getH counts once, on the mountain too, a level field as a new first line is level, and a flat world is flat.
if (!process.env.RAW) {
  const lines = html.split('\n'), helpers = lines.filter(line => /^(const (lerp|smoothstep|hash2|CS)=|function (noise2|fbm)\()/.test(line)).join('\n');
  const from = html.indexOf('function getH(x,z){'), ground = html.slice(from, html.indexOf('\n}\n', html.indexOf('function exactGroundH(x,z){')) + 3);
  const height = (code, x, z) => vm.runInNewContext(`${helpers}\n${code}\ngetH(${x},${z})`, { Math, Map });
  const own = ground.replace('function getH(x,z){', 'function baseH(x,z){') + '\nfunction getH(x,z){return baseH(x,z)+(Math.hypot(x+1250,z-50)<200?100:0)}';
  const pad = ground.replace('function getH(x,z){\n', 'function getH(x,z){\n  if(x>-1300&&x<-1200&&z>0&&z<100)return 180;\n'), flat = ground.replace(/\n  return lerp\(mt.*\n/, '\n  return 0;\n');
  for (const [x, z] of [[-1250, 50], [-1010, 333], [-840, -20], [-300, 1100], [0, 0], [-4999, 4999], [-5001, 0]]) {
    const plain = height(ground, x, z); assert.ok(Number.isFinite(plain), `the ground at ${x}, ${z} is a number`);
    assert.ok(Math.abs(height(own, x, z) - plain - (Math.hypot(x + 1250, z - 50) < 200 ? 100 : 0)) < 1e-6, `an added hill counts once at ${x}, ${z}`); assert.equal(height(flat, x, z), 0, 'a flat world is flat');
  }
  assert.equal(height(pad, -1210, 90), 180, 'a level field on the mountain is level');
  console.log('changed grounds: a hill counts once, a level field is level, a flat world is flat');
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
    for (let i = 0; i < 300; i++) { const x = -920 - 1080 * (i * .754877666 % 1), z = -700 + 1400 * (i * .569840291 % 1); ray.set(new game.THREE.Vector3(x, 2000, z), down); const hit = ray.intersectObject(game.terrain)[0]; far.push(Math.abs(hit.point.y - game.getH(x, z))); }
    return Math.max(...far); });
  console.log(`the mountain, 300 places: at most ${apart.toFixed(2)} m between the ground one stands on and the ground one sees`); if (apart > .3) wrong.push(`the drawn mountain is ${apart.toFixed(1)} m away`);
  if (errors.length) wrong.push(...errors);
  if (process.env.LOOK) console.log(wrong.map(line => '  ' + line).join('\n')); else assert.deepEqual(wrong, []);
} finally { await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); await rm(folder, { recursive: true, force: true }); }
process.exit();
