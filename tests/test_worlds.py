"""The ready-made worlds: every file still builds from this city, and the server adds them once and touches nothing else."""
import os
import re
import secrets
import tempfile
import unittest
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from unittest.mock import patch

import test_security  # installs the existing disposable SQLite environment first
from test_security import _Document
import httpx
from app.backend import main, worlds as ready
from app.backend.database import SessionLocal, init_db
from app.backend.models import ChatSession, GameVersion, User
from app.backend.readable_messages import readable_messages
from app.backend.upright_phone import steered_upright

CITY = Path('index.html').read_text(encoding='utf-8')
STATIC = Path('app/static')
PAGE = 'https://open-world.gg/worlds'
DASHES = ['–', '—', '&ndash;', '&mdash;', '&#8211;', '&#8212;', '&#x2013;', '&#x2014;']


class WorldFiles(unittest.TestCase):
    def test_every_world_still_builds_from_the_city_of_this_build(self):
        self.assertGreaterEqual(len(ready.worlds()), 8)
        for world in ready.worlds():
            with self.subTest(world=world['slug']):
                self.assertEqual(len(world['edits']), (ready.FOLDER / f"{world['slug']}.txt").read_text(encoding='utf-8').count('<<<SEARCH\n'))
                html = ready.build_world(world, CITY)
                self.assertIn(f"<title>{world['title']}</title>", html)
                self.assertIn(f"<h1>{world['title'].upper()}</h1>", html)
                self.assertTrue(html.rstrip().endswith('</html>'))
                self.assertNotRegex(html, r'<<<SEARCH|>>>SEARCH')

    def test_no_world_puts_an_old_line_of_the_city_back(self):
        # The server repairs older games while it sends them. index.html has these repairs, and so has every world:
        # the offline packages for game portals are built without the server.
        for world in ready.worlds():
            with self.subTest(world=world['slug']):
                html = ready.build_world(world, CITY)
                self.assertTrue(readable_messages(steered_upright(html)) == html)

    def test_a_button_of_a_world_can_be_clicked_with_the_mouse(self):
        # The game holds the mouse while somebody plays, so a click goes to the game and never to a button.
        # The taxi's PLAY AGAIN and DRIVE ON did not answer until the world let go of the mouse (2026-12-29).
        with_buttons = []
        for world in ready.worlds():
            added = '\n'.join(new for _, new in world['edits'])
            if re.search(r"createElement\('button'\)|<button", added):
                with_buttons.append(world['slug'])
                with self.subTest(world=world['slug']):
                    self.assertRegex(added, r'exitPointerLock\s*(\?\.)?\(')
        self.assertEqual(with_buttons, ['taxi'])

    def test_the_words_of_a_world_are_fit_for_the_page(self):
        found = ready.worlds()
        for key in ('slug', 'title', 'place', 'about', 'short', 'search', 'picture'):
            self.assertEqual(len({world[key] for world in found}), len(found), key)
        for world in found:
            words = ' '.join([world['title'], world['about'], world['short'], world['search'], world['picture'], *world['typed']])
            with self.subTest(world=world['slug']):
                self.assertLessEqual(len(world['title']), 40)
                self.assertLessEqual(len(world['short']), 34)  # two lines on its card on a phone
                self.assertGreater(len(world['picture']), 30)
                self.assertNotRegex(words, r'[<>&"]')
                for dash in DASHES:
                    self.assertNotIn(dash, words)

    def test_the_button_above_the_city_counts_the_worlds(self):
        overlay = (STATIC / 'overlay.html').read_text(encoding='utf-8')
        button = re.search(r'<button id="ow-vdrop-btn"[^>]*>(.*?)<svg', overlay)[1]
        self.assertEqual(button, f'&#127922; {len(ready.worlds())} more games ')
        self.assertIn(f'**{len(ready.worlds())} more games**', (STATIC.parents[1] / 'README.md').read_text(encoding='utf-8'))

    def test_a_world_that_no_longer_fits_the_city_is_an_error(self):
        world = ready.worlds()[0]
        with self.assertRaisesRegex(ValueError, world['slug']):
            ready.build_world(world, CITY.replace(world['edits'][-1][0], '', 1))


