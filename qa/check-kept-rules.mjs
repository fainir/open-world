// What a game saved may break it, so two starts in a row that break with the same error are followed by a clean one. This tries the rules
// about it with a clock that can be turned: ten seconds, a minute and hundreds of visits pass at once. It runs the two real scripts,
// app/backend/kept_notes.py in the game and app/static/js/kept.js on the page, in a browser made of plain objects.
// What real browsers do with them is the job of check-kept-notes.mjs. Usage: node qa/check-kept-rules.mjs
import assert from 'node:assert/strict'; import vm from 'node:vm'; import { readFileSync } from 'node:fs';
const read = path => readFileSync(new URL('../app/' + path, import.meta.url), 'utf8'), GAME = '/game/shared/' + 'a'.repeat(32);
const IN_THE_GAME = /IN_THE_GAME = r'''<script>(.*?)<\/script>'''/s.exec(read('backend/kept_notes.py'))[1], ON_THE_PAGE = read('static/js/kept.js');

let now = 0, turn = 0, queue = [], storage = new Map(), running = null, sent = 0, code = '';
const later = (owner, work, ms = 0) => { queue.push({ at: now + ms, turn: ++turn, owner, work }); return turn; };
const settle = async () => { for (let i = 0; i < 3; i++) await new Promise(done => setImmediate(done)); };
process.on('unhandledRejection', reason => running?.fire('unhandledrejection', { reason }));
async function pass(ms) { // everything that is due within this time, one thing after the other
  await settle(); const end = now + ms;
  for (;;) {
    queue.sort((a, b) => a.at - b.at || a.turn - b.turn); if (!queue.length || queue[0].at > end) break;
    const { at, owner, work } = queue.shift(); now = Math.max(now, at); if (owner.gone) continue;
    running = owner; try { work(); } catch (error) { owner.fire('error', { error }); } await settle(); running = null;
  }
  now = end;
}
function world(more) { // one document and what its scripts can reach
  const g = vm.createContext(vm.constants.DONT_CONTEXTIFY), on = {}; Object.defineProperties(g, Object.getOwnPropertyDescriptors(more));
  const self = { gone: false, run: text => vm.runInContext(text, g), fire: (kind, event) => (on[kind] || []).forEach(work => work({ target: g, ...event })) };
  return Object.assign(g, { window: g, queueMicrotask, DOMException, addEventListener: (kind, work) => (on[kind] ||= []).push(work),
    setTimeout: (work, ms) => later(self, work, ms), clearTimeout: id => { queue = queue.filter(item => item.turn !== id); },
    setInterval: (work, ms) => { const again = () => { later(self, again, ms); work(); }; later(self, again, ms); } }) && self;
}
function load(page, frame) { // the game starts in its frame: our script, its own one, "load"
  if (frame.game) frame.game.gone = true;
  const none = { configurable: true, get() { throw new DOMException('no storage here', 'SecurityError'); } };
  const game = frame.game = world(Object.defineProperties({ get name() { return frame.name; }, set name(text) { frame.name = text; },
    press: () => game.fire('keydown', {}),
    parent: { postMessage: data => { sent++; later(page, () => page.fire('message', { data: structuredClone(data), source: frame.contentWindow })); } },
    location: { protocol: 'https:', pathname: GAME, reload: () => later(page, () => load(page, frame), 20) } }, { localStorage: { ...none, enumerable: true }, sessionStorage: { ...none, enumerable: true } }));
  later(game, () => game.run(IN_THE_GAME)); later(game, () => game.run(code)); later(game, () => game.fire('load'), 5);
}
async function open() { // the page of the shared game, as a visitor finds it
  const element = () => ({ name: '', contentWindow: {}, getAttribute: key => key === 'data-game' ? GAME : null, removeAttribute() {}, cloneNode: element, replaceWith(next) { frame = next; }, set src(path) { later(page, () => load(page, this), 20); } });
  let frame = element(); const kept = { getItem: key => storage.get(key) ?? null, setItem: (key, text) => storage.set(key, text), removeItem: key => storage.delete(key) };
  const page = world({ document: { getElementById: () => frame }, localStorage: new Proxy({}, { get: (_, key) => kept[key], ownKeys: () => [...storage.keys()], getOwnPropertyDescriptor: () => ({ enumerable: true, configurable: true }) }) });
  page.run(ON_THE_PAGE); await pass(200);
  return { frame: () => frame, does: async text => { let out; later(frame.game, () => { out = frame.game.run(text); }); await pass(1); return out; }, leave: () => { page.fire('pagehide'); page.gone = frame.game.gone = true; } };
}
// One visit of so many milliseconds. What the game does first in it, and what comes out of that.
const visit = async (ms, first = '') => { const one = await open(), out = await one.does(first); await pass(ms); one.leave(); return out; };
const note = () => JSON.parse((storage.get('ow_kept:' + GAME) || '|[]').replace(/^[^|]*\|/, '')), marks = () => note().map(pair => pair[0]).filter(key => key.startsWith('ow_')).join();

