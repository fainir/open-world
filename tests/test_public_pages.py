"""Public marketing pages over ASGI. No account, provider or network request."""
import os
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree
import test_security  # installs the existing disposable SQLite environment first
from test_security import _Document
import httpx
from app.backend.database import init_db
from app.backend import included_ai
from app.backend.main import app
from app.backend.worlds import read_world, worlds

PAGE = 'https://open-world.gg/rosebud-alternative'
DASHES = ['–', '—', '&ndash;', '&mdash;', '&#8211;', '&#8212;', '&#x2013;', '&#x2014;']


class RosebudAlternative(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        init_db()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://open-world.gg')

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_island_entry_is_opt_in_and_has_a_fixed_destination(self):
        for path in ('/island', '/island/', '/island?next=https://example.com/&invite=private'):
            for method in ('GET', 'HEAD'):
                with self.subTest(path=path, method=method):
                    response = await self.client.request(method, path, follow_redirects=False)
                    self.assertEqual(response.status_code, 302)
                    self.assertEqual(response.headers['location'], 'https://tidefall-island.fainir2006.workers.dev/')
                    self.assertEqual(response.headers['cache-control'], 'no-store')
                    self.assertEqual(response.headers['referrer-policy'], 'no-referrer')
                    self.assertNotIn('set-cookie', response.headers)
        original = await self.client.get('/')
        self.assertEqual(original.status_code, 200)
        self.assertIn('/game/base', original.text)

    async def test_place_links_open_from_the_existing_game(self):
        home = _Document((await self.client.get('/')).text)
        for href in ('/island/resort', '/island#studio'):
            links = [a for tag, a in home.tags if tag == 'a' and a.get('href') == href]
            self.assertEqual(len(links), 1)
            self.assertEqual(links[0].get('target'), '_blank')
            self.assertIn('noopener', links[0].get('rel', '').split())
        for method in ('GET', 'HEAD'):
            for path in ('/island/resort', '/island/resort/', '/island/resort?next=https://example.com'):
                response = await self.client.request(method, path, follow_redirects=False)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.headers['location'], 'https://tidefall-island.fainir2006.workers.dev/resort/')

    async def test_campaign_links_open_the_same_public_game(self):
        for source in ('indie-hackers', 'x'):
            with self.subTest(source=source):
                entry = f'/play/from-{source}?next=https://example.com/'
                response = await self.client.get(entry)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.headers['location'], '/')
                self.assertEqual(response.headers['cache-control'], 'no-store')
                self.assertNotIn('set-cookie', response.headers)
                home = await self.client.get(entry, follow_redirects=True)
                self.assertEqual(home.status_code, 200)
                self.assertEqual(home.url.path, '/')
                self.assertIn('/game/base', home.text)

    async def test_page_has_its_own_canonical_metadata_and_required_sections(self):
        r = await self.client.get('/rosebud-alternative')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.headers['content-type'].startswith('text/html'))
        doc = _Document(r.text)
        self.assertEqual([a.get('href') for t, a in doc.tags if t == 'link' and a.get('rel') == 'canonical'], [PAGE])
        self.assertEqual([t for t, _ in doc.tags].count('h1'), 1)
        title = r.text.split('<title>', 1)[1].split('</title>', 1)[0]
        self.assertTrue(title.startswith('Rosebud AI alternative'), title)
        for key in ['description', 'og:description', 'twitter:description']:
            self.assertIn('Rosebud AI alternative', doc.meta(key)[0], key)
        self.assertEqual(doc.meta('og:title'), [title]); self.assertEqual(doc.meta('twitter:title'), [title])
        self.assertEqual(doc.meta('og:url'), [PAGE])
        self.assertEqual(doc.meta('og:image'), ['https://open-world.gg/static/og-card.png'])
        self.assertEqual(doc.meta('twitter:card'), ['summary_large_image'])
        for text in ['27 December 2026', 'Where Rosebud is stronger', 'Who should pick which',
                     'Rosebud is a trademark of its owner. OpenWorld is not affiliated with Rosebud.']:
            self.assertIn(text, r.text)

    async def test_page_and_its_new_links_contain_no_en_or_em_dashes(self):
        pages = {'page': (await self.client.get('/rosebud-alternative')).text,
                 'sitemap': (await self.client.get('/sitemap.xml')).text}
        for name, text in pages.items():
            for dash in DASHES:
                self.assertNotIn(dash, text, name)

    async def test_sitemap_lists_the_page_and_the_home_footer_links_to_it(self):
        r = await self.client.get('/sitemap.xml')
        self.assertEqual(r.status_code, 200)
        ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        locs = [e.text for e in ElementTree.fromstring(r.content).findall('s:url/s:loc', ns)]
        self.assertIn(PAGE, locs)
        self.assertEqual(len(locs), len(set(locs)))
        home = _Document((await self.client.get('/')).text)
        self.assertIn('/rosebud-alternative', [a.get('href') for t, a in home.tags if t == 'a'])

    async def test_account_aliases_are_excluded_from_search(self):
        for path in ('/account', '/account.html', '/static/account.html'):
            with self.subTest(path=path):
                response = await self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(_Document(response.text).meta('robots'), ['noindex'])
                self.assertIn('Your account and data', response.text)

        for path in ('/', '/rosebud-alternative'):
            with self.subTest(path=path):
                response = await self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn('noindex', response.headers.get('x-robots-tag', '').lower())
                directives = _Document(response.text).meta('robots')
                self.assertFalse(any('noindex' in value.lower() for value in directives))

    async def test_default_railway_host_moves_the_page_to_the_real_domain(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url='https://open-world-studio-production.up.railway.app') as client:
            with patch.dict(os.environ, {'RAILWAY_ENVIRONMENT_NAME': 'production'}):
                r = await client.get('/rosebud-alternative')
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r.headers['location'], PAGE)



