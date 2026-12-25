"""Build the itch.io upload: the base game, playable in the page, with one way to the editor.

    python3 -B -m release.itch.build /path/to/openworld-itch.zip

Same offline game as the CrazyGames release (Three.js inside the zip, no backend call), plus two
quiet links to open-world.gg, where a player can change the game in their own words: one on the
start screen and one on the pause screen. Both open a new tab and never start the game.
"""

import argparse
import hashlib
import zipfile
from pathlib import Path

from release.crazygames.build import FIXED_TIME, ROOT, VENDOR, portal_html, replace_once

EDITOR = 'https://open-world.gg/?utm_source=itch&amp;utm_medium=game&amp;utm_campaign='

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
.mobile #overlay h1{font-size:2.4em;white-space:nowrap}
.mobile .ow-editor{margin-top:.8em}
</style>
'''

LINK = ('<a class="ow-editor" target="_blank" rel="noopener" href="' + EDITOR + '{place}">'
        'Change this game in your own words at open-world.gg</a>')

# The start and pause screens treat every click, tap and key as "play".
KEEP_LINKS = '''<script>
document.querySelectorAll('.ow-editor').forEach(function(link){
  ['click','touchstart','touchend','keydown'].forEach(function(type){link.addEventListener(type,function(event){event.stopPropagation()},{passive:true})});
});
</script>
'''


def itch_html(source):
    html = portal_html(source, sdk=False)
    html = replace_once(html, '<head>', '<head>\n' + STORAGE, 'the start of head')
    html = replace_once(html, '</head>', STYLE + '</head>', 'the end of head')
    controls = '<span class="cl">Fight</span></span>\n</div>\n</div>\n<div id="pause-screen">'
    html = replace_once(html, controls, controls.replace('</div>\n</div>', '</div>\n' + LINK.format(place='start') + '\n</div>'),
                        'the end of the start screen')
    pause = '<div class="pause-sub">Tap or press ESC to resume</div></div>'
    html = replace_once(html, pause, pause[:-len('</div>')] + LINK.format(place='pause') + '</div>', 'the pause screen')
    return replace_once(html, '</body>', KEEP_LINKS + '</body>', 'the end of body')


def build(target):
    files = {
        'index.html': itch_html((ROOT / 'index.html').read_text(encoding='utf-8')).encode('utf-8'),
        'OPENWORLD-LICENSE.txt': (ROOT / 'LICENSE').read_bytes(),
        'THREE-LICENSE.txt': (ROOT / 'release/zokogames/THREE-LICENSE.txt').read_bytes(),
    }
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
