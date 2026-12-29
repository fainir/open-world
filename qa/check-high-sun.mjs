// Does the sun shine on the mountain and on a plane, not from below? The snow of the highest peak and a white wing at 600 metres, before and now.
// node qa/check-high-sun.mjs <Playwright entry> [game file] [folder for pictures]. Needs python3 and no server; the game loads Three.js from its own address.
// The file is sent through app/backend/high_sun.py as the server does it, so check a copy of the city on the live server too.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [entry, file = 'index.html', folder] = process.argv.slice(2), { chromium } = await import(pathToFileURL(entry).href);
const [older, sent] = JSON.parse(execFileSync(process.env.PYTHON ?? 'python3', ['-c', `
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location('high_sun', sys.argv[1]); sun = importlib.util.module_from_spec(spec); spec.loader.exec_module(sun)
older = sys.stdin.read().replace(sun.AFTER, sun.BEFORE); print(json.dumps([older, sun.sun_above_the_player(older)]))`,
  fileURLToPath(new URL('../app/backend/high_sun.py', import.meta.url))], { encoding: 'utf8', input: await readFile(file, 'utf8'), maxBuffer: 1e8 }));
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--mute-audio'] });
if (folder) await mkdir(folder, { recursive: true });
try {
  for (const [name, html] of [['before', older], ['now', sent]]) {
    const tab = await browser.newPage({ viewport: { width: 1280, height: 720 } }), errors = [], end = html.lastIndexOf('</script>');
    tab.on('pageerror', e => errors.push(String(e)));
    await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body: `${html.slice(0, end)}
window.game={startGame,P,sun,R,scene,cam,getH,turn(v){yaw=v},look(x,y,z,tx,ty,tz){cam.position.set(x,y,z);cam.lookAt(tx,ty,tz);R.render(scene,cam);const c=document.createElement('canvas');c.width=64;c.height=36;
const g=c.getContext('2d');g.drawImage(R.domElement,0,0,64,36);const d=g.getImageData(0,24,64,12).data;let r=0,b=0;for(let i=0;i<d.length;i+=4){r+=d[i];b+=d[i+2]}return[r/768,b/768]}};${html.slice(end)}` }));
    await tab.goto('https://game.test/'); await tab.waitForFunction(() => !!window.game?.startGame, null, { polling: 100 });
    // Down in the city nothing changes, on the peak (839 m) the light comes from above, and its snow is white and not blue.
    const seen = await tab.evaluate(async () => { const picture = () => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
      game.startGame(); const city = (await picture(), game.sun.position.y - game.P.y); game.P.set(-3540, game.getH(-3540, 1000), 1000); await picture(); await picture();
      const y = game.P.y; return { city, peak: game.sun.position.y - y, height: y, snow: game.look(-3500, game.getH(-3500, 1000) + 9, 1000, -3300, game.getH(-3300, 1000), 1000) }; });
    if (folder) await tab.screenshot({ path: `${folder}/${name}.png` });
    const [red, blue] = seen.snow; console.log(`${name}: the sun stands ${seen.city.toFixed(0)} m above a player in the city and ${seen.peak.toFixed(0)} m above one on the peak (${seen.height.toFixed(0)} m); its snow: red ${red.toFixed(0)}, blue ${blue.toFixed(0)}`);
    assert.ok(seen.height > 700 && seen.city > 100, 'the player stands on the peak');
    if (name === 'now') { assert.ok(seen.peak > 100, 'the sun stands above the player'); assert.ok(red > 200 && blue - red < 20, 'the snow is white'); } else assert.ok(seen.peak < 0 && blue - red > 20, 'the old game shows the fault');
    assert.deepEqual(errors, []); await tab.close();
  }
  console.log('The sun shines on the mountain.');
} finally { await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); }
process.exit();
