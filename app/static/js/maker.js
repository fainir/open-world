// The wish box on /ai-open-world-game-maker. The text waits in this tab's storage for the
// studio (overlay.html, startWaitingWish), so it never stands in an address.
(function () {
  var form = document.getElementById('make');
  var box = document.getElementById('wish');
  var note = document.getElementById('wish-note');
  // A new wish starts from the original world, so show people who have one the way back to it.
  try { document.getElementById('wish-again').hidden = !localStorage.getItem('ow_current_version'); } catch (error) { /* no storage, no world */ }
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
