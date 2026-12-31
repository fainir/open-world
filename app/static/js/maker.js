// The wish box on /ai-open-world-game-maker. The text waits in this tab's storage for the
// studio (overlay.html, startWaitingWish), so it never stands in an address.
(function () {
  var form = document.getElementById('make');
  var box = document.getElementById('wish');
  var note = document.getElementById('wish-note');
  // A new wish starts from the original world, so show people who have one the way back to it.
  try { document.getElementById('wish-again').hidden = !localStorage.getItem('ow_current_version'); } catch (error) { /* no storage, no world */ }
  // Say it before anybody types when no wish can come true right now, and look again when the visitor comes back to this tab.
  var rest = document.getElementById('wish-rest'), said = '';
  function say(text) {
    if (text === said) return;
    said = text; rest.textContent = '';
    form.classList.toggle('resting', !!text); // then the ready worlds are the main button
    if (!text) return;
    var worlds = document.createElement('a');
    worlds.href = '/worlds'; worlds.textContent = 'Play a world that is ready';
    rest.append(text + ' ', worlds);
  }
  function look() {
    if (document.hidden) return;
    var who = {};
    try {
      if (localStorage.getItem('ow_ai_funding') === 'byok') return say(''); // an own key needs no free try
      if (localStorage.getItem('ow_token')) who.Authorization = 'Bearer ' + localStorage.getItem('ow_token');
      if (localStorage.getItem('ow_guest_token')) who['X-OpenWorld-Guest'] = localStorage.getItem('ow_guest_token');
    } catch (error) { /* a visitor without storage is a new one */ }
    fetch('/api/creation-allowance', { headers: who, cache: 'no-store' }).then(function (r) { if (!r.ok) throw r; return r.json(); }).then(function (free) {
      say(free.enabled && free.remaining === 0 ? 'The free tries are used up for now, yours or those of your internet connection. The next one comes back ' + (free.next || '24 hours after use') + '.' :
        free.paused || free.enabled === false ? 'The free AI is paused right now, so a new world may not get made.' : '');
    }).catch(function () { /* the studio says it too */ });
  }
  look();
  document.addEventListener('visibilitychange', look);
  form.querySelectorAll('[data-wish]').forEach(function (idea) {
    idea.addEventListener('click', function () {
      box.value = idea.getAttribute('data-wish');
      note.textContent = 'Change it if you like, then press Make my world.';
      // On a phone the keyboard would cover the button.
      if (!navigator.maxTouchPoints) box.focus();
    });
  });
  // Enter sends on a computer, as in the studio. On a phone it starts a new line.
  box.addEventListener('keydown', function (event) {
    if (event.key !== 'Enter' || event.shiftKey || event.isComposing || navigator.maxTouchPoints) return;
    event.preventDefault();
    form.requestSubmit();
  });
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var wish = box.value.trim();
    if (!wish) {
      note.textContent = 'Type a change first, or tap one of the ideas.';
      box.focus();
      return;
    }
    try { sessionStorage.setItem('ow_wish', wish); } catch (error) { /* the world still opens */ }
    location.href = '/?preview=base';
  });
}());