GAMES_PAGE = 'https://open-world.gg/open-world-browser-games'


class OpenWorldBrowserGames(unittest.IsolatedAsyncioTestCase):
    """The page for people who search for an open world game to play in the browser."""

    async def asyncSetUp(self):
        init_db()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://open-world.gg')
        self.response = await self.client.get('/open-world-browser-games')
        self.doc = _Document(self.response.text)

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_page_can_be_indexed_under_its_own_address(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertTrue(self.response.headers['content-type'].startswith('text/html'))
        self.assertNotIn('noindex', self.response.headers.get('x-robots-tag', '').lower())
        self.assertEqual(self.doc.meta('robots'), [])
        self.assertEqual([a.get('href') for t, a in self.doc.tags if t == 'link' and a.get('rel') == 'canonical'], [GAMES_PAGE])
        self.assertEqual([t for t, _ in self.doc.tags].count('h1'), 1)
        title = self.response.text.split('<title>', 1)[1].split('</title>', 1)[0]
        self.assertTrue(title.startswith('Open world browser games'), title)
        self.assertLessEqual(len(title), 60)
        self.assertEqual(self.doc.meta('og:title'), [title])
        self.assertEqual(self.doc.meta('twitter:title'), [title])
        self.assertEqual(self.doc.meta('og:url'), [GAMES_PAGE])
        description = self.doc.meta('description')[0]
        self.assertLessEqual(len(description), 155)
        self.assertEqual(self.doc.meta('og:description'), [description])
        self.assertEqual(self.doc.meta('twitter:description'), [description])

    async def test_the_number_of_games_matches_the_table_and_every_row_is_complete(self):
        text = self.response.text
        rows = text.split('<tbody>', 1)[1].split('</tbody>', 1)[0].split('<tr>')[1:]
        title = text.split('<title>', 1)[1].split('</title>', 1)[0]
        self.assertIn(f'{len(rows)} free', title)
        self.assertIn(f'These are {len(rows)} open world games', text)
        for row in rows:
            self.assertEqual(row.count('<td data-label='), 4, row[:80])
            for label in ('What you do', 'Before you play', 'On a phone screen', 'Loaded'):
                self.assertIn(f'data-label="{label}"', row)
            href = row.split('href="', 1)[1].split('"', 1)[0]
            self.assertTrue(href == '/' or href.startswith('https://'), href)

    async def test_page_says_who_made_it_and_how_it_was_tested(self):
        for text in ('The first two, OpenWorld and Snowboardia, are ours.', 'made by us', 'We make OpenWorld and Snowboardia, and nobody paid to be listed',
                     'Tested on 26 December 2026', 'not affiliated with them'):
            self.assertIn(text, self.response.text)
        for dash in DASHES:
            self.assertNotIn(dash, self.response.text)

    async def test_visitors_and_search_engines_can_reach_it_and_go_on_to_the_game(self):
        sitemap = await self.client.get('/sitemap.xml')
        self.assertIn(f'<loc>{GAMES_PAGE}</loc>', sitemap.text)
        for path in ('/', '/rosebud-alternative'):
            links = [a.get('href') for t, a in _Document((await self.client.get(path)).text).tags if t == 'a']
            self.assertIn('/open-world-browser-games', links, path)
        buttons = [a.get('href') for t, a in self.doc.tags if t == 'a' and a.get('class') == 'button']
        self.assertEqual(buttons, ['/', '/'])
        ids = {a.get('id') for _, a in self.doc.tags if a.get('id')}
        for tag, a in self.doc.tags:
            if tag == 'a' and a.get('href', '').startswith('#'):
                self.assertIn(a['href'][1:], ids)

    async def test_default_railway_host_moves_the_page_to_the_real_domain(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url='https://open-world-studio-production.up.railway.app') as client:
            with patch.dict(os.environ, {'RAILWAY_ENVIRONMENT_NAME': 'production'}):
                r = await client.get('/open-world-browser-games')
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r.headers['location'], GAMES_PAGE)