const SHORT = 900, GOOD = 12000, best = "localStorage.getItem('best')", bad = "localStorage.getItem('bad')", save = (key, text = 1) => `localStorage.setItem('${key}','${text}');`;
const throws = (text, ms) => `setTimeout(()=>{throw new Error('${text}')},${ms});`, BREAKS = `if(${bad})throw new Error('a bad save');`;
let good = 0, all = 0;
const rule = async (name, work) => { all++; storage = new Map(); queue = []; code = ''; try { await work(); good++; } catch (error) { console.log('FAIL ' + name + ': ' + error.message.replace(/\s+/g, ' ').slice(0, 160)); } };

await rule('one broken start costs nothing, after two comes a clean one, however long they last', async () => { for (const ms of [SHORT, GOOD]) {
  storage = new Map(); code = BREAKS; await visit(SHORT, save('bad') + save('best', 60)); await visit(ms); assert.equal(await visit(ms, best), '60'); assert.equal(await visit(ms, best), null); assert.deepEqual(note(), [['ow_dropped', 'x']]); } });
await rule('also when it saves something bad again after each break', async () => { code = `const old=${bad};setTimeout(()=>{if(old)localStorage.setItem('bad',old+1)},200);` + BREAKS; await visit(SHORT, save('bad')); await visit(SHORT); await visit(SHORT); assert.equal(await visit(SHORT, bad), null); });
await rule('also when it starts itself again', async () => { code = BREAKS; const one = await open(); await one.does(save('bad')); for (let i = 0; i < 3; i++) { await one.does('location.reload()'); await pass(300); } assert.equal(await one.does(bad), null); assert.deepEqual(note(), [['ow_dropped', 'x']]); });
await rule('also next to an error that comes at every start', async () => { for (const other of ['never matters', 'more than a bad save']) {
  storage = new Map(); code = throws(other, 100) + BREAKS; await visit(SHORT, save('bad')); await visit(SHORT); await visit(SHORT); assert.equal(await visit(SHORT, bad), null, other); } });
await rule('also when the storage is full', async () => { code = "let n=0;for(let i=0;i<120;i++)n+=localStorage.getItem('part'+i)?1:0;if(n&&n<120)throw new Error('half a world');";
  await visit(SHORT, "try{for(let i=0;i<120;i++)localStorage.setItem('part'+i,'x')}catch(e){}"); assert.equal(note().length, 100); await visit(SHORT); await visit(SHORT); assert.equal(await visit(SHORT, 'localStorage.length'), 0); });
await rule('also when the note is full, which costs the game nothing', async () => { code = BREAKS; await visit(SHORT, "for(let i=0;i<3;i++)localStorage.setItem('w'+i,'x'.repeat(16000));localStorage.setItem('w3','x'.repeat(1840));" + save('best', 1) + save('bad'));
  await visit(SHORT, save('best', 2)); assert.equal(marks(), 'ow_broke'); assert.equal(Object.fromEntries(note()).best, '2'); await visit(SHORT); assert.equal(await visit(SHORT, 'localStorage.length'), 0); });
