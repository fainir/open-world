from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.backend import worlds
from app.backend.game_security import game_response
from app.backend.short_clicks import AFTER, BEFORE, short_clicks_count

GAME = Path('index.html').read_text(encoding='utf-8')
OLDER = GAME.replace(AFTER, BEFORE, 1)  # the city on the live server and every world that was saved before


class ShortClicksTests(unittest.TestCase):
    # What the lines do is tried in a browser: qa/check-trackpad-tap.mjs.
    def test_an_older_game_gets_the_lines_of_the_game_in_this_repository(self):
        self.assertEqual((OLDER.count(BEFORE), GAME.count(BEFORE), GAME.count(AFTER)), (1, 0, 1))
        self.assertEqual(short_clicks_count(OLDER), GAME)
        self.assertEqual(short_clicks_count(GAME), GAME)

    def test_every_game_the_site_sends_has_them_once_and_the_file_stays_as_it_is(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / 'world.html'
            file.write_text(OLDER, encoding='utf-8')
            for page, options in (('home', dict(base_demo=True, autoplay=True, guide=True)),
                                  ('published demo', dict(base_demo=True)), ('saved or shared world', {})):
                with self.subTest(page=page):
                    html = game_response(file, **options).body.decode()
                    self.assertEqual((html.count(BEFORE), html.count(AFTER)), (0, 1))
            self.assertEqual(file.read_text(encoding='utf-8'), OLDER)

    def test_a_world_with_its_own_line_keeps_it(self):
        own = OLDER.replace("document.addEventListener('mouseup',", "scene.userData.mine=1;document.addEventListener('mouseup',", 1)
        self.assertEqual(short_clicks_count(own), own)

    def test_no_ready_made_world_puts_the_old_lines_back(self):
        for world in worlds.worlds():
            with self.subTest(world=world['slug']):
                html = worlds.build_world(world, GAME)
                self.assertEqual((html.count(BEFORE), html.count(AFTER)), (0, 1))


if __name__ == '__main__':
    unittest.main()