DRIVING_PAGE = 'https://open-world.gg/open-world-driving-game'
FLYING_PAGE = 'https://open-world.gg/flying-games'
SKI_PAGE = 'https://open-world.gg/ski-game'


class _PageOfOneWorld:
    """A page for one kind of search, with one of our worlds behind its button."""

    async def asyncSetUp(self):
        init_db()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://open-world.gg')
        self.response = await self.client.get(self.path)
        self.doc = _Document(self.response.text)

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_page_can_be_indexed_under_its_own_address(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertNotIn('noindex', self.response.headers.get('x-robots-tag', '').lower())
        self.assertEqual(self.doc.meta('robots'), [])
        self.assertEqual([a.get('href') for t, a in self.doc.tags if t == 'link' and a.get('rel') == 'canonical'], [self.address])
        self.assertEqual([t for t, _ in self.doc.tags].count('h1'), 1)
        title = self.response.text.split('<title>', 1)[1].split('</title>', 1)[0]
        self.assertTrue(title.startswith(self.words), title)
        self.assertLessEqual(len(title), 60)
        description = self.doc.meta('description')[0]
        self.assertLessEqual(len(description), 155)
        for name in ('og', 'twitter'):
            self.assertEqual((self.doc.meta(name + ':title'), self.doc.meta(name + ':description')), ([title], [description]))
            self.assertEqual(self.doc.meta(name + ':image'), [f'https://open-world.gg/static/worlds/{self.world}-card.jpg'])
        self.assertEqual(self.doc.meta('og:url'), [self.address])
        for dash in DASHES:
            self.assertNotIn(dash, self.response.text)

    async def test_visitors_and_search_engines_can_reach_it_and_go_on_to_play(self):
        self.assertIn(f'<loc>{self.address}</loc>', (await self.client.get('/sitemap.xml')).text)
        for path in ('/', '/worlds', '/open-world-browser-games'):
            links = [a.get('href') for t, a in _Document((await self.client.get(path)).text).tags if t == 'a']
            self.assertIn(self.path, links, path)
        self.assertEqual([a.get('href') for t, a in self.doc.tags if t == 'a' and a.get('class') == 'button'], [f'/shared/{self.world}'] * 2)
        ids = {a.get('id') for _, a in self.doc.tags if a.get('id')}
        for tag, a in self.doc.tags:
            href = a.get('href', '') if tag == 'a' else a.get('src', '') if tag == 'img' else ''
            if href.startswith('#'):
                self.assertIn(href[1:], ids)
            elif href.startswith('/') and not href.startswith(('/shared/', '/remix/')):  # those need the worlds: tests/test_worlds.py
                self.assertEqual((await self.client.get(href, follow_redirects=False)).status_code, 200, href)

    async def test_default_railway_host_moves_the_page_to_the_real_domain(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url='https://open-world-studio-production.up.railway.app') as client:
            with patch.dict(os.environ, {'RAILWAY_ENVIRONMENT_NAME': 'production'}):
                r = await client.get(self.path)
        self.assertEqual((r.status_code, r.headers['location']), (301, self.address))


class OpenWorldDrivingGame(_PageOfOneWorld, unittest.IsolatedAsyncioTestCase):
    """The page for people who search for a game in which they can drive wherever they like."""

    path, address, words, world = '/open-world-driving-game', DRIVING_PAGE, 'Open world driving game', 'taxi'

    async def test_what_it_says_about_the_game_is_what_the_game_holds(self):
        # The speeds were driven (qa/open-world-driving-game.md); the game's list holds the same numbers, so a change there shows up here.
        game = Path('index.html').read_text(encoding='utf-8')
        listed = game.partition('const VDEFS={')[2].partition('\n};')[0]
        speeds = dict(re.findall(r"^  (\w+):\{pt:'\w+',ms:(\d+)", listed, re.M))
        self.assertIn(f'pick one of {len(speeds)}', self.response.text)
        self.assertIn('the motorbike is the quickest, then the car, the quad bike, the go-kart, the horse, the kick scooter and the bicycle. There are also a plane, a helicopter, a submarine and a skateboard.', self.response.text)
        self.assertLessEqual({'boat', 'ski', 'airplane', 'helicopter', 'submarine', 'skateboard'}, set(speeds))
        # Choosing a boat moves the player to the sea, choosing skis up into the snow (qa/check-vehicles.mjs tries all of them).
        self.assertIn('Pick a boat, and you are at the sea.', self.response.text)
        self.assertIn('Pick skis, and you stand high up in the snow with the whole city below you.', self.response.text)
        self.assertIn("if(def.pt==='water'){if(P.x<CH+50||getH(P.x,P.z)>-.8){sx=CH+80;", game)
        self.assertIn("if(def.pt==='snow'&&!isOnSnow(sx,sz)){sx=-CH-80;", game)
        order = [int(speeds[name]) for name in ('motorcycle', 'car', 'atv', 'gokart', 'horse', 'scooter', 'bike')]
        self.assertEqual(order, sorted(order, reverse=True))
        taxi = read_world(Path('app/worlds/taxi.txt'))
        code = ''.join(after for _, after in taxi['edits'])
        self.assertIn('DRIVE ON', code)
        self.assertIn("keys['KeyZ']", code)
        self.assertEqual(('We typed seven wishes' in self.response.text, len(taxi['typed'])), (True, 7))


class FlyingGames(_PageOfOneWorld, unittest.IsolatedAsyncioTestCase):
    """The page for people who search for a flying game that starts at once."""

    path, address, words, world = '/flying-games', FLYING_PAGE, 'Free flying and plane games online', 'plane'

    async def test_what_it_says_about_the_game_is_what_the_game_holds(self):
        # Flown and measured: qa/flying-games.md.
        game, page = Path('index.html').read_text(encoding='utf-8'), self.response.text
        listed = game.partition('const VDEFS={')[2].partition('\n};')[0]
        speeds = dict(re.findall(r"^  (\w+):\{pt:'\w+',ms:(\d+)", listed, re.M))
        self.assertIn(f'The city has {len(speeds)} vehicles in its list, and four of them fly', page)
        order = [int(speeds[name]) for name in ('airplane', 'helicopter', 'paraglider')]
        self.assertEqual((order, order[0]), (sorted(order, reverse=True), 2 * order[1]))
        plane = read_world(Path('app/worlds/plane.txt'))
        code = ''.join(after for _, after in plane['edits'])
        self.assertIn('43 rings', page)
        self.assertIn('43 glowing rings', plane['about'])
        self.assertIn("keys['mouse0']", code)  # a click, and SHOOT on a phone: the barrel roll
        self.assertEqual(('We typed eleven wishes' in page, len(plane['typed'])), (True, 11))
        self.assertIn('One of them was "it is too hard for me"', page)
        self.assertTrue(any('it is too hard for me' in line for line in plane['typed']))


class SkiGame(_PageOfOneWorld, unittest.IsolatedAsyncioTestCase):
    """The page for people who search for a ski game that starts at once."""

    path, address, words, world = '/ski-game', SKI_PAGE, 'Free 3D ski game online', 'ski'

    async def test_what_it_says_about_the_game_is_what_the_game_holds(self):
        # Ridden and measured: qa/ski-game.md.
        game, page = Path('index.html').read_text(encoding='utf-8'), self.response.text
        listed = game.partition('const VDEFS={')[2].partition('\n};')[0]
        self.assertIn(f"you can choose from {len(re.findall(r'^  (?:[a-z]+):.pt:', listed, re.M))}", page)
        ski = read_world(Path('app/worlds/ski.txt'))
        code = ''.join(after for _, after in ski['edits'])
        for words in ('34 gates', 'six ski jumps'):
            self.assertIn(words, page)
            self.assertIn(words, ski['about'])
        self.assertIn('A gate that you miss costs three seconds, a trick in the air gives 200 points', page)
        self.assertRegex(code, r'skiPenalty\+=3')
        self.assertNotIn('stays in your browser', page)  # a shared world forgets everything when its page is loaded again
        for words in ('TIME ', 'GATES ', 'TRICKS ', 'LONGEST FLIGHT ', 'to ski again'):  # the card at the finish
            self.assertIn(words, code)
        numbers = ('', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen',
                   'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen')
        self.assertIn(f"We typed {numbers[len(ski['typed'])]} wishes for this world", page)


MAKER_PAGE = 'https://open-world.gg/ai-open-world-game-maker'


class WorldMaker(unittest.IsolatedAsyncioTestCase):
    """The page for people who want to make an open world with AI, and its way into the studio."""

    async def asyncSetUp(self):
        init_db()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://open-world.gg')
        self.response = await self.client.get('/ai-open-world-game-maker')
        self.doc = _Document(self.response.text)

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_page_can_be_indexed_under_its_own_address(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertTrue(self.response.headers['content-type'].startswith('text/html'))
        self.assertNotIn('noindex', self.response.headers.get('x-robots-tag', '').lower())
        self.assertEqual(self.doc.meta('robots'), [])
        self.assertEqual([a.get('href') for t, a in self.doc.tags if t == 'link' and a.get('rel') == 'canonical'], [MAKER_PAGE])
        self.assertEqual([t for t, _ in self.doc.tags].count('h1'), 1)
        title = self.response.text.split('<title>', 1)[1].split('</title>', 1)[0]
        self.assertTrue(title.startswith('AI open world game maker'), title)
        self.assertLessEqual(len(title), 60)
        self.assertEqual(self.doc.meta('og:title'), [title])
        self.assertEqual(self.doc.meta('twitter:title'), [title])
        self.assertEqual(self.doc.meta('og:url'), [MAKER_PAGE])
        description = self.doc.meta('description')[0]
        self.assertLessEqual(len(description), 155)
        self.assertEqual(self.doc.meta('og:description'), [description])
        self.assertEqual(self.doc.meta('twitter:description'), [description])

    async def test_page_says_what_it_cannot_do_and_who_made_the_comparison(self):
        for text in ('A new map from nothing.', "OpenWorld can't do that.", 'made by us', 'nobody paid to be listed',
                     'Checked on 27 December 2026', 'not affiliated with them', 'We did not install it.'):
            self.assertIn(text, self.response.text)
        for dash in DASHES:
            self.assertNotIn(dash, self.response.text)
        rows = self.response.text.split('<tbody>', 1)[1].split('</tbody>', 1)[0].split('<tr>')[1:]
        self.assertEqual(len(rows), 6)
        for row in rows:
            for label in ('What you get', 'Before your first world', 'What is free'):
                self.assertEqual(row.count(f'data-label="{label}"'), 1, row[:80])
            href = row.split('href="', 1)[1].split('"', 1)[0]
            self.assertTrue(href == '#make' or href.startswith('https://'), href)

    async def test_the_free_tries_it_promises_are_the_ones_the_server_gives(self):
        self.assertEqual(included_ai.ACTOR_LIMIT, 2)
        self.assertIn('You get two free tries in 24 hours', self.response.text)
        self.assertIn('two AI changes in 24 hours', self.response.text)

    async def test_the_wish_reaches_the_studio_without_standing_in_an_address(self):
        boxes = [a for t, a in self.doc.tags if t == 'textarea']
        self.assertEqual([a.get('id') for a in boxes], ['wish'])
        self.assertNotIn('name', boxes[0])
        self.assertIn('wish', [a.get('for') for t, a in self.doc.tags if t == 'label'])
        script = (await self.client.get('/static/js/maker.js')).text
        studio = (await self.client.get('/')).text
        self.assertIn("sessionStorage.setItem('ow_wish', wish)", script)
        self.assertIn("location.href = '/?preview=base';", script)
        self.assertIn("basePreview?readStore(sessionStorage,'ow_wish'):null", studio)
        # It leaves the storage before it is sent, so a reload does not send it again.
        start = studio.split('function startWaitingWish(){', 1)[1].split('\n}', 1)[0]
        self.assertLess(start.index("writeStore(sessionStorage,'ow_wish',null)"), start.index('sendMessage()'))
        ideas = [a['data-wish'] for t, a in self.doc.tags if t == 'button' and a.get('data-wish')]
        self.assertEqual(len(ideas), 5)
        for idea in ideas:
            self.assertTrue(20 < len(idea) <= 2000, idea)

    async def test_every_picture_loads_and_says_what_it_shows(self):
        pictures = [a for t, a in self.doc.tags if t == 'img']
        self.assertEqual(len(pictures), 4)
        for a in pictures:
            self.assertGreater(len(a.get('alt', '')), 20, a['src'])
            r = await self.client.get(a['src'])
            self.assertEqual((r.status_code, r.headers['content-type']), (200, 'image/webp'), a['src'])
            self.assertLess(len(r.content), 60000, a['src'])

    async def test_visitors_and_search_engines_can_reach_it(self):
        self.assertIn(f'<loc>{MAKER_PAGE}</loc>', (await self.client.get('/sitemap.xml')).text)
        for path in ('/', '/rosebud-alternative', '/open-world-browser-games'):
            links = [a.get('href') for t, a in _Document((await self.client.get(path)).text).tags if t == 'a']
            self.assertIn('/ai-open-world-game-maker', links, path)
        ids = {a.get('id') for _, a in self.doc.tags if a.get('id')}
        for tag, a in self.doc.tags:
            href = a.get('href', '') if tag == 'a' else ''
            if href.startswith('#'):
                self.assertIn(href[1:], ids)
            elif href.startswith('/'):
                self.assertEqual((await self.client.get(href.split('#')[0])).status_code, 200, href)

    async def test_default_railway_host_moves_the_page_to_the_real_domain(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url='https://open-world-studio-production.up.railway.app') as client:
            with patch.dict(os.environ, {'RAILWAY_ENVIRONMENT_NAME': 'production'}):
                r = await client.get('/ai-open-world-game-maker')
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r.headers['location'], MAKER_PAGE)


class _Names(HTMLParser):
    """Text of every link and button, which field has a label, and the words for readers without scripts."""
    def __init__(self, text):
        super().__init__(); self.open = []; self.controls = []; self.labels = set(); self.fields = []; self.noscript = ''; self.inside = False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'noscript': self.inside = True
        if tag == 'label' and a.get('for'): self.labels.add(a['for'])
        if tag in ('input', 'select', 'textarea') and a.get('type') != 'hidden': self.fields.append(a)
        if tag in ('a', 'button'): self.open.append([a, ''])

    def handle_endtag(self, tag):
        if tag == 'noscript': self.inside = False
        if tag in ('a', 'button') and self.open: self.controls.append(self.open.pop())

    def handle_data(self, data):
        if self.inside: self.noscript += data
        for item in self.open: item[1] += data


class HomePage(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        init_db()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://open-world.gg')

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_the_tab_icon_is_square_and_served(self):
        doc = _Document((await self.client.get('/')).text)
        icons = [a['href'] for tag, a in doc.tags if tag == 'link' and 'icon' in a.get('rel', '')]
        self.assertEqual(icons, ['/static/icon-192.png', '/static/icon.svg', '/static/icon-192.png'])
        for href in icons:
            r = await self.client.get(href)
            self.assertEqual(r.status_code, 200, href); self.assertTrue(r.headers['content-type'].startswith('image/'), href)
        png = (await self.client.get('/static/icon-192.png')).content
        self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual((int.from_bytes(png[16:20], 'big'), int.from_bytes(png[20:24], 'big')), (192, 192))
        # Pages that name no icon, such as a shared game, are covered by the address browsers try on their own.
        r = await self.client.get('/favicon.ico', follow_redirects=False)
        self.assertEqual((r.status_code, r.content[:4]), (200, b'\0\0\1\0'))

    async def test_the_search_result_says_what_players_look_for(self):
        text = (await self.client.get('/')).text
        doc, title = _Document(text), text.split('<title>', 1)[1].split('</title>', 1)[0]
        self.assertEqual(title, 'Open World - free 3D game in your browser, no download')
        description = doc.meta('description')[0]
        self.assertLessEqual(len(description), 155)
        self.assertTrue(description.startswith('Play a free 3D open world in your browser'), description)

    async def test_readers_get_one_heading_and_a_name_for_every_control(self):
        text = (await self.client.get('/')).text
        self.assertEqual(text.count('<h1'), 1)
        self.assertIn('<h1 class="ow-for-readers">OpenWorld, a free 3D open world game in your browser</h1>', text)
        page = _Names(text[:text.index('<script id="ow-overlay-script">')])
        self.assertGreater(len(page.controls), 40); self.assertGreater(len(page.fields), 8)
        for a, words in page.controls:
            self.assertTrue((a.get('aria-label') or a.get('title') or words).strip(' \n\u00d7'), a)
        for a in page.fields:
            self.assertTrue(a.get('aria-label') or a.get('id') in page.labels, a)

    async def test_without_a_script_the_page_still_says_what_the_game_is(self):
        text = (await self.client.get('/')).text
        words = _Names(text).noscript
        for fact in ('free 3D open world game', 'without an account', '25 vehicles', '29 mini games and rides', f'{len(worlds())} ready worlds', 'private version', 'Playing is free'):
            self.assertIn(fact, words)
        for dash in DASHES: self.assertNotIn(dash, words)
        block = text[text.index('<noscript>'):text.index('</noscript>')]
        for tag, a in _Document(block).tags:
            if tag == 'a' and a['href'].startswith('/') and not a['href'].startswith('/shared/'):  # those need the worlds: tests/test_worlds.py
                self.assertEqual((await self.client.get(a['href'], follow_redirects=False)).status_code, 200, a['href'])

    async def test_pages_ask_for_https_and_load_no_plugins(self):
        for path in ('/', '/contact', '/terms', '/privacy', '/account', '/rosebud-alternative', '/open-world-browser-games', '/open-world-driving-game', '/flying-games', '/ski-game', '/ai-open-world-game-maker', '/worlds', '/api/store'):
            headers = (await self.client.get(path)).headers
            self.assertEqual(headers['strict-transport-security'], 'max-age=31536000', path)
            self.assertIn("object-src 'none'; base-uri 'self'", headers['content-security-policy'], path)


if __name__ == '__main__': unittest.main(verbosity=2)
