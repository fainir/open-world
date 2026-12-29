// What a game saves survives the next visit: a best time, the player's look, a setting. A game runs in a closed frame that has no
// storage of its own, so the page around it keeps one small note per game in this browser. The note travels in the name of the
// frame: a frame keeps its name when the game in it starts again. Every start by the page gets a new frame, so nothing of the game
// before is left in it. The server writes this file into the page itself, because a request for it would delay the game.
(function () {
  'use strict';
  const PREFIX = 'ow_kept:', ONE_GAME = 50000, ALL_GAMES = 1000000, MARKS = ['ow_errors', 'ow_broke', 'ow_dropped'];
  let frame = null, game = '', changes = new Map(), timer = 0;

  // A note is saved as "<time>|<pairs>". The time says which games have not been played for the longest time.
  function read() {
    try {
      const saved = localStorage.getItem(PREFIX + game) || '|[]';
      return new Map(JSON.parse(saved.slice(saved.indexOf('|') + 1)));
    } catch (error) { return new Map(); }
  }
  // Only what changed goes into the note, so two tabs with the same game do not undo each other.
  function save() {
    clearTimeout(timer); timer = 0;
    if (!changes.size) return;
    const note = read();
    // Removals first, they make room. What does not fit is not kept. The marks of a broken start take no room from the game.
    for (const [key, value] of [...changes].sort((a, b) => (a[1] !== null) - (b[1] !== null))) {
      if (value === null) { note.delete(key); continue; }
      note.set(key, value);
      const own = [...note].filter(pair => !MARKS.includes(pair[0]));
      if (MARKS.includes(key) ? value.length > 1000 : own.length > 100 || JSON.stringify(own).length > ONE_GAME) note.delete(key);
    }
    changes = new Map();
    try {
      if (note.size) localStorage.setItem(PREFIX + game, Date.now().toString(36) + '|' + JSON.stringify([...note]));
      else localStorage.removeItem(PREFIX + game);
      let room = ALL_GAMES;
      Object.keys(localStorage).filter(key => key.startsWith(PREFIX)).map(key => [key, localStorage.getItem(key)])
        .sort((a, b) => parseInt(b[1], 36) - parseInt(a[1], 36))
        .forEach(([key, text]) => { if ((room -= text.length) < 0) localStorage.removeItem(key); });
    } catch (error) { /* storage is full or switched off: the game goes on without it */ }
  }
  // Pairs of a word and what is saved under it now, null when it was removed. Anything else a game sends counts as nothing.
  function pairs(text) {
    try {
      const list = typeof text === 'string' && text.length < 4000000 ? JSON.parse(text) : [];
      return Array.isArray(list) && list.length <= 200 && list.every(pair => Array.isArray(pair) && pair.length === 2 &&
        typeof pair[0] === 'string' && (pair[1] === null || typeof pair[1] === 'string')) ? list : [];
    } catch (error) { return []; }
  }
  addEventListener('message', event => {
    const sent = event.data;
    // Only the frame of this page may write, and only into the note of the game that this page started in it.
    if (!frame || !event.source || event.source !== frame.contentWindow || !sent || sent.type !== 'ow-keep' || sent.game !== game) return;
    if (sent.changes === null) { // it broke while it started: the next start goes without the note
      changes = new Map();
      try { localStorage.removeItem(PREFIX + game); } catch (error) { /* nothing was kept */ }
      return;
    }
    for (const [key, value] of pairs(sent.changes)) if (changes.size < 200 || changes.has(key)) changes.set(key, value);
    if (changes.size && !timer) timer = setTimeout(save, 250);
  });
  addEventListener('pagehide', save);

  // A new frame for this game, in place of the one that is there. The caller says what it loads.
  function start(path) {
    save();
    const old = document.getElementById('ow-game');
    game = path; frame = old.cloneNode(false);
    frame.removeAttribute('src'); frame.removeAttribute('srcdoc');
    frame.name = 'ow-kept ' + game + ' ' + JSON.stringify([...read()]);
    old.replaceWith(frame);
    return frame;
  }
  // The notes of all games whose address begins like this, and nothing more from the one that runs.
  function forget(address) {
    if (game.startsWith(address)) { changes = new Map(); frame = null; }
    try {
      Object.keys(localStorage).filter(key => key.startsWith(PREFIX + address)).forEach(key => localStorage.removeItem(key));
    } catch (error) { /* nothing was kept */ }
  }
  window.OWKept = { start, forget };

  // The page of a shared game has nothing else to wait for.
  const path = document.getElementById('ow-game').getAttribute('data-game');
  if (path) start(path).src = path;
})();
