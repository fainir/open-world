// Are the streets of the city painted where the streets are, and no house on one? Before and now.
// node qa/check-painted-streets.mjs <Playwright entry> [game file] [folder for pictures]. Needs python3 and no server; the game loads Three.js from its own address.
// The file is sent through app/backend/painted_streets.py as the server does it, so check a copy of the city on the live server too.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [entry, file = 'index.html', folder] = process.argv.slice(2), { chromium } = await import(pathToFileURL(entry).href);
const [older, sent] = JSON.parse(execFileSync(process.env.PYTHON ?? 'python3', ['-c', `
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location('painted_streets', sys.argv[1]); it = importlib.util.module_from_spec(spec); spec.loader.exec_module(it)
older = sys.stdin.read().replace(it.AFTER, it.BEFORE); print(json.dumps([older, it.streets_between_the_houses(older)]))`,
  fileURLToPath(new URL('../app/backend/painted_streets.py', import.meta.url))], { encoding: 'utf8', input: await readFile(file, 'utf8'), maxBuffer: 1e8 }));
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--mute-audio'] });
if (folder) await mkdir(folder, { recursive: true });
try {
  for (const [name, html] of [['before', older], ['now', sent]]) {
    const tab = await browser.newPage({ viewport: { width: 1280, height: 720 } }), errors = [], end = html.lastIndexOf('</script>');
    tab.on('pageerror', e => errors.push(String(e)));
    await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body: `${html.slice(0, end)}
window.game={startGame,R,scene,cam,bldgs,cTex,CH,CS};${html.slice(end)}` }));
    await tab.goto('https://game.test/'); await tab.waitForFunction(() => !!window.game?.startGame, null, { polling: 100 });
    const seen = await tab.evaluate(async () => { const { bldgs, cTex, CH, CS, R, scene, cam } = game, picture = cTex.image.getContext('2d').getImageData(0, 0, 512, 512).data, part = v => v - Math.floor(v);
      // The color of the ground at a place, as the graphics card picks it: 54 is asphalt.
      const street = (x, z) => { const u = part((x + CH) / CS * cTex.repeat.x + cTex.offset.x), v = part((CH - z) / CS * cTex.repeat.y + cTex.offset.y); return picture[(Math.floor((1 - v) * 511.99) * 512 + Math.floor(u * 512)) * 4] === 54; };
      const houses = bldgs.filter(b => Math.max(Math.abs(b.minX), Math.abs(b.maxX), Math.abs(b.minZ), Math.abs(b.maxZ)) < CH), on = [0, 0], gaps = [[], []];
      for (const b of houses) { const x = (b.minX + b.maxX) / 2, z = (b.minZ + b.maxZ) / 2; if (street(x, z)) on[0]++; }
      // Drive along the middle of each gap between two rows of houses, 10 metres beside the crossings.
      const free = (along, at) => !houses.some(b => along ? at > b.minX - 1 && at < b.maxX + 1 : at > b.minZ - 1 && at < b.maxZ + 1);
      for (const along of [0, 1]) { let from = null; for (let at = -CH + 1; at < CH; at += .5) { if (free(along, at)) from ??= at; else if (from !== null) { gaps[along].push((from + at) / 2); from = null; } } }
      const meets = gaps.map((list, along) => list.filter(at => { let n = 0, all = 0; for (let t = -700; t < 700; t += 7) { all++; if (along ? street(at + 1.5, t) : street(t, at + 1.5)) n++; } return n > all * .9; }).length);
      window.requestAnimationFrame = () => 0; await new Promise(done => setTimeout(done, 400)); for (const e of document.querySelectorAll('body > *')) if (e !== R.domElement) e.style.visibility = 'hidden'; // the picture stands still, straight from above
      cam.position.set(-450, 150, 138); cam.up.set(0, 0, -1); cam.lookAt(-450, 0, 138); cam.updateMatrixWorld(); R.render(scene, cam);
      return { houses: houses.length, onStreet: on[0], gaps: gaps.map(g => g.length), meets }; });
    if (folder) await tab.screenshot({ path: `${folder}/${name}.png` });
    console.log(`${name}: ${seen.onStreet} of ${seen.houses} houses stand on a painted street; ${seen.meets[0]} of ${seen.gaps[0]} streets from west to east and ${seen.meets[1]} of ${seen.gaps[1]} from north to south lie in their gap`);
    assert.ok(seen.houses > 700 && Math.min(...seen.gaps) > 25, 'the city is there');
    if (name === 'now') { assert.equal(seen.onStreet, 0); assert.deepEqual(seen.meets, seen.gaps); } else assert.ok(seen.meets[0] === 0, 'the old game shows the fault');
    assert.deepEqual(errors, []); await tab.close();
  }
  console.log('The streets lie between the houses.');
} finally { await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); }
process.exit();
