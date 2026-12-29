// What a game saves survives the next visit: a best time, the player's look, a setting. A game runs in an opaque frame and has no
// storage of its own, so the page around it keeps one small note per game in this browser and hands it back when that game starts.
// The server writes this file into the page itself: the note has to be there before the game loads, and a request would cost time.
(function () {
  'use strict';
  const PREFIX = 'ow_kept:', MOST_GAMES = 40, LONGEST = 20000;

  // A note is a list of pairs of words and nothing else, whatever a game sends.
  function tidy(text) {
    if (typeof text !== 'string' || text.length > LONGEST) return null;
    try {
      const pairs = JSON.parse(text);
      const good = Array.isArray(pairs) && pairs.length <= 100 &&
        pairs.every(pair => Array.isArray(pair) && pair.length === 2 && pair.every(word => typeof word === 'string'));
      return good ? JSON.stringify(pairs) : null;
    } catch (error) { return null; }
  }
  // Saved as "<time>|<note>", so that the games not played for the longest time can make room.
  function read(game) {
    try {
      const saved = localStorage.getItem(PREFIX + game) || '';
      return tidy(saved.slice(saved.indexOf('|') + 1)) || '';
    } catch (error) { return ''; }
  }
  function write(game, text) {
    const note = tidy(text);
    if (note === null) return;
    try {
      if (note === '[]') { localStorage.removeItem(PREFIX + game); return; }
      Object.keys(localStorage).filter(key => key.startsWith(PREFIX) && key !== PREFIX + game)
        .map(key => [parseInt(localStorage.getItem(key), 36) || 0, key]).sort((a, b) => b[0] - a[0])
        .slice(MOST_GAMES - 1).forEach(old => localStorage.removeItem(old[1]));
      localStorage.setItem(PREFIX + game, Date.now().toString(36) + '|' + note);
    } catch (error) { /* storage is full or switched off: the game goes on without it */ }
  }

  const plain = text => text.replace(/[&"'<>]/g, sign => '&#' + sign.charCodeAt(0) + ';');
  // Two ways into a game: after the # of its address, which no server ever sees, or a tag in front of a private version.
  function address(path, game) {
    const note = read(game || path);
    return path + (note ? '#ow-kept=' + encodeURIComponent(note) : '');
  }
  const tag = game => '<meta name="ow-kept" data-game="' + plain(game) + '" content="' + plain(read(game)) + '">';
  // Only the frame itself may write, and only the note of the game this page is showing.
  function listen(frame, shown) {
    let waiting = null, timer = 0;
    const save = () => { clearTimeout(timer); timer = 0; if (waiting) write(waiting[0], waiting[1]); waiting = null; };
    addEventListener('message', event => {
      const sent = event.data;
      if (!event.source || event.source !== frame.contentWindow || !sent || sent.type !== 'ow-keep' || sent.game !== shown()) return;
      waiting = [sent.game, sent.note];
      if (!timer) timer = setTimeout(save, 250);
    });
    addEventListener('pagehide', save);
  }
  window.OWKept = { address, tag, listen };

  // The page of a shared game has nothing else to wait for: start the game.
  const frame = document.getElementById('ow-game'), game = frame && frame.getAttribute('data-game');
  if (game) { listen(frame, () => game); frame.src = address(game); }
})();
