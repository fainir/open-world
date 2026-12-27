"""Build the itch.io upload: a page to choose a world, the city and every world of app/worlds, with one way to the editor.

    python3 -B -m release.itch.build /path/to/openworld-itch.zip

Each game is the same offline game as the CrazyGames release (Three.js inside the zip, no backend
call), plus two quiet links on the start screen and on the pause screen: back to all worlds, and to
open-world.gg, where a player can change this very world in their own words. The second one opens a
new tab. Neither starts the game.
"""

import argparse
import hashlib
import re
import zipfile
from html import escape
from pathlib import Path

from app.backend.worlds import build_world, worlds
from release.crazygames.build import FIXED_TIME, ROOT, VENDOR, portal_html, replace_once

HERE = Path(__file__).resolve().parent
EDITOR = 'https://open-world.gg/{path}?utm_source=itch&amp;utm_medium=game&amp;utm_campaign={place}'
CITY = {'slug': 'city', 'title': 'The city', 'picture': 'The robot of the game glides over a 3D city toward mountains'}

# A game page on itch.io runs in a frame from another site. Browsers that block storage there throw
# on the first localStorage read, which would stop the game before it draws.
STORAGE = '''<script>(function(){try{localStorage.getItem('ow')}catch(e){var kept={};
Object.defineProperty(window,'localStorage',{configurable:true,value:{
getItem:function(k){return k in kept?kept[k]:null},setItem:function(k,v){kept[k]=String(v)},removeItem:function(k){delete kept[k]}}})}})();</script>
'''

STYLE = '''<style>
.ow-editor{display:inline-block;margin-top:1.1em;padding:12px 18px;border-radius:12px;background:rgba(0,0,0,.55);color:#fff;font-size:16px;line-height:1.35;text-align:center;text-decoration:underline;text-underline-offset:3px}
.ow-editor:hover,.ow-editor:focus-visible{background:rgba(0,0,0,.8)}
#veh-menu{max-width:90%;max-height:80%}#wpn-menu{max-width:80%;max-height:70%}
#overlay h1{max-width:calc(100% - 32px);text-align:center;text-wrap:balance}
.mobile #overlay h1{font-size:2.4em}
.mobile .ow-editor{margin-top:.8em}
</style>
'''

LINK = ('<a class="ow-editor" href="index.html">All worlds</a> '
        '<a class="ow-editor" target="_blank" rel="noopener" href="' + EDITOR + '">'
        'Change this world in your own words at open-world.gg</a>')

# The start and pause screens treat every click, tap and key as "play".
KEEP_LINKS = '''<script>
document.querySelectorAll('.ow-editor').forEach(function(link){
  ['click','touchstart','touchend','keydown'].forEach(function(type){link.addEventListener(type,function(event){event.stopPropagation()},{passive:true})});
});
</script>
'''


def itch_html(source, path=''):
    """One game of the zip. path is where open-world.gg opens the same world for a change."""
    name = re.search(r'<title>(.*?)</title>', source).group()
    html = portal_html(source.replace(name, '<title>Open World</title>', 1), sdk=False)
    if path:
        html = replace_once(html, '<title>Open World City Sandbox</title>', name, 'the name of the world')
    html = replace_once(html, '<head>', '<head>\n' + STORAGE, 'the start of head')
    html = replace_once(html, '</head>', STYLE + '</head>', 'the end of head')
    controls = '<span class="cl">Fight</span></span>\n</div>\n</div>\n<div id="pause-screen">'
    html = replace_once(html, controls, controls.replace('</div>\n</div>', '</div>\n' + LINK.format(path=path, place='start') + '\n</div>'),
                        'the end of the start screen')
    pause = '<div class="pause-sub">Tap or press ESC to resume</div></div>'
    html = replace_once(html, pause, pause[:-len('</div>')] + LINK.format(path=path, place='pause') + '</div>', 'the pause screen')
    return replace_once(html, '</body>', KEEP_LINKS + '</body>', 'the end of body')


def menu_html():
    tiles = ''.join(
        f'<a href="{world["slug"]}.html"><img src="{world["slug"]}.webp" width="640" height="360" alt="{escape(world["picture"])}"><b>{escape(world["title"])}</b></a>\n'
        for world in [CITY, *worlds()])
    page = (HERE / 'menu.html').read_text(encoding='utf-8')
    return replace_once(page, '<!-- worlds -->\n', tiles + LINK_OWN, 'the place of the worlds')


LINK_OWN = ('<a class="own" target="_blank" rel="noopener" href="' + EDITOR.format(path='', place='menu') + '">'
            '<b>Type your own</b><span>Say what should be different, and AI builds it. Free, no account, at open-world.gg</span></a>\n')


def build(target):
    city = (ROOT / 'index.html').read_text(encoding='utf-8')
    files = {
        'index.html': menu_html().encode('utf-8'),
        'city.html': itch_html(city).encode('utf-8'),
        'city.webp': (HERE / 'city.webp').read_bytes(),
        'OPENWORLD-LICENSE.txt': (ROOT / 'LICENSE').read_bytes(),
        'THREE-LICENSE.txt': (ROOT / 'release/zokogames/THREE-LICENSE.txt').read_bytes(),
    }
    for world in worlds():
        slug = world['slug']
        files[f'{slug}.html'] = itch_html(build_world(world, city), f'remix/{slug}').encode('utf-8')
        files[f'{slug}.webp'] = (ROOT / f'app/static/worlds/{slug}.webp').read_bytes()
    # The pinned Three.js files already ship in our offline portal release.
    with zipfile.ZipFile(ROOT / 'release/crazygames/openworld-crazygames.zip') as offline:
        for name, (_, digest) in VENDOR.items():
            data = offline.read(name)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f'Unexpected bytes for {name}')
            files[name] = data
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            member = zipfile.ZipInfo(name, FIXED_TIME)
            member.external_attr = 0o644 << 16
            member.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(member, data)
    return sum(map(len, files.values())), len(files)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='Path of the output ZIP')
    target = parser.parse_args().archive
    total, count = build(target)
    print(f'{target}: {target.stat().st_size:,} bytes zipped, {total:,} bytes unpacked, {count} files')