class WorldsOnTheServer(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        init_db()
        self.db = SessionLocal()
        self.versions = Path(os.environ['VERSIONS_DIR'])
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='https://open-world.gg')

    async def asyncTearDown(self):
        await self.client.aclose()
        self.db.close()

    def rows(self):
        self.db.expire_all()
        return {row.id: (row.session_id, row.user_id, row.file_path, row.share_slug, row.is_published, row.publish_title, row.description, str(row.published_at))
                for row in self.db.query(GameVersion).all()}

    async def test_they_are_added_once_and_a_changed_one_keeps_its_address(self):
        suffix = secrets.token_hex(5)
        visitor = User(email=suffix + '@owner.invalid', username='owner' + suffix, password_hash='unused')
        self.db.add(visitor); self.db.flush()
        chat = ChatSession(user_id=visitor.id); self.db.add(chat); self.db.flush()
        own = self.versions / f'{suffix}.html'
        own.write_text('a world of a visitor')
        self.db.add(GameVersion(session_id=chat.id, user_id=visitor.id, version_number=1, description='mine', file_path=own.name, is_shared=True, share_slug=suffix))
        self.db.commit()
        main._add_worlds()
        slugs = {world['slug'] for world in ready.worlds()}
        first = self.rows()
        self.assertEqual({row[3] for row in first.values()} & slugs, slugs)
        # Nobody else's world may ever get one of these addresses, and none of these rows belongs to a visitor.
        self.assertEqual({row[1] for row in first.values() if row[3] in slugs}, {main._demo_owner(self.db).id})
        self.assertEqual(ready.add_worlds(self.db, main._demo_owner(self.db), self.versions), [])
        self.assertEqual(self.rows(), first)
        changed = [{**ready.worlds()[0], 'about': 'New words.', 'edits': [*ready.worlds()[0]['edits'], ('</html>', '<!-- new --></html>')]}, *ready.worlds()[1:]]
        with patch.object(ready, 'worlds', return_value=changed):
            self.assertEqual(ready.add_worlds(self.db, main._demo_owner(self.db), self.versions), [changed[0]['slug']])
        second = self.rows()
        self.assertEqual(set(second), set(first))
        self.assertEqual([key for key in first if first[key] != second[key]], [key for key, row in first.items() if row[3] == changed[0]['slug']])
        for key, row in first.items():
            self.assertEqual((row[2], row[3], row[7]), (second[key][2], second[key][3], second[key][7]))
        self.assertEqual(own.read_text(), 'a world of a visitor')
        self.assertEqual(list(self.versions.glob('*.new')), [])

    async def test_the_site_starts_when_a_world_is_broken(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(ready, 'FOLDER', Path(folder)):
            Path(folder, 'broken.txt').write_text('title: x\n\nnothing')
            ready.worlds.cache_clear()
            try:
                with patch('builtins.print') as said:
                    main._add_worlds()
                self.assertIn('Not added', str(said.call_args))
            finally:
                ready.worlds.cache_clear()

    async def test_new_demo_worlds_leave_them_alone(self):
        main._add_worlds()
        main._seed_store()
        shared = {row[3] for row in self.rows().values() if row[4]}
        self.assertLessEqual({world['slug'] for world in ready.worlds()}, shared)

    async def test_the_page_shows_every_world_and_each_one_opens(self):
        main._add_worlds()
        response = await self.client.get('/worlds')
        self.assertEqual(response.status_code, 200)
        page = _Document(response.text)
        pictures = {a['src']: a for tag, a in page.tags if tag == 'img'}
        links = [a.get('href') for tag, a in page.tags if tag == 'a']
        for world in ready.worlds():
            slug = world['slug']
            with self.subTest(world=slug):
                picture = pictures[f'/static/worlds/{slug}.webp']
                self.assertEqual((picture['width'], picture['height'], picture['alt']), ('640', '360', world['picture']))
                sent = await self.client.get(picture['src'])
                self.assertEqual((sent.status_code, sent.headers['content-type']), (200, 'image/webp'))
                self.assertLess(len(sent.content), 45000)
                self.assertEqual(links.count(f'/shared/{slug}'), 2)
                self.assertIn(f'/remix/{slug}', links)
                self.assertEqual((await self.client.get(f'/shared/{slug}')).status_code, 200)
                game = await self.client.get(f'/game/shared/{slug}')
                self.assertIn(f"<title>{world['title']}</title>", game.text)
                self.assertEqual((await self.client.get(f'/remix/{slug}', follow_redirects=False)).status_code, 302)
                for line in world['typed']:
                    self.assertIn(f'<li>{escape(line)}</li>', response.text)
        self.assertEqual(len(pictures), len(ready.worlds()))
        slugs = {world['slug'] for world in ready.worlds()}
        self.assertEqual({path.name for path in (STATIC / 'worlds').glob('*')}, {f'{slug}.webp' for slug in slugs} | {f'{slug}-card.jpg' for slug in slugs} | {'card.jpg'})
        store = (await self.client.get('/api/store/versions?limit=50')).json()['versions']
        self.assertLessEqual({world['title'] for world in ready.worlds()}, {row['title'] for row in store})

    async def test_the_list_of_games_shows_our_worlds_first_and_with_a_picture(self):
        main._add_worlds()
        slug = secrets.token_hex(5)
        chat = ChatSession(user_id=main._demo_owner(self.db).id); self.db.add(chat); self.db.flush()
        self.db.add(GameVersion(session_id=chat.id, version_number=1, description='mine', file_path=f'{slug}.html', is_shared=True, is_published=True,
                                share_slug=slug, published_at=datetime.now(timezone.utc)))
        self.db.commit()
        lists = {sort: (await self.client.get(f'/api/store/versions?limit=50&sort={sort}')).json()['versions'] for sort in ('picks', 'recent', 'stars')}
        ours = [world['slug'] for world in ready.worlds()]
        self.assertEqual([row['share_slug'] for row in lists['picks']][:len(ours) + 1], [*ours, slug])
        self.assertEqual(lists['recent'][0]['share_slug'], slug)
        self.assertEqual(len({frozenset(row['id'] for row in rows) for rows in lists.values()}), 1)
        for row in lists['picks']:
            expected = f"/static/worlds/{row['share_slug']}.webp" if row['share_slug'] in ours else None
            if (STATIC / 'games' / f"{row['share_slug']}.webp").is_file():
                expected = f"/static/games/{row['share_slug']}.webp"
            self.assertEqual(row['picture'], expected, row['title'])
            self.assertEqual(row['short'], next((world['short'] for world in ready.worlds() if world['slug'] == row['share_slug']), None))
        for other in ('a-game-of-a-visitor', '../worlds/dragon', 'Dragon', '', None):
            self.assertIsNone(ready.list_picture(other))
        small = [await self.client.get(f'/api/store/versions?limit=5&page={page}&sort=picks') for page in range(3)]
        self.assertEqual([row['share_slug'] for page in small for row in page.json()['versions']], [row['share_slug'] for row in lists['picks'][:15]])

    async def test_a_link_to_a_world_shows_that_world(self):
        main._add_worlds()
        pages = {f"/shared/{world['slug']}": (f"/static/worlds/{world['slug']}-card.jpg", world['picture']) for world in ready.worlds()}
        pages['/worlds'] = ('/static/worlds/card.jpg', None)
        for path, (file, words) in pages.items():
            with self.subTest(path=path):
                tags = _Document((await self.client.get(path)).text).tags
                meta = {a.get('name') or a.get('property'): a.get('content') for tag, a in tags if tag == 'meta'}
                address = PAGE.removesuffix('/worlds') + file
                self.assertEqual((meta['og:image'], meta['twitter:image'], meta['og:image:type']), (address, address, 'image/jpeg'))
                self.assertEqual((meta['og:image:width'], meta['og:image:height']), ('1200', '630'))
                self.assertTrue(meta['og:image:alt'] == meta['twitter:image:alt'] == (words or meta['og:image:alt']))
                sent = await self.client.get(file)
                self.assertEqual((sent.status_code, sent.headers['content-type']), (200, 'image/jpeg'))
                self.assertLess(len(sent.content), 120_000)
                start = re.search(rb'\xff[\xc0\xc2]\x00\x11\x08', sent.content).end()
                self.assertEqual((int.from_bytes(sent.content[start + 2:start + 4], 'big'), int.from_bytes(sent.content[start:start + 2], 'big')), (1200, 630))
        for other in ('a-world-of-a-visitor', '../worlds/dragon', 'Dragon', ''):
            self.assertIsNone(ready.share_picture(other))

    async def test_a_world_can_be_found_by_what_people_search_for(self):
        # Until January 2027 the only words on these pages were names such as "Race day", and no search ever showed one.
        main._add_worlds()
        listed = (await self.client.get('/sitemap.xml')).text
        for world in ready.worlds():
            with self.subTest(world=world['slug']):
                path, heading = f"/shared/{world['slug']}", f"{world['title']}: {world['search']}"
                self.assertRegex(world['search'], r'^free 3D [a-z ]+ game online$')
                self.assertLessEqual(len(heading), 60)
                page = (await self.client.get(path)).text
                self.assertEqual(re.findall(r'<title>(.*?)</title>', page), [heading])
                self.assertEqual(re.findall(r'<h1[^>]*>(.*?)</h1>', page), [heading])
                self.assertIn(f"<loc>{PAGE.removesuffix('/worlds')}{path}</loc>", listed)
                story = re.search(r'<noscript>.*?</noscript>', page, re.DOTALL)[0]
                for words in (heading, world['about'], *world['typed']):
                    self.assertIn(escape(words), story)
                for link in re.findall(r'href="([^"]+)"', story):
                    self.assertEqual((await self.client.get(link)).status_code, 200, link)
        for other in ('a-world-of-a-visitor', '../worlds/dragon', 'Dragon', '', None):
            self.assertIsNone(ready.page_words(other))

    async def test_the_pages_for_drivers_and_pilots_lead_to_worlds_that_open(self):
        main._add_worlds()
        for path, first, *others in (('/open-world-driving-game', 'taxi', 'race', 'stunts'), ('/flying-games', 'plane', 'dragon', 'jet'), ('/ski-game', 'ski', 'winter', 'plane', 'race')):
            page = _Document((await self.client.get(path)).text)
            links = {a['href'] for tag, a in page.tags if tag == 'a' and a.get('href', '').startswith(('/shared/', '/remix/'))}
            self.assertEqual(links, {f'/remix/{first}', *(f'/shared/{slug}' for slug in (first, *others))}, path)
            for link in sorted(links):
                self.assertEqual((await self.client.get(link, follow_redirects=False)).status_code, 200 if link.startswith('/shared/') else 302, link)

    async def test_readers_without_scripts_hear_of_the_worlds_on_the_home_page(self):
        """ChatGPT reads these words before it recommends a game, and it prefers games in which there is something to do."""
        main._add_worlds()
        block = re.search(r'<noscript>.*?</noscript>', (await self.client.get('/')).text, re.DOTALL)[0]
        links = [a['href'] for tag, a in _Document(block).tags if tag == 'a' and a['href'].startswith('/shared/')]
        self.assertGreaterEqual(len(set(links)), 6)
        for link in links:
            self.assertEqual((await self.client.get(link, follow_redirects=False)).status_code, 200, link)

    async def test_the_page_is_fit_for_search_and_can_be_reached(self):
        response = await self.client.get('/worlds')
        page = _Document(response.text)
        meta = {a.get('name') or a.get('property'): a.get('content') for tag, a in page.tags if tag == 'meta'}
        title = re.search(r'<title>(.*?)</title>', response.text)[1]
        self.assertLessEqual(len(title), 60)
        self.assertLessEqual(len(meta['description']), 155)
        self.assertEqual((meta['og:title'], meta['og:description'], meta['og:url']), (title, meta['description'], PAGE))
        self.assertIn(('link', {'rel': 'canonical', 'href': PAGE}), page.tags)
        self.assertEqual(sum(tag == 'h1' for tag, _ in page.tags), 1)
        for dash in DASHES:
            self.assertNotIn(dash, response.text)
        self.assertIn(f'<loc>{PAGE}</loc>', (await self.client.get('/sitemap.xml')).text)
        for path in ('/', '/rosebud-alternative', '/open-world-browser-games', '/ai-open-world-game-maker'):
            self.assertIn('/worlds', [a.get('href') for tag, a in _Document((await self.client.get(path)).text).tags if tag == 'a'], path)
        for tag, a in page.tags:
            href = a.get('href', '') if tag == 'a' else ''
            if href.startswith('/') and not href.startswith(('/shared/', '/remix/')):
                self.assertEqual((await self.client.get(href.split('#')[0])).status_code, 200, href)


if __name__ == '__main__':
    unittest.main()
