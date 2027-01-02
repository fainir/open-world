"""Executable game documents always run with an opaque origin."""
from html import escape
from pathlib import Path
from urllib.parse import quote
from fastapi.responses import HTMLResponse

from app.backend.answer_blocks import without_saved_draft, without_stray_ends
from app.backend.base_game_startup import with_base_startup
from app.backend.quick_start import is_known_city, with_quick_start
from app.backend.high_sun import sun_above_the_player
from app.backend.kept_notes import IN_THE_GAME, ON_THE_PAGE, ON_THE_PAGE_CSP
from app.backend.painted_streets import streets_between_the_houses
from app.backend.readable_messages import readable_messages
from app.backend.short_clicks import short_clicks_count
from app.backend.upright_phone import steered_upright
from app.backend.vehicle_starts import vehicles_where_they_work
from app.backend.wish_start import looks_for_the_wish

PUBLIC_ORIGIN = 'https://open-world.gg'
# No per-game screenshot is stored yet, so every shared game uses the landing card.
SHARE_IMAGE = PUBLIC_ORIGIN + '/static/og-card.png'
SHARE_IMAGE_ALT = 'Open World gameplay: gliding over a 3D city toward snowy mountains'
SHARED_TITLE_FALLBACK = 'A game made in OpenWorld'
SHARED_DESCRIPTION_FALLBACK = 'Play this 3D browser game made with AI in OpenWorld, then describe your own change.'

GAME_CSP = (
    "sandbox allow-scripts allow-pointer-lock; default-src 'none'; "
    "script-src 'unsafe-inline' https://cdn.jsdelivr.net https://unpkg.com; "
    "style-src 'unsafe-inline'; img-src data: blob:; "
    "connect-src https://cdn.jsdelivr.net https://unpkg.com; "
    "font-src data:; media-src blob:; worker-src blob:; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
)


def _share_text(value, limit):
    text = ' '.join(''.join(c for c in str(value or '') if c.isprintable() or c.isspace()).split())
    return text if len(text) <= limit else text[:limit - 3].rstrip() + '...'


def shared_game_head(share_slug, title, description, picture=None):
    """Share-card tags for one explicitly shared game. Titles and descriptions come from users.

    picture: (path, words) of a 1200 x 630 JPEG for one of our ready-made worlds; every other game shows the city.
    """
    image, words = (PUBLIC_ORIGIN + picture[0], picture[1]) if picture else (SHARE_IMAGE, SHARE_IMAGE_ALT)
    title = _share_text(title, 90) or SHARED_TITLE_FALLBACK
    description = _share_text(description, 200) or SHARED_DESCRIPTION_FALLBACK
    values = [('property', 'og:type', 'website'), ('property', 'og:site_name', 'Open World'),
              ('property', 'og:title', title), ('property', 'og:description', description),
              ('property', 'og:url', PUBLIC_ORIGIN + '/shared/' + quote(str(share_slug), safe='')),
              ('property', 'og:image', image), ('property', 'og:image:type', 'image/jpeg' if picture else 'image/png'),
              ('property', 'og:image:width', '1200'), ('property', 'og:image:height', '630'),
              ('property', 'og:image:alt', words), ('name', 'description', description),
              ('name', 'twitter:card', 'summary_large_image'), ('name', 'twitter:title', title),
              ('name', 'twitter:description', description), ('name', 'twitter:image', image),
              ('name', 'twitter:image:alt', words)]
    return '<meta charset="utf-8">' + ''.join(
        '<meta %s="%s" content="%s">' % (kind, key, escape(value, quote=True)) for kind, key, value in values)


