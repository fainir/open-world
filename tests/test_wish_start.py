"""A changed game starts in front of the wish: the answer names the place, the server moves the player."""
import re
import tempfile
import time
import unittest
from pathlib import Path

from app.backend import agent
from app.backend.game_security import game_response
from app.backend.wish_start import CHOSEN, FINDER, MARK, PLACES, START, TREES, known_start, looks_for_the_wish, start_lines, with_start, without_start

GAME = (Path(__file__).parents[1] / 'index.html').read_text(encoding='utf-8')
NAMES = ('air', *PLACES)


def starting(place, mark=MARK):
    return GAME.replace(START, start_lines(place) + mark)


class WishStart(unittest.TestCase):
    def test_the_named_place_becomes_the_start_from_every_other_start(self):
        for now in NAMES:
            for mark in ('', MARK, CHOSEN):
                for named in NAMES:
                    with self.subTest(now=now, mark=mark, named=named):
                        # The first wish is looked for everywhere. Another place later is a choice: something stands elsewhere already.
                        # What an answer built for the view from the air is not looked for on the ground.
                        first = now == 'air' and not mark
                        after = CHOSEN if named == 'air' else (mark or MARK) if named == now or first else CHOSEN
                        self.assertEqual(with_start(starting(now, mark), f'<start>{named}</start>\n<<<SEARCH\n'), starting(named, after))

    def test_an_answer_that_names_no_place_keeps_the_start_and_its_mark(self):
        for answer in ('', '<<<SEARCH\nx\n===\ny\n>>>SEARCH', '<start>same</start>', '<start>own</start>', '<start>harbor</start>', '<start></start>'):
            for now in NAMES:
                for mark in ('', MARK, CHOSEN):
                    # Up in the air an answer without the line may have built anywhere: only an answer that says so keeps "chosen".
                    after = MARK if now == 'air' and '<start>' not in answer else mark or MARK
                    self.assertEqual(with_start(starting(now, mark), answer), starting(now, after), (answer, now, mark))

    def test_a_place_that_was_chosen_later_is_not_left_for_an_older_wish(self):
        castle = with_start(GAME, '<start>meadow</start>')
        beach = with_start(castle, '<start>beach</start>')
        self.assertEqual(beach, starting('beach', CHOSEN))
        self.assertIn('only=true', looks_for_the_wish(beach))
        self.assertEqual(with_start(beach, '<start>same</start>'), beach)
        tower = with_start(castle, '<start>air</start>')
        self.assertEqual(tower, starting('air', CHOSEN))
        self.assertEqual(looks_for_the_wish(tower), tower, 'up in the air nothing is looked for')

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
        # Neither when the answer left the mark behind the lines it replaced.
        for mark in (MARK, CHOSEN):
            harbor = GAME.replace(START, start_lines('beach').replace('785', '1500') + mark)
            self.assertEqual(with_start(harbor, '<start>own</start>'), harbor.replace(mark, ''))

    def test_the_place_is_read_the_way_a_model_may_write_it(self):
        for text in ('<start>beach</start>', ' <start> Beach </start>', '<START>the beach</START>', '<start>beach (x=785, z=-460)</start>', 'Here it is.\n<start>beach</start>',
                     '<start>"beach"</start>', '<start>beach\n<<<SEARCH', '<start>beach</start>\n<start>sea</start>'):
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

    def test_a_thing_belongs_to_one_place_only(self):
        # The model does not always keep to the strip it is told: the first castle of a visitor stood at x=-300, z=1050.
        def at(x, z):
            return [name for name, (_, (x0, x1, z0, z1), _) in PLACES.items() if x0 < x < x1 and z0 < z < z1]
        self.assertEqual(at(-300, 1050), ['meadow'])
        for x in range(-800, 1300, 7):
            for z in range(-1350, 1600, 7):
                self.assertLessEqual(len(at(x, z)), 1, (x, z))
        for name, trees in TREES.items():
            _, _, (a, b, c, d) = PLACES[name]
            for x, z in trees:
                self.assertTrue(a - 35 <= x <= b + 35 and c - 35 <= z <= d + 35, f'the tree at {x}, {z} can stand before a player at the {name}')

    def test_a_crate_of_the_city_is_nobodys_wish(self):
        # The city puts 25 to 41 crates down at random. In two of a hundred visits one stood in the empty block and was taken for the wish.
        self.assertIn('const x=-CH+100+Math.random()*(CS-200),z=-CH+100+Math.random()*(CS-200);', GAME)
        streets = int(re.search(r'\bCH=(\d+)', GAME)[1]) - 100
        self.assertEqual(re.findall(r'position\.[xz]\)<=(\d+)', FINDER), [str(streets)] * 2)
        reached = [name for name, (_, (x0, x1, z0, z1), _) in PLACES.items() if x0 < streets and x1 > -streets and z0 < streets and z1 > -streets]
        self.assertEqual(reached, ['city'])

    def test_only_a_marked_game_looks_for_the_wish_and_the_saved_file_never_holds_the_finder(self):
        self.assertEqual(re.findall('__.*?__', FINDER), ['__ONLY__'])
        for game in (GAME, starting('meadow', ''), GAME.replace(START, START + MARK + MARK), GAME.replace(START, START + MARK + CHOSEN)):
            self.assertEqual(looks_for_the_wish(game), game)
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'game.html')
            for game, mark, only in ((GAME, MARK, None), (starting('air'), MARK, 'false'), (starting('sea'), MARK, 'false'), (starting('sea', CHOSEN), CHOSEN, 'true')):
                file.write_text(game, encoding='utf-8')
                sent = game_response(file).body.decode()
                self.assertEqual(sent.count('The start stays where it was'), 1 if only else 0)
                self.assertEqual(sent.count(mark + FINDER.replace('__ONLY__', only or '')), 1 if only else 0)
                self.assertNotIn('The start stays where it was', game)

    def test_a_player_does_not_read_the_name_of_the_place(self):
        for text in ('<start>meadow</start>\nA castle stands there.', '<start></start>\nA castle stands there.', '<start>"meadow"</start>\nA castle stands there.',
                     '<start>meadow\nA castle stands there.', '<start>meadow</start>A castle stands there.', 'A castle <start>meadow</start>stands there.',
                     '<start place="meadow">\nA castle stands there.', '<start>the meadow, ' + 'and more words ' * 9 + '</start>\nA castle stands there.', '<START> the meadow </START>\nA castle stands there.', 'A castle stands there.'):
            self.assertEqual(without_start(text).strip(), 'A castle stands there.', text)

    def test_code_stays_as_it_is(self):
        for code in ("sign('PRESS <START>');", 'if(t<start||t>end)return;', 'for(let i=0;i<startIdx;i++)a[i]>b;', 'x<start &&y>0', '<div class="start">Start</div>', GAME):
            self.assertEqual(without_start(code), code)

    def test_a_long_odd_answer_is_read_at_once(self):
        for text in ('<start>' + 'a' * 60000, '<start>' * 9000, '<start>meadow ' * 5000, '<start' + ' ' * 60000):
            began = time.process_time()
            with_start(GAME, text), without_start(text)
            self.assertLess(time.process_time() - began, .5, text[:20])


if __name__ == '__main__':
    unittest.main()
