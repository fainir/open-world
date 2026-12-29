from pathlib import Path
from tempfile import TemporaryDirectory
import re
import unittest

from app.backend import worlds
from app.backend.game_security import game_response
from app.backend.painted_streets import AFTER, BEFORE, streets_between_the_houses
from app.backend.wish_start import PLACES, known_start

GAME = Path('index.html').read_text(encoding='utf-8')
OLDER = GAME.replace(AFTER, BEFORE, 1)  # the city on the live server and every world that was saved before


class PaintedStreetsTests(unittest.TestCase):
    # Whether the paint meets the gaps between the houses is looked at in a browser: qa/check-painted-streets.mjs.
    def test_an_older_game_gets_the_line_of_the_game_in_this_repository(self):
        self.assertEqual((OLDER.count(BEFORE), GAME.count(BEFORE), GAME.count(AFTER)), (1, 0, 1))
        self.assertEqual(streets_between_the_houses(OLDER), GAME)
        self.assertEqual(streets_between_the_houses(GAME), GAME)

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

    def test_a_world_with_its_own_ground_keeps_it(self):
        own = OLDER.replace(BEFORE, 'cTex.repeat.set(8,8);\n', 1)
        self.assertEqual(streets_between_the_houses(own), own)

    def test_no_ready_made_world_puts_the_old_line_back(self):
        for world in worlds.worlds():
            with self.subTest(world=world['slug']):
                self.assertNotIn(BEFORE, worlds.build_world(world, GAME))

    def test_the_taxi_and_its_first_passengers_wait_on_a_street(self):
        # They stood on an empty square: the wrong paint was the only street there.
        taxi = next(world for world in worlds.worlds() if world['slug'] == 'taxi')
        code = '\n'.join(new for _, new in taxi['edits'])
        # Not only from exactly there: a key held during the click has moved the player some millimetres already.
        pulls_out = re.search(r'if\(Math\.hypot\(P\.x\+(\d+),P\.z-(\d+)\)<2\)P\.set\((-\d+),P\.y,(\d+)\);', code)
        self.assertIsNotNone(pulls_out, 'from the square onto the street')
        west, south, x, street = map(int, pulls_out.groups())
        waits = re.findall(rf"(?:taxiCar\.mesh\.position|P)\.set\({x},getH\({x},{street}\),{street}\)|x:{x},y:0,z:{street},|spawnV\('car',{x},{street}|trafficPlace\(c,{x},{street}|taxiPlaceStop\(taxiS\.pick,{x - 48},{street}\)", code)
        self.assertEqual(len(waits), 8, 'the taxi, PLAY AGAIN, the other cars and the first circle')
        half, block, wide = map(int, re.search(r'CH=(\d+),BK=(\d+),ST=(\d+)', GAME).groups())
        self.assertEqual((street + half) % block, wide / 4, 'the right-hand lane of a street, on the way west')
        # The start itself stays a place that the server knows: whoever adds a castle on the meadow starts in front of it, in the taxi.
        self.assertEqual((-west, south), PLACES['city'][0][:2])
        self.assertEqual(known_start(worlds.build_world(taxi, GAME)), 'city')


if __name__ == '__main__':
    unittest.main()
