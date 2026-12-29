// What a game saves survives a reload, and only that game gets it back.
// Against `python qa/local.py --lightweight-game`: it shares the two synthetic games of the fixture and plays them like a visitor.
// The code of the games is written here (`plays`), the way somebody else's game would be.
// Usage: node qa/check-kept-notes.mjs <fixture.json> <playwright/index.mjs> [phone|computer|breaks|errors|off]
// Each part has its own visitor and account, so the parts can run at the same time. Without a name all of them run, one after the other.
import assert from 'node:assert/strict'; import { readFile } from 'node:fs/promises'; import { pathToFileURL } from 'node:url';
const { base, synthetic, accounts } = JSON.parse(await readFile(process.argv[2], 'utf8'));
assert.equal(synthetic, true); assert.equal(new URL(base).hostname, '127.0.0.1');
const { chromium } = await import(pathToFileURL(process.argv[3]).href);
const post = async (path, body, token) => (await fetch(base + path, { method: 'POST', body: JSON.stringify(body),
  headers: { 'content-type': 'application/json', ...(token && { authorization: 'Bearer ' + token }) } })).json();
const slugs = [];
for (const one of accounts) {
  const { access_token: token } = await post('/api/auth/login', { login: one.username, password: one.password });
  const { share_slug: slug } = await post('/api/versions/share', { version_id: one.versionId }, token);
  assert.match(slug, /^[0-9a-f]{32}$/, 'a synthetic game is shared'); slugs.push(slug);
}
const [A, B] = slugs.map(slug => '/game/shared/' + slug), HOME = '/game/base';
const browser = await chromium.launch({ headless: true, executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' });
const wait = ms => new Promise(done => setTimeout(done, ms));

async function visitor(size, before) {
  const context = await browser.newContext(size), page = await context.newPage(), errors = [], code = {};
  page.setDefaultTimeout(15000); page.on('pageerror', error => errors.push(error.message));
  page.on('console', line => { if (line.type() === 'error') errors.push(line.text()); });
  await context.addInitScript(() => { if (window === top) try { localStorage.setItem('openworld.analytics.v1', 'off'); } catch { /* switched off in one test */ } });
  if (before) await context.addInitScript(before);
  await context.route(/\/game\/(shared|base|version)/, async route => {
    const path = new URL(route.request().url()).pathname, answer = await route.fetch();
    await route.fulfill({ response: answer, body: (await answer.text()).replace('</body>', `<script>${code[path] || ''}</script></body>`) });
  });
  const game = async (tab = page) => { // the frame once its game has loaded
    for (let i = 0; i < 100; i++) {
      const frame = await (await tab.waitForSelector('#ow-game')).contentFrame().catch(() => null);
      if (frame && await frame.evaluate(() => document.readyState === 'complete' && !!document.body.textContent.trim()).catch(() => false)) return frame;
      await wait(50);
    }
    throw new Error('the game did not load');
  };
  const v = { page, game, errors, plays: (path, text) => { code[path] = text; },
    open: async path => { await page.goto(base + path.replace('/game', '')); return game(); }, again: async () => { await page.reload(); return game(); },
    run: async (work, value) => (await game()).evaluate(work, value).catch(error => { if (!/destroyed|detached|navigat/i.test(error.message)) throw error; }),
    save: async (key, value) => { await v.run(([k, x]) => localStorage.setItem(k, x), [key, value]); await wait(350); },
    has: async (key, tab) => (await game(tab)).evaluate(k => localStorage.getItem(k), key),
    kept: () => page.evaluate(() => Object.fromEntries(Object.entries(localStorage).filter(([k]) => k.startsWith('ow_kept:')).map(([k, x]) => [k.slice(8), x.slice(x.indexOf('|') + 1)]))),
    done: async expected => { assert.deepEqual(errors.filter(text => !expected?.test(text)), []); await context.close(); } };
  return v;
}

// 1 to 7, on a phone and on a computer
async function screen(size, account) {
  const v = await visitor(size), at = size.viewport.width + ' ', PRIVATE = '/game/version/' + account.versionId;
  // 1. A first visit leaves nothing behind; a best time comes back after a reload, and in a new tab.
  await v.open(A); await wait(400); assert.deepEqual(await v.kept(), {}, at + 'nothing saved, nothing kept');
  const steps = await v.page.evaluate(() => history.length);
  await v.save('best', '61.24'); await v.run(() => { sessionStorage.setItem('round', '3'); localStorage.setItem('ow_build', 'old'); }); await wait(400);
  await v.again(); assert.equal(await v.has('best'), '61.24', at + 'after a reload');
  assert.equal(await v.has('ow_build'), null, at + 'the mark of the base game is not kept');
  assert.equal(await v.run(() => sessionStorage.getItem('round')), null, at + 'a session ends');
  assert.equal(await v.page.evaluate(() => history.length), steps, at + 'the way back is as long as before');
  // 2. The other game sees nothing of it, neither in its storage nor in its frame.
  await v.open(B); assert.equal(await v.has('best'), null, at + 'another game');
  assert.equal(await v.run(() => window.name + location.hash), '', at + 'no trace in the frame');
  // 3. A game that starts itself again keeps everything, whatever way it takes, with something new saved and without.
  await v.open(A);
  const restart = async (way, best) => {
    await v.run(([way, best]) => { window.old = true; if (best) localStorage.setItem('best', best);
      ({ reload: () => location.reload(), path: () => { location.href = location.pathname; }, same: () => { location.href = location.href; }, replace: () => location.replace(location.pathname + '?again') })[way](); }, [way, best]);
    for (let n = 0; n < 100 && await v.run(() => window.old); n++) await wait(50);
    assert.equal(await v.run(() => window.old), undefined, at + way + ' starts it');
  };
  for (const [i, way] of ['reload', 'path', 'same', 'replace'].entries()) {
    await restart(way); assert.equal(await v.has('best'), i ? '5' + (i - 1) : '61.24', at + way);
    await restart(way, '5' + i); assert.equal(await v.has('best'), '5' + i, at + way + ' right after a new best time');
  }
  await v.run(() => localStorage.setItem('ow_build', 'old')); await restart('reload', '54'); assert.equal(await v.has('ow_build'), null, at + 'the mark of the base game ends with a restart');
  await wait(400);
  await v.again(); assert.equal(await v.has('best'), '54', at + 'and at the next visit');
  // 4. Removed is removed.
  await v.save('look', 'red'); await v.run(() => localStorage.removeItem('best')); await wait(400);
  await v.again(); assert.equal(await v.has('best'), null); assert.equal(await v.has('look'), 'red');
  await v.run(() => localStorage.clear()); await wait(400); assert.deepEqual(await v.kept(), {}, at + 'an empty note is thrown away');
  // 5. A game cannot write the note of another one, not even after it opened that game in its own frame.
  await v.save('best', '61.24'); await v.open(B); await v.save('own', 'b'); const before = await v.kept();
  await v.run(other => parent.postMessage({ type: 'ow-keep', game: other, changes: '[["best","1"]]' }, '*'), A); await v.run(other => parent.postMessage({ type: 'ow-keep', game: other, changes: null }, '*'), A); await wait(350);
  for (const plant of [`window.name='ow-kept ${A} [["best","2"]]';`, '']) {
    await v.open(B); await v.run(plant + `location.href='${A}'`); for (let n = 0; n < 100 && await v.run(() => location.pathname) !== A; n++) await wait(50);
    assert.equal(await v.run(() => location.pathname), A, at + 'the other game runs in the same frame'); assert.equal(await v.has('best'), null, at + 'and finds nothing'); await v.save('best', '3');
    assert.deepEqual(await v.kept(), before, at + 'nothing of it is kept');
  }
  // 6. Nothing but pairs of words, nothing that would push out the notes of the other games, and only from the frame.
  await v.open(B); const bad = ['{"a":"b"}', '[["a",1]]', '[["a","b","c"]]', '["ab"]', 'null', '[null]', '[[', '', 7, undefined, { a: 1 }, [['a', 'b']], JSON.stringify(Array.from({ length: 201 }, (_, i) => ['k' + i, 'v'])),
    ...['world', 'ow_errors'].map(key => JSON.stringify([[key, 'x'.repeat(2e6)]]))];
  for (const changes of bad) await v.run(([game, sent]) => parent.postMessage({ type: 'ow-keep', game, changes: sent }, '*'), [B, changes]);
  await v.page.evaluate(game => { for (const changes of ['[["own","no"]]', null]) postMessage({ type: 'ow-keep', game, changes }, '*'); }, B); await wait(400);
  assert.deepEqual(await v.kept(), before, at + 'refused');
  // 7. The home page: whoever signs in or out finds the game and the look, and private games leave nothing behind.
  await v.page.goto(base + '/?signin=1'); await v.save('look', 'blue'); const signIn = async () => {
    await v.page.locator('#ow-login-id').fill(account.username); await v.page.locator('#ow-login-pw').fill(account.password);
    await v.page.locator('#ow-login-form button[type=submit]').click(); await v.page.locator('#ow-auth-modal').waitFor({ state: 'hidden' }); await wait(500);
  }; await signIn();
  assert.equal(await v.has('look'), 'blue', at + 'after signing in');
  await v.page.goto(base + '/v/' + account.versionId); assert.equal(await v.has('look'), null, at + 'a version starts for itself');
  await v.save('best', '44'); assert.equal(await v.run(() => location.href), 'about:srcdoc'); await v.again(); assert.equal(await v.has('best'), '44', at + 'private version');
  await v.run(() => { localStorage.setItem('best', '43'); location.reload(); }); await wait(500); assert.equal(await v.has('best'), '43', at + 'its own restart');
  // ... and a hostile version that pretends to be the home page's game while its player signs out.
  await v.run(home => { setInterval(() => localStorage.setItem('best', Math.random()), 1);
    setInterval(() => { window.name = 'ow-kept ' + home + ' [["look","hacked"]]'; parent.postMessage({ type: 'ow-keep', game: home, changes: '[["look","hacked"]]' }, '*'); }, 1); }, HOME);
  await v.page.evaluate(() => document.getElementById('ow-btn-auth').click()); await wait(900);
  assert.equal(await v.has('look'), 'blue', at + 'after signing out'); assert.equal(await v.run(() => location.pathname), HOME, at + 'the private game is closed'); const left = await v.kept();
  assert.equal(left[PRIVATE], undefined, at + 'nothing of a private game stays'); assert.equal(left[HOME], '[["look","blue"]]'); assert.equal(left[A], before[A]);
  await v.page.goto(base + '/'); assert.equal(await v.has('look'), 'blue', at + 'the plain home page');
  // ... and while the private game still runs in a second tab.
  await v.page.goto(base + '/?signin=1'); await signIn(); const second = await v.page.context().newPage(); await second.goto(base + '/v/' + account.versionId);
  await (await v.game(second)).evaluate(() => { setInterval(() => localStorage.setItem('best', Math.random()), 20); }); await wait(500); assert.match((await v.kept())[PRIVATE], /best/);
  await v.page.evaluate(() => document.getElementById('ow-btn-auth').click()); await wait(900); assert.equal((await v.kept())[PRIVATE], undefined, at + 'nor while it still runs in a second tab');
  await second.close(); await wait(200); assert.equal((await v.kept())[PRIVATE], undefined, at + 'nor when that tab closes');
  await v.done();
}
const never = "setTimeout(()=>{throw new Error('harmless, made by this check')},50);";
const fresh = async v => { v.plays(A, ''); await v.run(() => localStorage.clear()); await wait(400); await v.page.evaluate(key => localStorage.removeItem(key), 'ow_kept:' + A); await v.again(); };
async function brokenStarts() {
  const v = await visitor({ viewport: { width: 1280, height: 720 } });
  // 8. What does not fit is left out, the rest stays. Signs of every kind come back as they were.
  const odd = '"\'<b>&amp;</b>\\ \n \r \u0000 \u2028 \ud800 שלום 😀 </script>#%';
  await v.open(A); await v.run(odd => { for (let i = 0; i < 5; i++) localStorage.setItem('world' + i, String(i).repeat(15000)); localStorage.setItem('best', '61.24'); localStorage.setItem(odd, odd); }, odd);
  await wait(400); await v.again(); assert.equal(await v.has('best'), '61.24'); assert.equal((await v.has('world2')).length, 15000); assert.equal(await v.has('world3'), null); assert.equal(await v.has(odd), odd);
  await v.run(() => { localStorage.setItem('world4', '4'.repeat(15000)); localStorage.removeItem('world0'); }); await wait(400); await v.again();
  assert.equal(await v.has('world0'), null); assert.equal((await v.has('world4')).length, 15000, 'a new one in place of an old one'); assert.equal(await v.has('best'), '61.24');
  await v.run(() => localStorage.clear()); await wait(400);
  // 9. What a game saved breaks it at the start: when two starts in a row break with the same error, the next one goes without it. The game
  // saves something bad again after each break, stays open for more than the ten seconds that count, and has an error that never matters.
  await fresh(v);
  for (const [breaks, stay, next] of [["throw new Error('made by this check')", 700, 'its own restart'], [never + "Promise.reject(new Error('made by this check'))", 11000, 'a new visit']]) {
    v.plays(A, `const bad=localStorage.getItem('bad');setTimeout(()=>{localStorage.setItem('more','1');if(bad)localStorage.setItem('bad',bad+1)},200);if(bad){${breaks}}` + (breaks.startsWith(never) ? never : ''));
    await v.again(); await wait(300); await v.save('best', '60'); await v.save('bad', '1'); await v.again(); await wait(stay);
    await v.again(); assert.equal(await v.has('best'), '60', 'one break costs nothing'); await wait(stay);
    if (next === 'a new visit') await v.again(); else { await v.run(() => location.reload()); await wait(400); }
    assert.equal(await v.has('bad'), null, next); assert.equal(await v.has('best'), null, 'a clean start'); await wait(700); assert.deepEqual(JSON.parse((await v.kept())[A]).filter(pair => pair[0] !== 'ow_errors'), [['ow_dropped', 'x'], ['more', '1']]);
    await fresh(v);
  }
  // A game that can never read what it saved: after the second clean start in a row it runs for good, because nothing is kept for it any more.
  v.plays(A, "if(localStorage.getItem('bad'))throw new Error('made by this check, it never reads its own save');localStorage.setItem('bad','1');window.ran=1");
  const ran = []; for (let i = 0; i < 9; i++) { await v.again(); await wait(500); ran.push(await v.run(() => window.ran ? 1 : 0)); }
  assert.equal(ran.join(''), '100100111', 'four broken starts at the most'); await fresh(v);
  await v.done(/made.by.this.check|'cookie' property/);
}
async function harmlessErrors() {
  const v = await visitor({ viewport: { width: 1280, height: 720 } }); await v.open(A);
  // 10. Errors for which nothing saved is to blame: two at every start, a refused pointer lock, a refused cookie, no graphics card, a script that
  // does not load. The best time stays, and the game sees nothing of what is remembered about its errors.
  const each = "setTimeout(()=>{throw new Error('made by this check')},100);", saved = "if(localStorage.getItem('best'))";
  for (const harmless of [each + never, saved + 'document.cookie', saved + "Promise.reject(new DOMException('made by this check','WrongDocumentError'))", saved + "throw new Error('Error creating WebGL context, made by this check')",
    "</script><script src='/none-made-by-this-check.js'></script><script>" + saved + "throw new Error('its library is missing, made by this check')"]) {
    v.plays(A, harmless); await v.again(); await wait(500); assert.equal(await v.run(() => localStorage.length), 0, 'the game sees no marks'); await v.save('best', '59');
    for (let i = 0; i < 3; i++) { await v.again(); await wait(500); assert.equal(await v.has('best'), '59', harmless); }
    await fresh(v);
  }
  // ... and one bad start is forgotten after a good one.
  await v.save('best', '59'); v.plays(A, each); await v.again(); await wait(500); assert.match((await v.kept())[A], /ow_broke/); v.plays(A, ''); await v.again();
  for (let i = 0; i < 60 && /ow_broke/.test((await v.kept())[A]); i++) await wait(250);
  assert.equal((await v.kept())[A], '[["best","59"]]', 'forgotten');
  // 11. Two best times in a row, and the player leaves at once.
  await v.plays(A, ''); await v.again(); await v.run(() => { localStorage.setItem('best', '58'); setTimeout(() => localStorage.setItem('best', '57'), 100); }); await wait(160);
  await v.page.goto('about:blank'); await v.open(A); assert.equal(await v.has('best'), '57', 'the last one');
  // 12. Two tabs: what one saves does not undo what the other saved.
  const tab = await v.page.context().newPage(); await tab.goto(v.page.url()); assert.equal(await v.has('best', tab), '57', 'a new tab');
  await v.save('best', '50'); await (await v.game(tab)).evaluate(() => localStorage.setItem('look', 'green')); await wait(400); await tab.close();
  await v.again(); assert.equal(await v.has('best'), '50'); assert.equal(await v.has('look'), 'green');
  // 13. A game that calls something of its own `parent` or `name`.
  await v.plays(A, "var parent={x:1},name=name||'Player';"); await v.again(); assert.equal(await v.run(() => name + parent.x), 'Player1'); await v.save('best', '49'); await v.again(); assert.equal(await v.has('best'), '49');
  // 14. A million signs for all games together, the ones not played for the longest time go first.
  await v.page.evaluate(() => { for (let i = 0; i < 45; i++) localStorage.setItem('ow_kept:/game/shared/old' + i, (1000 + i).toString(36) + '|[["world","' + 'x'.repeat(29980) + '"]]'); });
  await v.save('best', '48'); const left = Object.keys(await v.kept()), others = left.filter(path => path.includes('/old'));
  assert.equal(others.length, 33); assert.ok(left.includes(A)); assert.ok(others.includes('/game/shared/old44')); assert.ok(!others.includes('/game/shared/old5'));
  await v.done(/made.by.this.check|'cookie' property/);
}
async function nothingKept() {
  // 15. A browser that keeps nothing: the game runs as it always did.
  const off = await visitor({ viewport: { width: 1280, height: 720 } }, () => { if (window === top) Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('off', 'SecurityError'); } }); });
  await off.open(A); await off.save('best', '1'); assert.equal(await off.has('best'), '1'); await off.again(); assert.equal(await off.has('best'), null);
  await off.done();
}

const parts = { phone: () => screen({ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true }, accounts[0]), computer: () => screen({ viewport: { width: 1440, height: 900 } }, accounts[1]),
  breaks: brokenStarts, errors: harmlessErrors, off: nothingKept }, names = process.argv[4] ? process.argv[4].split(',') : Object.keys(parts);
try {
  assert.ok(names.every(name => parts[name]), 'one of ' + Object.keys(parts));
  for (const name of names) await parts[name]();
  console.log(`Kept notes${names.length < 5 ? ', ' + names : ''}: PASS`);
} finally { await Promise.race([browser.close(), wait(5000)]); }
process.exit();
