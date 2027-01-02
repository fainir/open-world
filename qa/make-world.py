"""Write app/worlds/<slug>.txt from a world the editor made.

    python qa/make-world.py <slug> <changed game.html> <place> "<title>" "<about>" "<what you do, for the list of games>" "<what people search for>" "<picture in words>" "<typed>" ["<typed>" ...]

The file holds only what differs from index.html, in the editor's own SEARCH/REPLACE format, each piece
with as many lines around it as it needs to name one place. The result is built again and compared.
A world made from an older city file first gets the repairs that index.html has got since: they would look
like differences, and the world would put the old lines back.
"""

import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def pieces(before, after):
    old, new = before.split('\n'), after.split('\n')
    spans = [[a, b, c, d] for tag, a, b, c, d in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if tag != 'equal']
    joined = []
    for span in spans:
        if joined and span[0] - joined[-1][1] < 3:
            joined[-1][1], joined[-1][3] = span[1], span[3]
        else:
            joined.append(span)
    found, code = [], before
    for a, b, c, d in joined:
        top = bottom = 0
        while True:
            search = '\n'.join(old[a - top:b + bottom])
            if search.strip() and code.count(search) == 1:
                break
            if top <= bottom and a - top > 0:
                top += 1
            else:
                bottom += 1
        replace = '\n'.join(old[a - top:a] + new[c:d] + old[b:b + bottom])
        found.append((search, replace))
        code = code.replace(search, replace)
    if code != after:
        raise SystemExit('The pieces do not give the changed game back')
    return found


def main(slug, game, place, title, about, short, search, picture, *typed):
    from app.backend.high_sun import sun_above_the_player
    from app.backend.painted_streets import streets_between_the_houses
    from app.backend.readable_messages import readable_messages
    from app.backend.short_clicks import short_clicks_count
    from app.backend.upright_phone import steered_upright
    from app.backend.vehicle_starts import vehicles_where_they_work
    from app.backend.wish_start import CHOSEN, MARK
    from app.backend.worlds import build_world, read_world
    city = (ROOT / 'index.html').read_text(encoding='utf-8')
    changed = streets_between_the_houses(sun_above_the_player(short_clicks_count(vehicles_where_they_work(readable_messages(steered_upright(Path(game).read_text(encoding='utf-8')))))))
    changed = changed.replace(MARK, '').replace(CHOSEN, '')  # somebody looked at this start: nothing has to look for the wish any more
    for old, new in (('<title>Open World</title>', f'<title>{title}</title>'), ('<h1>OPEN WORLD</h1>', f'<h1>{title.upper()}</h1>')):
        if changed.count(old) == 1:
            changed = changed.replace(old, new)
    edits = pieces(city, changed)
    head = '\n'.join([f'title: {title}', f'about: {about}', f'short: {short}', f'search: {search}', f'picture: {picture}', f'place: {place}', *(f'typed: {line}' for line in typed)])
    target = ROOT / 'app/worlds' / f'{slug}.txt'
    target.write_text(head + '\n\n' + '\n'.join(f'<<<SEARCH\n{a}\n===\n{b}\n>>>SEARCH' for a, b in edits) + '\n', encoding='utf-8')
    if build_world(read_world(target), city) != changed:
        raise SystemExit('The file does not give the changed game back')
    print(f'{target.name}: {len(edits)} pieces, {target.stat().st_size:,} bytes')


if __name__ == '__main__':
    main(*sys.argv[1:])
