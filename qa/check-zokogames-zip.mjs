// Run against the unpacked archive over loopback. All SDK calls are intercepted.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { pathToFileURL } from 'node:url';

const origin = new URL(process.argv[2]);
assert.equal(origin.hostname, '127.0.0.1');
assert.equal(origin.protocol, 'http:');
const { chromium } = await import(pathToFileURL(process.argv[3]).href);
const sdkUrl = 'https://sdk.zokogames.com/zokogames-sdk-v1.js';
const host = createServer((_request, response) => {
  response.writeHead(200, { 'Content-Type': 'text/html' });
  response.end(`<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><iframe title="OpenWorld game" sandbox="allow-scripts allow-same-origin allow-pointer-lock" src="${origin.origin}/" style="position:fixed;inset:0;width:100%;height:100%;border:0"></iframe>`);
});
await new Promise((resolve) => host.listen(0, '127.0.0.1', resolve));
const portal = new URL(`http://127.0.0.1:${host.address().port}/`);
assert.notEqual(portal.origin, origin.origin);
const sdkRecording = `
  window.portalEvents = [];
  window.ZokoGames = { SDK: {
    environment: 'portal',
    init: async () => { window.portalEvents.push('init'); },
    game: {
      gameplayStart: async () => { window.portalEvents.push('start'); },
      gameplayStop: async () => { window.portalEvents.push('stop'); }
    }
  }};
`;

let browser;

async function check(width, height, touch, mode) {
  const context = await browser.newContext({ viewport: { width, height }, isMobile: touch, hasTouch: touch });
  const unexpected = [];
  const errors = [];
  let releaseSdk;
  const heldSdk = new Promise((release) => { releaseSdk = release; });
  let sdkRequests = 0;
  try {
    await context.route('**/*', async (route) => {
      const url = new URL(route.request().url());
      if (url.origin === portal.origin || url.origin === origin.origin) return route.continue();
      if (url.href === sdkUrl) {
        sdkRequests++;
        if (mode === 'late') await heldSdk;
        return route.fulfill({ contentType: 'application/javascript', body: mode === 'unavailable' ? '' : sdkRecording });
      }
      unexpected.push(url.href);
      return route.abort();
    });

    const tab = await context.newPage();
    tab.on('pageerror', (error) => errors.push(error.message));
    await tab.goto(portal.href, { waitUntil: 'domcontentloaded' });
    const frame = tab.frameLocator('iframe[title="OpenWorld game"]');
    const root = frame.locator('html');
    const launch = frame.locator('#overlay');
    await frame.locator('canvas').first().waitFor({ state: 'attached' });
    await launch.waitFor({ state: 'visible' });
    if (mode === 'recording') {
      await tab.waitForLoadState('load');
      assert.deepEqual(await root.evaluate(() => window.portalEvents), ['init'], 'The start screen is not a play');
    }

    if (touch) await launch.tap();
    else await launch.click();
    await launch.waitFor({ state: 'hidden' });
    assert.equal(await frame.locator('#hud').evaluate((el) => getComputedStyle(el).display), 'block');
    await frame.locator(touch ? '#btn-pause' : '#bottom-bar').waitFor({ state: 'visible' });
    assert.equal(await root.evaluate(() => Boolean(document.fullscreenElement)), false);
    if (mode === 'late') releaseSdk();
    await tab.waitForLoadState('load');
    if (mode !== 'unavailable') {
      assert.deepEqual(await root.evaluate(() => window.portalEvents), ['init', 'start']);
      const pause = frame.locator('#pause-screen');
      if (touch) await frame.locator('#btn-pause').tap();
      else await tab.keyboard.press('Escape');
      await pause.waitFor({ state: 'visible' });
      assert.deepEqual(await root.evaluate(() => window.portalEvents), ['init', 'start', 'stop']);
      if (touch) await pause.tap();
      else await pause.click();
      await pause.waitFor({ state: 'hidden' });
      assert.deepEqual(await root.evaluate(() => window.portalEvents), ['init', 'start', 'stop', 'start']);
    }
    if (touch) {
      const expected = ['init', 'start', 'stop', 'start'];
      for (const id of ['veh', 'wpn', 'char']) {
        const menu = frame.locator(`#${id}-menu`);
        await frame.locator(`#btn-${id}-m`).tap();
        await menu.waitFor({ state: 'visible' });
        expected.push('stop');
        if (mode !== 'unavailable') assert.deepEqual(await root.evaluate(() => window.portalEvents), expected);
        await frame.locator(`#${id}-close`).tap({ timeout: 5000 });
        await menu.waitFor({ state: 'hidden' });
        expected.push('start');
        if (mode !== 'unavailable') assert.deepEqual(await root.evaluate(() => window.portalEvents), expected);
      }
    }
    assert.equal(sdkRequests, 1);
    assert.deepEqual(unexpected, []);
    assert.deepEqual(errors, []);
    console.log(`${width} × ${height}, ${mode}: guest play passed in a cross-origin frame`);
  } finally {
    releaseSdk();
    await context.close();
  }
}

try {
  browser = await chromium.launch({
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args: ['--enable-unsafe-swiftshader'],
  });
  await check(360, 780, true, 'recording');
  await check(740, 360, true, 'late');
  await check(1440, 900, false, 'recording');
  await check(360, 780, true, 'unavailable');
} finally {
  await browser?.close();
  host.close();
}
