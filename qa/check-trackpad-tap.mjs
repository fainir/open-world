// Does a tap on a laptop's trackpad fire like a click? It presses and releases the button in the same moment, between two pictures.
// node qa/check-trackpad-tap.mjs <Playwright entry> [game file]. Needs python3 and no server; the game loads Three.js from its own address.
// The file is sent through app/backend/short_clicks.py as the server does it, so check a copy of the city on the live server too.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [entry, file = 'index.html'] = process.argv.slice(2), { chromium } = await import(pathToFileURL(entry).href);
const game = await readFile(file, 'utf8'), [older, sent] = JSON.parse(execFileSync(process.env.PYTHON ?? 'python3', ['-c', `
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location('short_clicks', sys.argv[1]); clicks = importlib.util.module_from_spec(spec); spec.loader.exec_module(clicks)
older = sys.stdin.read().replace(clicks.AFTER, clicks.BEFORE); print(json.dumps([older, clicks.short_clicks_count(older)]))`,
  fileURLToPath(new URL('../app/backend/short_clicks.py', import.meta.url))], { encoding: 'utf8', input: game, maxBuffer: 1e8 }));
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--mute-audio'] });
try {
  for (const [name, html] of [['before', older], ['now', sent]]) {
    const tab = await browser.newPage({ viewport: { width: 1280, height: 720 } }), errors = [], end = html.lastIndexOf('</script>');
    tab.on('pageerror', e => errors.push(String(e)));
    await tab.route('https://game.test/', route => route.fulfill({ contentType: 'text/html', body: `${html.slice(0, end)}
window.game={startGame,get cool(){return fireCooldown},set cool(v){fireCooldown=v},get shooting(){return shooting},get locked(){return locked}};${html.slice(end)}` }));
    await tab.goto('https://game.test/'); await tab.waitForFunction(() => !!window.game?.startGame, null, { polling: 100 });
    await tab.mouse.click(640, 400); await tab.waitForTimeout(2500);
    assert.ok(await tab.evaluate(() => !!document.pointerLockElement && game.locked), 'the game holds the mouse');
    await tab.evaluate(() => { const look = () => { if (game.cool > 0) window.fired = true; requestAnimationFrame(look); }; look(); });
    const five = async press => { let shots = 0; for (let i = 0; i < 5; i++) { await tab.evaluate(() => { game.cool = 0; window.fired = false; }); await press(); await tab.waitForTimeout(300 + 7 * i); shots += await tab.evaluate(() => +window.fired); } return shots; };
    const event = type => document.dispatchEvent(new MouseEvent(type, { button: 0, bubbles: true }));
    const taps = await five(() => tab.evaluate(`{const event=${event};event('mousedown');event('mouseup')}`));
    const clicks = await five(async () => { await tab.mouse.down(); await tab.waitForTimeout(80); await tab.mouse.up(); });
    // Two quick presses, the second one held: the first release must not end it. And a held button ends when it is let go.
    const held = await tab.evaluate(`(async()=>{const event=${event},wait=ms=>new Promise(done=>setTimeout(done,ms));event('mousedown');event('mouseup');event('mousedown');await wait(200);const during=game.shooting;event('mouseup');await wait(200);return [during,game.shooting]})()`);
    console.log(`${name}: ${taps} of 5 taps and ${clicks} of 5 clicks fire; held after a tap: ${held[0]}, let go: ${!held[1]}`);
    assert.deepEqual([taps, clicks, ...held], [name === 'now' ? 5 : 0, 5, true, false]); assert.deepEqual(errors, []);
    await tab.close();
  }
  console.log('A tap on a trackpad fires like a click.');
} finally { await Promise.race([browser.close(), new Promise(done => setTimeout(done, 5000))]); }
process.exit();