await rule('also when it was saved late in the first visit and broke that one too', async () => { code = BREAKS; await visit(40000, `setTimeout(()=>{${save('bad')}},20000);` + throws('a bad save', 21000)); await visit(SHORT); await visit(SHORT); assert.equal(await visit(SHORT, bad), null); });
await rule('errors at every start cost nothing', async () => { code = throws('one', 100) + throws('two', 200) + "Promise.reject(new Error('three'))"; await visit(SHORT, save('best', 59)); for (let i = 0; i < 9; i++) assert.equal(await visit(SHORT, best), '59'); });
await rule('different errors cost nothing', async () => { await visit(SHORT, save('best', 58)); for (let i = 0; i < 9; i++) assert.equal(await visit(SHORT, `const seen=${best};${throws('error ' + i, 50)}seen`), '58'); });
await rule('an error at a tap costs nothing, when the first one of all came late', async () => { const tap = ms => `const seen=${best};${throws('navigator.vibrate is not a function', ms)}seen`;
  await visit(45000, tap(15000) + `;setTimeout(()=>{${save('best', 57)}},40000)`); for (let i = 0; i < 9; i++) assert.equal(await visit(SHORT * 5, tap(3000)), '57'); });
await rule('a browser or a graphics card that refuses something costs nothing', async () => { for (const error of ["new DOMException('no','WrongDocumentError')", "new Error('Error creating WebGL context')"]) {
  storage = new Map(); code = `if(${best})throw ${error}`; await visit(SHORT, save('best', 56)); for (let i = 0; i < 4; i++) assert.equal(await visit(SHORT, best), '56', error); } });
await rule('a script that did not load costs nothing', async () => { await visit(SHORT, save('best', 55)); for (let i = 0; i < 4; i++) { const one = await open(); assert.equal(await one.does(best), '55'); one.frame().game.fire('error', { target: { localName: 'script' } }); await one.does("throw new Error('THREE is not defined')"); one.leave(); } });
await rule('an error whose text the browser hides counts too, a picture that did not load does not', async () => { await visit(SHORT, save('best', 52)); const start = async event => { const one = await open(), seen = await one.does(best); one.frame().game.fire('error', event); await pass(SHORT); one.leave(); return seen; };
  for (let i = 0; i < 4; i++) assert.equal(await start({ target: { localName: 'img' } }), '52'); assert.equal(marks(), ''); for (const seen of ['52', '52', null]) assert.equal(await start({ message: 'Script error.' }), seen); });
await rule('one broken start is forgotten after a good one, or after a minute of play', async () => { await visit(SHORT, save('best', 54)); const once = throws('once', 50);
  await visit(SHORT, once); await visit(GOOD); assert.equal(marks(), ''); await visit(SHORT, once); assert.equal(marks(), 'ow_broke'); await visit(61000, throws('another', 50) + 'setTimeout(press,40000)'); assert.equal(marks(), ''); });
const NEVER = `const old=${bad};if(old)throw new Error('a bad save');${save('bad')}window.ran=1;`;
await rule('a game that can never read what it saved starts for good after four broken starts', async () => { for (const ms of [SHORT, GOOD, 70000]) {
  storage = new Map(); queue = []; code = 'setTimeout(press,2000);' + NEVER; const ran = []; for (let i = 0; i < 15; i++) ran.push(await visit(ms, 'window.ran') ? 1 : 0); assert.equal(ran.join(''), '100100111111111', ms + ' ms'); } });
await rule('also when it starts itself again and again', async () => { code = NEVER; const one = await open(), ran = []; for (let i = 0; i < 12; i++) { ran.push(await one.does('window.ran') ? 1 : 0); await one.does('location.reload()'); await pass(300); } assert.equal(ran.join(''), '100100111111'); });
await rule('a good start with what was saved makes up for a clean one', async () => { code = BREAKS; for (const time of [60, 61]) { await visit(SHORT, save('bad')); await visit(SHORT); await visit(SHORT); assert.equal(marks(), 'ow_dropped');
  assert.equal(await visit(GOOD, `const seen=${best};${save('best', time)}seen`), null); assert.equal(await visit(GOOD, best), String(time)); assert.equal(marks(), ''); } });