# The shared page is ours, not the game's: one inline script of our own by its hash, and it can only frame our own game URL.
SHARED_PAGE_CSP = (
    "default-src 'none'; script-src 'self' " + ON_THE_PAGE_CSP + "; style-src 'unsafe-inline'; img-src 'self' data:; "
    "frame-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def shared_page_response(share_slug, title, description, picture=None, words=None):
    """One shared game: the game keeps its opaque frame and the share bar stays outside it.

    Only the version's public title and description are used, always escaped, and no
    studio script or storage key is part of this page.
    words: (heading, story) as HTML for one of our ready-made worlds, from worlds.py.
    """
    slug = quote(str(share_slug), safe='')
    name = escape(_share_text(title, 90) or SHARED_TITLE_FALLBACK, quote=True)
    heading, story = words or (name + ' - OpenWorld', '')
    page = ('<!doctype html><html lang="en"><head>' + shared_game_head(share_slug, title, description, picture) +
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>' + heading + '</title>'
            '<link rel="canonical" href="' + PUBLIC_ORIGIN + '/shared/' + slug + '">'
            '<style>' + SHARED_PAGE_STYLE + '</style>'
            '<script src="/static/js/share-link.js" defer></script><script src="/static/js/shared.js" defer></script>'
            '</head><body>' + story +
            '<header class="ow-bar">'
            '<a class="ow-made" href="/"><span>Made with <strong>OpenWorld</strong> - make your own</span></a>'
            '<nav class="ow-actions" aria-label="This game">'
            '<a class="ow-btn ow-remix" id="ow-remix" href="/remix/' + slug + '">Remix this</a>'
            '<button type="button" class="ow-btn ow-share" id="ow-share">Share</button>'
            '</nav></header>'
            '<main class="ow-game">' + ('<h1 class="ow-for-readers">' + heading + '</h1>' if words else '') +
            '<iframe id="ow-game" title="' + name + '" data-game="/game/shared/' + slug + '" '
            'allowfullscreen sandbox="allow-scripts allow-pointer-lock" referrerpolicy="no-referrer"></iframe></main>' + ON_THE_PAGE +
            '<div class="ow-copy" id="ow-copy" hidden><label for="ow-copy-link">Copy this link to share the game</label>'
            '<div class="ow-copy-row"><input id="ow-copy-link" readonly>'
            '<button type="button" class="ow-btn ow-share" id="ow-copy-done">Done</button></div></div>'
            '<p class="ow-status" id="ow-status" role="status" aria-live="polite"></p>'
            '</body></html>')
    return HTMLResponse(page, headers={
        "Content-Security-Policy": SHARED_PAGE_CSP,
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    })


# A heading that is read out and found, while the picture belongs to the game.
FOR_READERS = '.ow-for-readers{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}'

SHARED_PAGE_STYLE = (
    "html,body{margin:0;height:100%;background:#0b0e14;color:#e8ecf0;font:14px/1.3 system-ui,-apple-system,'Segoe UI',sans-serif}"
    "body{display:flex;flex-direction:column;height:100dvh;overflow:hidden}"
    ".ow-bar{flex:none;display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:52px;box-sizing:border-box;"
    "padding:4px max(8px,env(safe-area-inset-right)) 4px max(8px,env(safe-area-inset-left));background:#0b0e14;border-bottom:1px solid #232a36}"
    ".ow-made{display:flex;align-items:center;min-height:44px;min-width:0;color:#c5cddb;font-size:13px;text-decoration:none}"
    ".ow-made strong{color:#fff}.ow-made:hover{color:#fff;text-decoration:underline;text-underline-offset:3px}"
    ".ow-actions{display:flex;gap:8px;flex:none}"
    ".ow-btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;box-sizing:border-box;padding:0 14px;"
    "border-radius:10px;border:0;font-weight:600;font-size:14px;line-height:1;font-family:inherit;text-decoration:none;cursor:pointer;white-space:nowrap}"
    ".ow-remix{background:linear-gradient(135deg,#6d28d9,#9333ea);color:#fff}.ow-remix:hover{filter:brightness(1.12)}"
    ".ow-share{background:#e0e4ea;color:#111}.ow-share:hover{background:#fff}"
    "a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #a9c6ff;outline-offset:2px}"
    + FOR_READERS +
    ".ow-game{flex:1;min-height:0}.ow-game iframe{display:block;width:100%;height:100%;border:0}"
    ".ow-copy{position:fixed;z-index:2;top:60px;right:8px;width:min(420px,calc(100vw - 16px));box-sizing:border-box;padding:12px;"
    "background:#141923;border:1px solid #3a4456;border-radius:12px;box-shadow:0 10px 32px rgba(0,0,0,.5)}"
    ".ow-copy[hidden]{display:none}.ow-copy label{display:block;margin-bottom:8px;color:#c5cddb}"
    ".ow-copy-row{display:flex;gap:8px}.ow-copy-row input{flex:1;min-width:0;min-height:44px;box-sizing:border-box;padding:0 10px;"
    "background:#0b0e14;border:1px solid #3a4456;border-radius:8px;color:#e8ecf0;font:13px ui-monospace,monospace}"
    ".ow-status{position:fixed;z-index:3;top:60px;left:50%;transform:translateX(-50%);margin:0;padding:8px 14px;border-radius:999px;"
    "background:#e0e4ea;color:#111;font-weight:600;pointer-events:none}.ow-status:empty{display:none}"
    "@media(max-width:420px){.ow-made{font-size:12px}.ow-btn{padding:0 12px}}"
)


FLIGHT_TIP = "if(locked)showTip(isMobile?'Flying from the mountains!"


def game_response(path, head='', *, base_demo=False, autoplay=False, guide=False):
    html = without_saved_draft(without_stray_ends(Path(path).read_text(encoding='utf-8')))
    city = guide and is_known_city(html)
    if base_demo:
        html = with_base_startup(html, autoplay=autoplay, guide=guide)
    html = looks_for_the_wish(vehicles_where_they_work(streets_between_the_houses(sun_above_the_player(short_clicks_count(readable_messages(steered_upright(with_quick_start(html, city=city))))))))
    legacy_store = """fetch('/api/store/random-slug').then(r=>r.json()).then(d=>{
          if(d.share_slug)window.location.href='/shared/'+d.share_slug;
          else showTip('No published games yet!');
        }).catch(()=>showTip('No published games yet!'));"""
    # A changed game may start on foot, and then nobody is flying.
    html = html.replace(FLIGHT_TIP, FLIGHT_TIP.replace('locked', 'locked&&isFlying'), 1)
    html = html.replace(legacy_store, "if(parent===window)location.href='/';else parent.postMessage({type:'ow-open-store'},'*');")
    return HTMLResponse('<!doctype html>' + head + IN_THE_GAME + html, headers={
        "Content-Security-Policy": GAME_CSP,
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    })


def game_error_response():
    return HTMLResponse('''<!doctype html><html lang="en"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Game temporarily unavailable</title><style>body{background:#111827;color:#e8edf6;font:16px/1.6 system-ui;padding:24px;max-width:620px}button{font:inherit;min-height:44px;padding:10px 18px;background:#dbe7ff;color:#14203a;border:0;border-radius:8px}button:focus-visible{outline:3px solid #9ebcff;outline-offset:3px}</style><main><h1>Game temporarily unavailable</h1><p role="alert">The game file could not load. Your saved account data has not changed.</p><button onclick="location.reload()">Try loading the game again</button></main></html>''',status_code=404,headers={'Content-Security-Policy':GAME_CSP,'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'})


def without_script(words):
    """The game is drawn by a script. Readers without one, such as AI assistants, get the same facts in words."""
    return '''<noscript><style>.ow-words{position:fixed;inset:0;z-index:100000;overflow:auto;background:#0b0e14;color:#e8ecf0;font:16px/1.6 system-ui}.ow-words>div{max-width:640px;margin:0 auto;padding:32px 20px 64px}.ow-words h2{font-size:20px;line-height:1.3;margin:28px 0 8px}.ow-words h2:first-child{font-size:28px;margin-top:0}.ow-words a{color:#a9c6ff}.ow-words li{margin:6px 0}</style>
<div class="ow-words"><div>''' + words + '</div></div></noscript>'


WITHOUT_SCRIPT = without_script('''<h2>OpenWorld is a free 3D open world game that runs in your browser</h2>
<p>This page needs JavaScript. Switch it on and you start in the air over the city, without an account and with nothing to install.</p>
<h2>What you can do</h2>
<ul><li>Fly, drive, ski, surf or walk through a city, a beach and mountains.</li>
<li>Take one of 25 vehicles, from a horse to a submarine, and try 29 mini games and rides.</li>
<li>Or start in one of <a href="/worlds">15 ready worlds</a> with something to win or to escape: <a href="/shared/race">a car race over three laps</a>, <a href="/shared/taxi">taxi rides against the clock</a>, <a href="/shared/zombie-castle">zombies in front of a castle</a>, <a href="/shared/jet">an air battle</a>, <a href="/shared/giant-robot">a giant robot that fires at you</a> or <a href="/shared/dinosaurs">a T-rex that hunts you</a>.</li>
<li>Type a change, such as "add a day and night cycle" or "put ramps on the beach". Claude, an AI, edits the game, and you get your own private version to keep or share with a link.</li>
<li>Play on a computer with keyboard and mouse, or on a phone with an on-screen stick and buttons.</li></ul>
<h2>What it costs</h2>
<p>Playing is free, without ads. A limited number of AI edits is included while the beta runs. For more you can use your own Anthropic key, and Anthropic bills you. OpenWorld sells no paid plan. <a href="/terms">Terms and costs</a></p>
<p><a href="/worlds">Open worlds to play now</a><br><a href="/open-world-driving-game">Open world driving game</a><br><a href="/flying-games">Flying games</a><br><a href="/ski-game">3D ski game</a><br><a href="/ai-open-world-game-maker">AI open world game maker</a><br><a href="/open-world-browser-games">12 free open world browser games, tested</a><br><a href="/rosebud-alternative">OpenWorld compared with Rosebud AI</a><br><a href="https://github.com/fainir/open-world">Source code on GitHub</a><br><a href="/privacy">Privacy</a><br><a href="/contact">Contact</a></p>''')


def studio_shell(overlay):
    # No game-controlled bytes are ever interpolated into the credential-bearing parent.
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Open World - free 3D game in your browser, no download</title>
<meta name="description" content="Play a free 3D open world in your browser: drive, glide and explore a city, beach and mountains. No account. Type a change and AI builds your own version.">
<link rel="canonical" href="https://open-world.gg/">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"OpenWorld","alternateName":"Open World","url":"https://open-world.gg/"}</script>
<link rel="icon" href="/static/icon-192.png" type="image/png" sizes="192x192">
<link rel="icon" href="/static/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/static/icon-192.png">
<meta name="google-site-verification" content="2_cyzqDDncUndfZBOwHOEn7slsNsTk2tu-ZAgeeGxd0">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Open World">
<meta property="og:title" content="Open World - a 3D browser game you can change with AI">
<meta property="og:description" content="Play a 3D open world in your browser: drive, glide and explore a city, beach and mountains. Describe a change, AI edits the game, and share your version.">
<meta property="og:url" content="https://open-world.gg/">
<meta property="og:image" content="https://open-world.gg/static/og-card.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Open World gameplay: gliding over a 3D city toward snowy mountains">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Open World - a 3D browser game you can change with AI">
<meta name="twitter:description" content="Play a 3D open world in your browser: drive, glide and explore a city, beach and mountains. Describe a change, AI edits the game, and share your version.">
<meta name="twitter:image" content="https://open-world.gg/static/og-card.png">
<meta name="twitter:image:alt" content="Open World gameplay: gliding over a 3D city toward snowy mountains">
<style>html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#111;color:#eee;font-family:system-ui}#ow-game-view{width:100%;height:100%}#ow-game{width:100%;height:100%;border:0}#ow-game-error{position:fixed;left:20px;bottom:20px;z-index:99999;padding:15px;background:#222}''' + FOR_READERS + '''</style></head>
<body>''' + WITHOUT_SCRIPT + '''<main id="ow-game-view"><h1 class="ow-for-readers">OpenWorld, a free 3D open world game in your browser</h1><iframe id="ow-game" title="The game" allowfullscreen sandbox="allow-scripts allow-pointer-lock" referrerpolicy="no-referrer"></iframe></main>''' + ON_THE_PAGE + overlay + '''</body></html>'''
