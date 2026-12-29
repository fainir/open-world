from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.backend import worlds
from app.backend.game_security import game_response
from app.backend.high_sun import AFTER, BEFORE, sun_above_the_player

GAME = Path('index.html').read_text(encoding='utf-8')
OLDER = GAME.replace(AFTER, BEFORE, 1)  # the city on the live server and every world that was saved before


class HighSunTests(unittest.TestCase):
    # What the line does is tried in a browser: qa/check-high-sun.mjs.
    def test_an_older_game_gets_the_line_of_the_game_in_this_repository(self):
        self.assertEqual((OLDER.count(BEFORE), GAME.count(BEFORE), GAME.count(AFTER)), (1, 0, 1))
        self.assertEqual(sun_above_the_player(OLDER), GAME)
        self.assertEqual(sun_above_the_player(GAME), GAME)

    def test_every_game_the_site_sends_has_it_once_and_the_file_stays_as_it_is(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / 'world.html'
            file.write_text(OLDER, encoding='utf-8')
            for page, options in (('home', dict(base_demo=True, autoplay=True, guide=True)),
                                  ('published demo', dict(base_demo=True)), ('saved or shared world', {})):
                with self.subTest(page=page):
                    html = game_response(file, **options).body.decode()
                    self.assertEqual((html.count(BEFORE), html.count(AFTER)), (0, 1))
            self.assertEqual(file.read_text(encoding='utf-8'), OLDER)

    def test_a_world_with_its_own_sun_keeps_it(self):
        own = OLDER.replace(BEFORE, 'sun.position.set(P.x,900,P.z);sun.target.position.copy(P);', 1)
        self.assertEqual(sun_above_the_player(own), own)

    def test_no_ready_made_world_puts_the_old_line_back(self):
        for world in worlds.worlds():
            with self.subTest(world=world['slug']):
                html = worlds.build_world(world, GAME)
                # The ski race also lights its start picture, high up on the mountain.
                self.assertEqual((html.count(BEFORE), html.count(AFTER)), (0, 2 if world['slug'] == 'ski' else 1))


if __name__ == '__main__':
    unittest.main()