await rule('an error after more than ten seconds costs nothing', async () => { await visit(SHORT, save('best', 51)); for (let i = 0; i < 4; i++) { assert.equal(await visit(30000, `const seen=${best};${throws('much later', 15000)}seen`), '51'); assert.equal(marks(), ''); } });
await rule('a notice of the browser and a request that fails cost nothing', async () => { for (const text of ['ResizeObserver loop completed with undelivered notifications.', 'Failed to fetch', 'Load failed', 'Importing a module script failed.', 'fetch for "a.glb" responded with 404: ']) {
  storage = new Map(); code = ''; await visit(SHORT, save('best', 50)); for (let i = 0; i < 4; i++) { const one = await open(); assert.equal(await one.does(best), '50', text); one.frame().game.fire('error', { message: text }); await pass(SHORT); one.leave(); } } });
await rule('the game sees no marks, and they take none of its room', async () => { code = throws('one', 100); await visit(SHORT); assert.equal(marks(), 'ow_errors'); assert.equal(await visit(SHORT, "[localStorage.length,localStorage.key(0),localStorage.getItem('ow_errors')].join()"), '0,,'); await visit(SHORT, "for(let i=0;i<100;i++)localStorage.setItem('k'+i,'x')"); assert.equal(note().length, 101);
  storage = new Map(); code = BREAKS; await visit(SHORT, save('bad')); await visit(SHORT); await visit(SHORT); assert.equal(marks(), 'ow_dropped'); await visit(SHORT, "for(let i=0;i<100;i++)localStorage.setItem('k'+i,'x')"); assert.equal(note().length, 101); });
await rule('a game with a hundred things still starts', async () => { await visit(SHORT, "for(let i=0;i<100;i++)localStorage.setItem('k'+i,'x')"); code = save('ow_build') + 'window.ready=1;'; assert.equal(await visit(SHORT, "window.ready+','+localStorage.length"), '1,101'); assert.equal(note().length, 100); });
await rule('something new finds the room of something removed', async () => { await visit(SHORT, "for(let i=0;i<3;i++)localStorage.setItem('w'+i,'x'.repeat(16000))"); await visit(SHORT, "localStorage.setItem('w3','y'.repeat(16000));localStorage.removeItem('w0')"); assert.equal(note().map(pair => pair[0]).join(), 'w1,w2,w3'); });
await rule('an error in every picture does not flood the page', async () => { code = "let n=0;setInterval(()=>{throw new Error('picture '+n++)},16)"; sent = 0; await visit(8000); assert.ok(sent < 100, sent + ' messages'); assert.ok(JSON.stringify(note()).length < 1300); });
await rule('the game finds nothing in its name, and the frame of another game is wiped', async () => { code = "var name=name||'Player';"; await visit(SHORT, save('best', 53)); const one = await open(); assert.equal(await one.does(`name+${best}`), 'Player53'); assert.match(one.frame().name, /"53"/);
  one.frame().name = one.frame().name.replace(GAME, '/game/shared/other'); await one.does('location.reload()'); await pass(300); assert.equal(await one.does(best), null); assert.equal(one.frame().name, ''); });
// Sixty players with fourteen visits of five seconds to four minutes, a tap that throws after 1 to 25 seconds, and a best time after thirty.
let seed = 7, visits = 0, lost = 0; const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
for (let player = 0; player < 60; player++) { storage = new Map(); queue = []; code = ''; let has = false;
  for (let i = 0; i < 14; i++) { const ms = 5000 * 48 ** random(), seen = await visit(ms, `const seen=${best};${throws('navigator.vibrate is not a function', 1000 + 24000 * random())}setInterval(press,5000);setTimeout(()=>{${save('best')}},30000);seen`);
    if (has) { visits++; if (!seen) { lost++; has = false; } } if (ms > 30300) has = true; } }
console.log(`Kept rules: ${good === all && !lost ? 'PASS' : 'FAIL'}, ${good} of ${all} hold, ${lost} of ${visits} later visits without the best time`);
process.exit(good === all && !lost ? 0 : 1);
