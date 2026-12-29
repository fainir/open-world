from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.backend import worlds
from app.backend.game_security import game_response
from app.backend.vehicle_starts import PIECES, vehicles_where_they_work

GAME = Path('index.html').read_text(encoding='utf-8')
# The city on the live server and every world that was saved before the repair still have the old lines.
OLDER = GAME
for before, after in PIECES:
    OLDER = OLDER.replace(after, before, 1)


class VehicleStartsTests(unittest.TestCase):
    # What the lines do is tried in a browser: qa/check-vehicles.mjs.
    def test_an_older_game_gets_the_lines_of_the_game_in_this_repository(self):
        self.assertEqual([OLDER.count(before) for before, _ in PIECES], [1] * len(PIECES))
        self.assertEqual(vehicles_where_they_work(OLDER), GAME)

    def test_a_game_that_has_them_is_left_alone(self):
        self.assertEqual([GAME.count(after) for _, after in PIECES], [1] * len(PIECES))
        self.assertEqual(vehicles_where_they_work(GAME), GAME)

    def test_every_game_the_site_sends_has_them_once_and_the_file_stays_as_it_is(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / 'world.html'
            file.write_text(OLDER, encoding='utf-8')
            for page, options in (('home', dict(base_demo=True, autoplay=True, guide=True)),
                                  ('published demo', dict(base_demo=True)), ('saved or shared world', {})):
                with self.subTest(page=page):
                    html = game_response(file, **options).body.decode()
                    self.assertEqual([html.count(after) for _, after in PIECES], [1] * len(PIECES))
            self.assertEqual(file.read_text(encoding='utf-8'), OLDER)

    def test_a_world_with_its_own_line_keeps_it(self):
        snow = next(at for at, (before, _) in enumerate(PIECES) if "def.pt==='snow'" in before)
        own = OLDER.replace(PIECES[snow][0], "  if(def.pt==='snow'){sx=0;sz=0}", 1)
        html = vehicles_where_they_work(own)
        self.assertIn("  if(def.pt==='snow'){sx=0;sz=0}", html)
        self.assertEqual([html.count(after) for _, after in PIECES], [int(at != snow) for at in range(len(PIECES))])

    def test_no_ready_made_world_puts_an_old_line_back(self):
        # The offline packages for game portals are built without the server.
        for world in worlds.worlds():
            with self.subTest(world=world['slug']):
                html = worlds.build_world(world, GAME)
                self.assertTrue(vehicles_where_they_work(html) == html)


if __name__ == '__main__':
    unittest.main()
