from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import unittest

from app.backend.game_security import game_response
from app.backend.quick_start import (CLONE, COPY, END, FIRST_ROUND, FULL, IMPORTS, LARGE_FIRST, LIBRARY, SHAPES, SMALL, THREE,
                                     UNDRAWN_ROUND, WITH_NAMES, with_quick_start)

GAME = Path('index.html').read_text(encoding='utf-8')
EARLY = re.compile(r'<link rel="modulepreload" crossorigin href="([^"]+)">')


class QuickStartTests(unittest.TestCase):
    def test_the_two_files_are_asked_for_at_once_and_only_after_the_map_that_names_them(self):
        html = with_quick_start(GAME)
        map_at, end = re.search(r'<script type="importmap">\n(.*?)\n</script>', html, re.S).span()
        self.assertEqual(html.count('importmap'), 1)
        names = json.loads(html[html.index('\n', map_at):html.index('\n</script>', map_at)])['imports']
        self.assertEqual(names, {'three': SMALL, 'three/addons/': THREE + 'examples/jsm/'})
        # The small file, the full one and the addons must be the same version.
        self.assertEqual(SMALL, FULL.removesuffix('.js') + '.min.js')
        self.assertTrue(FULL.startswith(THREE))
        self.assertEqual(EARLY.findall(html), [names['three'], names['three/addons/'] + SHAPES.removeprefix('examples/jsm/')])
        self.assertLess(end, html.index('modulepreload'))
        self.assertLess(html.rindex('modulepreload'), html.index('<meta charset'))
        self.assertLess(html.index('</head>'), html.index('<script type="module"'))

    def test_nothing_else_in_the_game_is_touched(self):
        early = ''.join(f'<link rel="modulepreload" crossorigin href="{href}">\n' for href in (SMALL, THREE + SHAPES))
        for city in (True, False):
            back = with_quick_start(GAME, city=city).replace(IMPORTS.replace(FULL, SMALL) + early, '', 1)
            back = back.replace(COPY, CLONE, 1).replace(UNDRAWN_ROUND, FIRST_ROUND, 1).replace(WITH_NAMES, LIBRARY, 1).replace(LARGE_FIRST, '', 1)
            self.assertEqual(back, GAME.replace(IMPORTS, '', 1))

    def test_every_game_the_site_sends_starts_quicker_and_the_file_stays_as_it_is(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / 'world.html'
            file.write_text(GAME, encoding='utf-8')
            home = game_response(file, base_demo=True, autoplay=True, guide=True).body.decode()
            changed = game_response(file).body.decode()
            self.assertEqual(file.read_text(encoding='utf-8'), GAME)
        for html in (home, changed):
            self.assertIn(COPY, html)
            self.assertEqual(html.count(SMALL), 2)
            self.assertNotIn(FULL, html)
            # Nothing may load before the map: a browser may then ignore the map, and the game would not start.
            self.assertLess(html.index('importmap'), html.index('modulepreload'))
        # A changed world may draw or copy something just once as it starts. Only the known city
        # leaves its first picture out and shows large things first.
        self.assertIn(UNDRAWN_ROUND, home)
        self.assertNotIn(UNDRAWN_ROUND, changed)
        self.assertIn(FIRST_ROUND, changed)
        self.assertTrue(home.index('startGame(false);\n') < home.index(LARGE_FIRST) < home.rindex('</script>'))
        self.assertNotIn(LARGE_FIRST, changed)

    def test_a_world_that_was_approved_as_the_city_is_sent_like_a_changed_one(self):
        # An approved suggestion stands at the city's address. It may draw its map once, in a function that the
        # loop of the city calls, so neither the address nor the loop says that this is the known city.
        called = 'function updateNPCs(dt){\n'
        self.assertEqual(GAME.count(called), 1)
        with TemporaryDirectory() as directory:
            file = Path(directory) / 'base.html'
            file.write_text(GAME.replace(called, called + '  if(!mapDrawn)drawMap();\n', 1), encoding='utf-8')
            html = game_response(file, base_demo=True, autoplay=True, guide=True).body.decode()
        self.assertIn('cityPlayGuide.update();\n', html)
        self.assertIn(COPY, html)
        self.assertIn(FIRST_ROUND, html)
        self.assertNotIn(UNDRAWN_ROUND, html)
        self.assertNotIn(LARGE_FIRST, html)

    def test_a_game_that_is_built_differently_is_sent_as_it_is(self):
        for game in ('<html><head>\n</head><body>Another game</body></html>',
                     GAME.replace(IMPORTS, '').replace(CLONE, 'const g=other;').replace(FIRST_ROUND, '\n').replace(END, '</script>')):
            self.assertEqual(with_quick_start(game, city=True), game)

    def test_a_text_that_stands_there_twice_is_left_alone(self):
        for known, quicker in ((CLONE, COPY), (FIRST_ROUND, UNDRAWN_ROUND)):
            html = with_quick_start(GAME.replace('</body>', known + '</body>'), city=True)
            self.assertNotIn(quicker, html)
            self.assertEqual(html.count(known), 2)
        another = GAME.replace('</body>', '<script type="importmap">{"imports":{}}</script></body>')
        self.assertNotIn('modulepreload', with_quick_start(another))
        self.assertIn(IMPORTS, with_quick_start(another))

    def test_a_game_that_names_the_full_file_itself_never_gets_a_second_copy(self):
        html = with_quick_start(GAME.replace('</body>', f'<script>const same="{FULL}"</script></body>'))
        self.assertNotIn(SMALL, html)
        self.assertNotIn(WITH_NAMES, html)
        self.assertEqual(EARLY.findall(html)[0], FULL)

    def test_the_classes_of_the_small_file_get_their_names_back_before_the_game_runs(self):
        html = with_quick_start(GAME)
        self.assertEqual(html.count(WITH_NAMES), 1)
        self.assertTrue(html[html.index('<script type="module">\n'):].startswith('<script type="module">\n' + WITH_NAMES))
        # A second place that loads the library could come first and ask for a name: it gets the full file.
        for second in ("import {Mesh} from 'three';", 'import * as T from "three";', "import('three')"):
            html = with_quick_start(GAME.replace('</body>', f'<script type="module">{second}</script></body>'))
            self.assertNotIn(SMALL, html, second)
            self.assertNotIn(WITH_NAMES, html)
            self.assertEqual(EARLY.findall(html)[0], FULL)

    def test_a_map_behind_the_game_is_left_where_it_is(self):
        late = GAME.replace(IMPORTS, '', 1).replace('</body>', IMPORTS + '</body>', 1)
        self.assertNotIn('modulepreload', with_quick_start(late))
        self.assertIn(IMPORTS, with_quick_start(late))


if __name__ == '__main__':
    unittest.main()
