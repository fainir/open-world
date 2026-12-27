from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import unittest

from app.backend.game_security import game_response
from app.backend.quick_start import (CLONE, COPY, FIRST_ROUND, FULL, IMPORTS, LARGE_FIRST, SHAPES, SMALL, THREE,
                                     UNDRAWN_ROUND, with_quick_start)

GAME = Path('index.html').read_text(encoding='utf-8')
EARLY = re.compile(r'<link rel="modulepreload" crossorigin href="([^"]+)">')


class QuickStartTests(unittest.TestCase):
    def test_the_two_files_are_asked_for_at_once_and_only_after_the_map_that_names_them(self):
        html = with_quick_start(GAME)
        map_at, end = re.search(r'<script type="importmap">\n(.*?)\n</script>', html, re.S).span()
        self.assertEqual(html.count('importmap'), 1)
        names = json.loads(html[html.index('\n', map_at):html.index('\n</script>', map_at)])['imports']
        self.assertEqual(names, {'three': SMALL, 'three/addons/': THREE + 'examples/jsm/'})
        self.assertEqual(EARLY.findall(html), [names['three'], names['three/addons/'] + SHAPES.removeprefix('examples/jsm/')])
        self.assertLess(end, html.index('modulepreload'))
        self.assertLess(html.rindex('modulepreload'), html.index('<meta charset'))
        self.assertLess(html.index('</head>'), html.index('<script type="module"'))

    def test_nothing_else_in_the_game_is_touched(self):
        early = ''.join(f'<link rel="modulepreload" crossorigin href="{href}">\n' for href in (SMALL, THREE + SHAPES))
        for city in (True, False):
            back = with_quick_start(GAME, city=city).replace(IMPORTS.replace(FULL, SMALL) + early, '', 1)
            back = back.replace(COPY, CLONE, 1).replace(UNDRAWN_ROUND, FIRST_ROUND, 1)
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

    def test_a_game_that_is_built_differently_is_sent_as_it_is(self):
        for game in ('<html><head>\n</head><body>Another game</body></html>',
                     GAME.replace(IMPORTS, '').replace(CLONE, 'const g=other;').replace(FIRST_ROUND, '\n')):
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
        self.assertEqual(EARLY.findall(html)[0], FULL)

    def test_a_game_that_asks_for_class_names_gets_the_file_that_has_them(self):
        for line in ("if(o.constructor.name==='Mesh')paint(o);", "const {constructor:{name}}=o;", "o['constructor'].name", 'same(THREE.Mesh.name)'):
            html = with_quick_start(GAME.replace('</body>', f'<script>{line}</script></body>'))
            self.assertNotIn(SMALL, html, line)
            self.assertEqual(EARLY.findall(html)[0], FULL)
        # Its own classes are no reason: the city has some as well.
        self.assertIn('constructor(', GAME)
        self.assertIn(SMALL, with_quick_start(GAME))

    def test_a_map_behind_the_game_is_left_where_it_is(self):
        late = GAME.replace(IMPORTS, '', 1).replace('</body>', IMPORTS + '</body>', 1)
        self.assertNotIn('modulepreload', with_quick_start(late))
        self.assertIn(IMPORTS, with_quick_start(late))


if __name__ == '__main__':
    unittest.main()
