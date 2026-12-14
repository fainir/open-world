(() => {
  const overlay = document.getElementById('overlay');
  const pauseScreen = document.getElementById('pause-screen');
  const menus = Array.from(document.querySelectorAll('#veh-menu, #wpn-menu, #char-menu'));
  const sdkScript = document.getElementById('zokogames-sdk');

  async function connect() {
    const sdk = window.ZokoGames?.SDK;
    if (!sdk) return;
    try {
      await sdk.init();
      if (sdk.environment === 'disabled') return;
    } catch {
      return; // Guest play stays available if the portal is unreachable.
    }

    let playing = false;
    function syncGameplay() {
      const active = !document.hidden && overlay.style.display === 'none' && pauseScreen.style.display !== 'flex'
        && !menus.some((menu) => menu.classList.contains('open'));
      if (playing === active) return;
      playing = active;
      // These calls only report player actions. They do not control the game loop.
      const report = active ? 'gameplayStart' : 'gameplayStop';
      Promise.resolve().then(() => sdk.game[report]()).catch(() => {});
    }

    const watch = new MutationObserver(syncGameplay);
    for (const screen of [overlay, pauseScreen]) {
      watch.observe(screen, { attributes: true, attributeFilter: ['style'] });
    }
    for (const menu of menus) {
      watch.observe(menu, { attributes: true, attributeFilter: ['class'] });
    }
    document.addEventListener('visibilitychange', syncGameplay);
    syncGameplay();
  }

  if (window.ZokoGames?.SDK) void connect();
  else sdkScript.addEventListener('load', connect, { once: true });
})();
