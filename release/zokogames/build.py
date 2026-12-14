"""Build the guest game archive for ZokoGames Basic Launch."""

import argparse
import hashlib
import zipfile
from pathlib import Path

from release.crazygames.build import FIXED_TIME, ROOT, VENDOR, portal_html, replace_once

HERE = Path(__file__).resolve().parent
SDK_URL = 'https://sdk.zokogames.com/zokogames-sdk-v1.js'


def build(target):
    html = portal_html((ROOT / 'index.html').read_text(encoding='utf-8'), sdk=False)
    # On a portrait phone, the game rotates its body. Size menus against that body.
    menus = '<style>#veh-menu{max-width:90%;max-height:80%}#wpn-menu{max-width:80%;max-height:70%}</style>\n'
    html = replace_once(html, '</head>', menus + '</head>', 'rotated menu sizing')
    tags = f'<script id="zokogames-sdk" src="{SDK_URL}" async></script>\n'
    tags += '<script src="./zokogames.js"></script>\n'
    html = replace_once(html, '</body>', tags + '</body>', 'the ZokoGames bridge')
    files = {
        'index.html': html.encode('utf-8'),
        'zokogames.js': (HERE / 'zokogames.js').read_bytes(),
        'OPENWORLD-LICENSE.txt': (ROOT / 'LICENSE').read_bytes(),
        'THREE-LICENSE.txt': (HERE / 'THREE-LICENSE.txt').read_bytes(),
    }
    # Reuse the already bundled, pinned Three.js files from our offline portal release.
    with zipfile.ZipFile(ROOT / 'release/crazygames/openworld-crazygames.zip') as offline:
        for name, (_, expected_digest) in VENDOR.items():
            data = offline.read(name)
            if hashlib.sha256(data).hexdigest() != expected_digest:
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
