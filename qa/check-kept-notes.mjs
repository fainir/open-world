// What a game saves survives a reload, and only that game gets it back.
// Against `python qa/local.py --lightweight-game`: it shares the two synthetic games of the fixture and plays them like a visitor.
// Usage: node qa/check-kept-notes.mjs <fixture.json> <playwright/index.mjs>
import assert from 'node:assert/strict'; import { readFile } from 'node:fs/promises'; import { pathToFileURL } from 'node:url';
const { base, synthetic, accounts } = JSON.parse(await readFile(process.argv[2], 'utf8'));
assert.equal(synthetic, true); assert.equal(new URL(base).hostname, '127.0.0.1');
const { chromium } = await import(pathToFileURL(process.argv[3]).href);
const post = async (path, body, token) => (await fetch(base + path, { method: 'POST', body: JSON.stringify(body),
  headers: { 'content-type': 'application/json', ...(token && { authorization: 'Bearer ' + token }) } })).json();
const games = [];
for (const one of accounts) {
  const { access_token: token } = await post('/api/auth/login', { login: one.username, password: one.password });
  const { share_slug: slug } = await post('/api/versions/share', { version_id: one.versionId }, token);
  assert.match(slug, /^[0-9a-f]{32}$/, 'a synthetic game is shared'); games.push({ ...one, token, slug });
}
const [A, B] = games.map(game => '/game/shared/' + game.slug), pageOf = path => base + path.replace('/game', '');
const browser = await chromium.launch({ headless: true, executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' });
const wait = ms => new Promise(done => setTimeout(done, ms));

async function visitor(size, before) {
  const context = await browser.newContext(size), page = await context.newPage(), errors = [];
  page.setDefaultTimeout(15000); page.on('pageerror', error => errors.push(error.message));
  page.on('console', line => { if (line.type() === 'error') errors.push(line.text()); });
  await context.addInitScript(() => { if (window === top) try { localStorage.setItem('openworld.analytics.v1', 'off'); } catch { /* switched off in one test */ } });
  if (before) await context.addInitScript(before);
  const game = async () => { // the frame once its game has loaded
    for (let i = 0; i < 100; i++) {
      const frame = await (await page.waitForSelector('#ow-game')).contentFrame();
      if (frame && await frame.evaluate(() => document.readyState === 'complete' && !!document.body.textContent.trim()).catch(() => false)) return frame;
      await wait(50);
    }
    throw new Error('the game did not load');
  };
  return { page, errors, game, open: async path => { await page.goto(pageOf(path)); return game(); }, again: async () => { await page.reload(); return game(); },
    save: async (key, value) => { await (await game()).evaluate(([k, v]) => localStorage.setItem(k, v), [key, value]); await wait(350); },
    has: async key => (await game()).evaluate(k => localStorage.getItem(k), key),
    kept: () => page.evaluate(() => Object.fromEntries(Object.entries(localStorage).filter(([k]) => k.startsWith('ow_kept:')).map(([k, v]) => [k.slice(8), v.slice(v.indexOf('|') + 1)]))),
    done: async () => { assert.deepEqual(errors, []); await context.close(); } };
}

try {
  for (const size of [{ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true }, { viewport: { width: 1440, height: 900 } }]) {
    const v = await visitor(size), at = size.viewport.width + ' ';
    // 1. A first visit leaves nothing behind; a best time comes back after a reload, and in a new tab.
    await v.open(A); await wait(400); assert.deepEqual(await v.kept(), {}, at + 'nothing saved, nothing kept');
    const steps = await v.page.evaluate(() => history.length);
    await v.save('best', '61.24'); await (await v.game()).evaluate(() => { sessionStorage.setItem('round', '3'); localStorage.setItem('ow_build', 'old'); }); await wait(900);
    await v.again(); assert.equal(await v.has('best'), '61.24', at + 'after a reload');
    assert.equal(await v.has('ow_build'), null, at + 'the mark of the base game is not kept');
    assert.equal(await (await v.game()).evaluate(() => sessionStorage.getItem('round')), null, at + 'a session ends');
    assert.equal(await v.page.evaluate(() => history.length), steps, at + 'the way back is as long as before');
    const tab = await v.page.context().newPage(); await tab.goto(pageOf(A));
    await tab.waitForFunction(() => document.getElementById('ow-game').src.includes('#ow-kept=')); await tab.close();
    // 2. The other game sees nothing of it, neither in its storage nor in the name of its frame.
    await v.open(B); assert.equal(await v.has('best'), null, at + 'another game');
    assert.equal(await (await v.game()).evaluate(() => window.name + location.hash), '', at + 'no trace in the frame');
    // 3. A game that starts itself again at once has what it just saved, and so has the next visit.
    await v.open(A); await (await v.game()).evaluate(() => { localStorage.setItem('best', '59.10'); location.reload(); }).catch(() => {});
    await wait(700); assert.equal(await v.has('best'), '59.10', at + 'after its own restart'); await v.again(); assert.equal(await v.has('best'), '59.10', at + 'and after a visit');
    // 4. Removed is removed.
    await v.save('look', 'red'); await (await v.game()).evaluate(() => localStorage.removeItem('best')); await wait(900);
    await v.again(); assert.equal(await v.has('best'), null); assert.equal(await v.has('look'), 'red');
    await (await v.game()).evaluate(() => localStorage.clear()); await wait(900); assert.deepEqual(await v.kept(), {}, at + 'an empty note is thrown away');
    // 5. A game cannot write the note of another one, not even after it opened that game in its own frame.
    await v.save('best', '61.24'); await v.open(B); await v.save('own', 'b'); const before = await v.kept();
    await (await v.game()).evaluate(other => parent.postMessage({ type: 'ow-keep', game: other, note: '[["best","1"]]' }, '*'), A); await wait(400);
    await (await v.game()).evaluate(other => { location.href = other + '#ow-kept=' + encodeURIComponent('[["best","2"]]'); }, A).catch(() => {}); await wait(700);
    assert.equal(await v.has('best'), '2', at + 'the planted game runs with what it was given');
    assert.equal(await (await v.game()).evaluate(() => window.name), '', at + 'nothing left of the game before it in the same frame'); await v.save('best', '3');
    assert.deepEqual(await v.kept(), before, at + 'and nothing of it is kept');
    // 6. Nothing but a list of pairs of words, and only from the frame.
    await v.open(B); await v.save('fine', 'yes'); const good = await v.kept();
    const bad = ['{"a":"b"}', '[["a",1]]', '[["a","b","c"]]', '["ab"]', 'null', '[[', '', 7, null, { a: 1 }, JSON.stringify([['a', 'x'.repeat(20000)]]), JSON.stringify(Array.from({ length: 101 }, (_, i) => ['k' + i, 'v']))];
    for (const note of bad) { await (await v.game()).evaluate(([game, sent]) => parent.postMessage({ type: 'ow-keep', game, note: sent }, '*'), [B, note]); await wait(300); }
    await v.page.evaluate(game => postMessage({ type: 'ow-keep', game, note: '[["fine","no"]]' }, '*'), B); await wait(300);
    assert.deepEqual(await v.kept(), good, at + 'refused');
    await v.done();
  }
  const v = await visitor({ viewport: { width: 1280, height: 720 } });
  // 7. More than there is room for: the small things stay. Signs of every kind come back as they were.
  const odd = '"\'<b>&amp;</b>\\ \n \u0000 \u2028 \ud800 שלום 😀 </script>#%';
  await v.open(A); await (await v.game()).evaluate(odd => { localStorage.setItem('world', 'w'.repeat(12000)); localStorage.setItem('second', 's'.repeat(13000)); localStorage.setItem('best', '61.24'); localStorage.setItem(odd, odd); }, odd);
  await wait(900); await v.again(); assert.equal(await v.has('best'), '61.24'); assert.equal((await v.has('world')).length, 12000); assert.equal(await v.has('second'), null);
  assert.equal(await v.has(odd), odd);
  // 8. A game that breaks while it starts has a clean start the next time; a remark of the browser is no break.
  await (await v.game()).evaluate(() => { dispatchEvent(new ErrorEvent('error', { message: 'ResizeObserver loop completed with undelivered notifications.' })); }); await wait(400);
  await v.again(); assert.equal(await v.has('best'), '61.24');
  await (await v.game()).evaluate(() => { setTimeout(() => { throw new Error('made by this check'); }); }); await wait(500);
  assert.equal(v.errors.splice(0).filter(text => !text.includes('made by this check') && !text.includes('ResizeObserver')).length, 0);
  await v.again(); assert.equal(await v.has('best'), null, 'a clean start');
  // 9. Forty games at most, the ones not played for the longest time go first.
  await v.page.evaluate(() => { for (let i = 0; i < 45; i++) localStorage.setItem('ow_kept:/game/shared/old' + i, (1000 + i).toString(36) + '|[["best","' + i + '"]]'); });
  await v.save('best', '60'); const left = Object.keys(await v.kept());
  assert.equal(left.length, 40); assert.ok(left.includes(A)); assert.ok(left.includes('/game/shared/old44')); assert.ok(!left.includes('/game/shared/old5'));
  // 10. In the studio: the base game, and a private version, which has no address of its own.
  await v.page.evaluate(() => localStorage.setItem('openworld.analytics.v1', 'off')); await v.page.goto(base + '/'); await v.save('look', 'blue'); await v.again(); assert.equal(await v.has('look'), 'blue', 'base game');
  await v.page.evaluate(token => localStorage.setItem('ow_token', token), games[0].token);
  await v.page.goto(base + '/v/' + games[0].versionId); assert.equal(await v.has('look'), null, 'a version starts for itself');
  await v.save(odd, odd); await v.save('best', '44'); assert.match(await (await v.game()).evaluate(() => location.href), /^about:srcdoc$/);
  await v.again(); assert.equal(await v.has('best'), '44', 'private version'); assert.equal(await v.has(odd), odd);
  await (await v.game()).evaluate(() => { localStorage.setItem('best', '43'); location.reload(); }).catch(() => {}); await wait(700); assert.equal(await v.has('best'), '43', 'its own restart');
  await v.again(); assert.equal(await v.has('best'), '43'); assert.equal((await v.kept())[A], '[["best","60"]]');
  await v.done();
  // 11. A browser that keeps nothing: the game runs as it always did.
  const off = await visitor({ viewport: { width: 1280, height: 720 } }, () => { if (window === top) Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('off', 'SecurityError'); } }); });
  await off.open(A); await (await off.game()).evaluate(() => localStorage.setItem('best', '1')); await wait(400); assert.equal(await off.has('best'), '1'); await off.again(); assert.equal(await off.has('best'), null);
  await off.done(); console.log('Kept notes: PASS');
} finally { await Promise.race([browser.close(), wait(5000)]); }
process.exit();
