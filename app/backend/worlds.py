"""Worlds to play at once, and to change further.

Every file in app/worlds is one world: the sentences that were typed into the editor and the edits
Claude made to the city after them. At start each becomes a shared world of the OpenWorld account,
built from this build's own index.html. A world keeps its id and its address for good, a changed
file updates its world, and no other row or file is touched. What a player saved in it stays too
(kept_notes.py), so a changed track gives its best time a new name.
"""

import hashlib
import os
import re
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from html import escape
from pathlib import Path

from .agent import DEFAULT_GAME_PATH
from .game_security import without_script
from .models import ChatSession, GameVersion

FOLDER = Path(__file__).resolve().parents[1] / 'worlds'
STATIC = Path(__file__).resolve().parents[1] / 'static'
PAGE = STATIC / 'worlds.html'
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
EDIT = re.compile('<<<SEARCH\n(.*?)\n===\n(.*?)\n>>>SEARCH', re.DOTALL)  # as qa/make-world.py writes it


def read_world(path):
    """The header lines (title, about, short, search, picture, typed), then the edits in the editor's own format."""
    head, _, edits = path.read_text(encoding='utf-8').partition('\n\n')
    lines = [line.partition(': ')[::2] for line in head.splitlines()]
    world = {'slug': path.stem, 'typed': [value for key, value in lines if key == 'typed'],
             'edits': EDIT.findall(edits), **{key: value for key, value in lines if key != 'typed'}}
    if not SLUG.fullmatch(path.stem) or not world['typed'] or not world['edits'] or not all(world.get(key) for key in ('title', 'about', 'short', 'search', 'picture', 'place')):
        raise ValueError(f'{path.name} is not a complete world')
    return world


@lru_cache(maxsize=1)
def worlds():
    """All worlds in the order of the page: the number in the header line "place"."""
    return sorted((read_world(path) for path in FOLDER.glob('*.txt')), key=lambda world: int(world['place']))


def world_id(slug):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'https://open-world.gg/shared/' + slug))


def build_world(world, city):
    """The city with every edit in its one place, or an error: a world is never half built."""
    for before, after in world['edits']:
        if city.count(before) != 1:
            raise ValueError(f"{world['slug']}: an edit does not fit the city: {before[:80]!r}")
        city = city.replace(before, after)
    return city


def add_worlds(db, owner, versions_dir):
    """Bring the shared worlds up to date with app/worlds. Returns the addresses that were written."""
    city = Path(DEFAULT_GAME_PATH).read_text(encoding='utf-8')
    written = []
    for world in worlds():
        own_id = world_id(world['slug'])
        version = db.get(GameVersion, own_id)
        name = own_id + '.html'
        target = Path(versions_dir) / name
        html = build_world(world, city)
        if not target.exists() or hashlib.sha256(target.read_bytes()).digest() != hashlib.sha256(html.encode()).digest():
            fresh = target.with_suffix('.new')
            fresh.write_text(html, encoding='utf-8')
            os.replace(fresh, target)
            written.append(world['slug'])
        if version is None:
            session = db.get(ChatSession, own_id) or ChatSession(id=own_id, user_id=owner.id)
            db.add(session)
            version = GameVersion(id=own_id, session_id=own_id, user_id=owner.id, version_number=1, file_path=name,
                                  share_slug=world['slug'], is_shared=True, is_published=True,
                                  published_at=datetime.now(timezone.utc))
            db.add(version)
        version.description, version.publish_title = world['about'], world['title']
        db.commit()
    return written


def share_picture(share_slug):
    """Path and words of the picture that a link to one of these worlds shows. None for everybody else's games."""
    path = FOLDER / f'{share_slug}.txt'
    if SLUG.fullmatch(share_slug) and path.is_file():
        return f'/static/worlds/{share_slug}-card.jpg', read_world(path)['picture']


def page_words(share_slug):
    """Heading of one of these worlds' own page, its name and the words people look for such a game with, and its story
    for a browser without scripts. None for everybody else's games: what they typed is theirs."""
    world = next((world for world in worlds() if world['slug'] == share_slug), None)
    if world:
        heading = escape(f"{world['title']}: {world['search']}")
        typed = ''.join(f'<li>{escape(line)}</li>' for line in world['typed'])
        return heading, without_script(
            f'<h2>{heading}</h2><p>{escape(world["about"])}</p>'
            '<p>This page needs JavaScript. Switch it on to play, without an account and with nothing to install. Then you can also '
            'type your own change: Claude, an AI, edits the game, and a limited number of edits is free.</p>'
            f'<h2>We typed this to make it</h2><ol>{typed}</ol>'
            '<p><a href="/worlds">More worlds to play</a><br><a href="/ai-open-world-game-maker">Make your own world</a></p>')


def list_picture(share_slug):
    """The small picture of a game in the list of games, or None. Our worlds have one, and so has every older game with a file in static/games."""
    if SLUG.fullmatch(share_slug or ''):
        return next((f'/static/{folder}/{share_slug}.webp' for folder in ('worlds', 'games')
                     if (STATIC / folder / f'{share_slug}.webp').is_file()), None)


def list_line(share_slug):
    """What you do in one of these worlds, in a few words for its card in the list of games. None for everybody else's games."""
    return next((world['short'] for world in worlds() if world['slug'] == share_slug), None)


def _typed(lines):
    """What somebody typed. A long story is folded after its first wish, or its card would be three times as high as the others."""
    items = [f'<li>{escape(line)}</li>' for line in lines]
    if len(items) < 4:
        return f'<ol class="typed">{"".join(items)}</ol>'
    return (f'<div><ol class="typed">{items[0]}</ol><details><summary>And {len(items) - 1} more</summary>'
            f'<ol class="typed">{"".join(items[1:])}</ol></details></div>')


def _card(world):
    slug, title = world['slug'], escape(world['title'])
    return (f'<article class="world"><a class="picture" href="/shared/{slug}">'
            f'<img src="/static/worlds/{slug}.webp" width="640" height="360" alt="{escape(world["picture"])}" loading="lazy"></a>'
            f'<h2>{title}</h2><p>{escape(world["about"])}</p>'
            f'<p class="go"><a class="button" href="/shared/{slug}">Play<span class="for-readers"> {title}</span></a>'
            f'<a href="/remix/{slug}">Change it<span class="for-readers">: {title}</span></a></p>'
            f'<p class="typed-by">We typed this to make it:</p>{_typed(world["typed"])}</article>')


@lru_cache(maxsize=1)
def worlds_page():
    return PAGE.read_text(encoding='utf-8').replace('<!-- WORLDS -->', '\n'.join(map(_card, worlds())))
