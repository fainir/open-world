"""A changed game starts in front of the wish: the answer names the place, the server moves the player."""
import re
import tempfile
import unittest
from pathlib import Path

from app.backend import agent
from app.backend.game_security import game_response
from app.backend.wish_start import FINDER, MARK, PLACES, START, known_start, looks_for_the_wish, start_lines, with_start, without_start

GAME = (Path(__file__).parents[1] / 'index.html').read_text(encoding='utf-8')
NAMES = ('air', *PLACES)


def starting(place, mark=MARK):
    return GAME.replace(START, start_lines(place) + mark)


class WishStart(unittest.TestCase):
    def test_the_named_place_becomes_the_start_from_every_other_start(self):
        for now in NAMES:
            for mark in ('', MARK):
                for named in PLACES:
                    with self.subTest(now=now, mark=mark, named=named):
                        self.assertEqual(with_start(starting(now, mark), f'<start>{named}</start>\n<<<SEARCH\n'), starting(named))

    def test_an_answer_that_names_no_place_keeps_the_start_and_the_game_looks_for_the_wish(self):
        for answer in ('', '<<<SEARCH\nx\n===\ny\n>>>SEARCH', '<start>same</start>', '<start>harbor</start>', '<start></start>'):
            for now in NAMES:
                for mark in ('', MARK):
                    self.assertEqual(with_start(starting(now, mark), answer), starting(now), (answer, now))

    def test_up_in_the_air_again_stays_there_although_something_stands_on_the_meadow(self):
        self.assertEqual(with_start(starting('meadow'), '<start>air</start>'), GAME)
        self.assertEqual(with_start(GAME, '<start>air</start>'), starting('air'))

    def test_a_start_that_an_answer_or_a_player_wrote_is_never_touched(self):
        weapon = "  currentWeapon='minigun';\n"
        self.assertEqual(GAME.count(weapon), 1)
        for change, game in (('another place', GAME.replace(START, start_lines('beach').replace('785', '690'))),
                             ('another height', GAME.replace('getH(-CH-60,0)+100,0)', 'getH(-CH-60,0)+400,0)')),
                             ('another city', GAME.replace('CH=750,', 'CH=1500,')),
                             ('a ride', GAME.replace(weapon, weapon + '  mountVehicle(vehicles[0]);\n')),
                             ('another game', '<!doctype html><script>const CH=750;function startGame(){}</script>')):
            with self.subTest(change=change):
                self.assertNotEqual(game, GAME)
                self.assertIsNone(known_start(game))
                self.assertEqual(with_start(game, '<start>meadow</start>'), game)

    def test_the_place_is_read_the_way_a_model_may_write_it(self):
        for text in ('<start>beach</start>', ' <start> Beach </start>', '<START>the beach</START>', '<start>beach (x=785, z=-460)</start>', 'Here it is.\n<start>beach</start>'):
            self.assertEqual(with_start(GAME, text), starting('beach'), text)

    def test_the_numbers_are_the_ones_that_the_model_is_told(self):
        told = {name: (int(x), int(z), yaw) for name, x, z, yaw in re.findall(r'^- The (\w+)(?: \(.*?\))?: start at x=(-?\d+), z=(-?\d+) with `yaw=([^`]+)`', agent.PLACES, re.M)}
        self.assertEqual(told, {name: start for name, (start, _, _) in PLACES.items()})
        for name, ((x, z, _), (x0, x1, z0, z1), (a, b, c, d)) in PLACES.items():
            with self.subTest(place=name):
                line = next(line for line in agent.PLACES.split('\n') if line.startswith(f'- The {name}'))
                free = [int(n) for n in re.search(r'ahead: .*?x from (-?\d+) to (-?\d+), z from (-?\d+) to (-?\d+)', line).groups()]
                self.assertTrue(x0 <= min(free[:2]) and max(free[:2]) <= x1 and z0 <= min(free[2:]) and max(free[2:]) <= z1, 'what is built on the free ground is found')
                self.assertTrue(a <= x <= b and c <= z <= d, 'the usual place is one of those where the player may stand')
                self.assertIn(f'`<start>{name}</start>`', agent.CITY_START)

    def test_only_a_marked_game_looks_for_the_wish_and_the_saved_file_never_holds_the_finder(self):
        self.assertNotIn('__', FINDER)
        for game in (GAME, starting('meadow', ''), GAME.replace(START, START + MARK + MARK)):
            self.assertEqual(looks_for_the_wish(game), game)
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'game.html')
            for game, times in ((GAME, 0), (starting('air'), 1), (starting('sea'), 1)):
                file.write_text(game, encoding='utf-8')
                sent = game_response(file).body.decode()
                self.assertEqual(sent.count(FINDER), times)
                self.assertEqual(sent.count(MARK + FINDER), times)
                self.assertNotIn(FINDER, game)

    def test_a_player_does_not_read_the_name_of_the_place(self):
        self.assertEqual(without_start('<start>meadow</start>\nA castle stands there.'), 'A castle stands there.')
        self.assertEqual(without_start('A castle stands there.'), 'A castle stands there.')


if __name__ == '__main__':
    unittest.main()
