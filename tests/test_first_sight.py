"""The model is told where the player starts and how big things are, so that a wish stands where people look."""
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.backend import agent, worlds
from app.backend.focus import focus
from app.backend.game_security import game_response
from app.backend.included_ai import IncludedError
from app.backend.wish_start import START, start_lines

GAME = (Path(__file__).parents[1] / 'index.html').read_text(encoding='utf-8')
BEACH = GAME.replace(START, start_lines('beach'))
MOVED = GAME.replace(START, start_lines('beach').replace('785', '690'))
BIGGER = GAME.replace('CH=750,', 'CH=1500,')


class FirstSight(unittest.TestCase):
    def told(self, game, own_key=False):
        """The system text that one change of this game sends. No network, nothing is saved."""
        sent = []
        def model(system, messages, **_):
            sent.append(system)
            raise IncludedError('stop', 'stop')
        with tempfile.TemporaryDirectory() as folder, patch.object(agent.anthropic, 'Anthropic') as client:
            client.return_value.messages.create.side_effect = model
            file = Path(folder, 'game.html')
            file.write_text(game, encoding='utf-8')
            with self.assertRaises(IncludedError):
                agent.run_agent('test-key' if own_key else '', 'add a castle', SimpleNamespace(messages=[]), None, str(file), included_provider=None if own_key else model)
        return sent[0]

    def test_the_city_gets_its_measured_places_and_a_moved_start_the_general_rule(self):
        self.assertEqual(GAME.count(START), 1)
        for own_key in (False, True):
            with self.subTest(own_key=own_key):
                city, beach, moved, bigger = (self.told(game, own_key) for game in (GAME, BEACH, MOVED, BIGGER))
                self.assertIn(agent.CITY_START, city)
                self.assertNotIn(agent.OTHER_START, city)
                self.assertIn('The game starts on foot at the beach, x=785, z=-460 with `yaw=0`, because of an earlier change.', beach)
                self.assertIn('the very first line of your answer be `<start>beach</start>`', beach)
                self.assertIn(agent.PLACES, beach)
                self.assertNotIn(agent.CITY_START, beach)
                self.assertNotIn(agent.OTHER_START, beach)
                self.assertIn(agent.OTHER_START, moved)
                self.assertNotIn(agent.CITY_START, moved)
                self.assertIn(agent.PLACES, moved)
                # In a city of another size the measured places lie somewhere else.
                self.assertIn(agent.OTHER_START, bigger)
                self.assertNotIn(agent.PLACES, bigger)
                for text in (city, beach, moved, bigger):
                    self.assertEqual(text.count('## WHAT THE PLAYER SEES FIRST'), 1)
                    self.assertNotRegex(text, r'\{(first_sight|start|place|x|z|yaw)\}')

    def test_a_wish_in_the_taxi_stands_ahead_of_the_taxi(self):
        # The start is on a square and the taxi waits in the lane beside it: ahead of the square is beside the taxi.
        taxi = worlds.build_world(next(world for world in worlds.worlds() if world['slug'] == 'taxi'), GAME)
        for own_key in (False, True):
            text = self.told(taxi, own_key)
            self.assertIn('The game starts in a taxi at the city, x=-430, z=93 with `yaw=Math.PI/2`, because of an earlier change.', text)
            self.assertIn(agent.CITY_IN_THE_TAXI, text)
            self.assertNotIn('x=-418, z=75', text)
            self.assertIn('- The beach: start at x=785, z=-460 with `yaw=0`.', text)
        # A castle on the meadow moved the start there: the next wish may still name the city, and there the taxi pulls out again.
        for start in (start_lines('meadow'), START, start_lines('beach').replace('785', '690')):
            text = agent.first_sight(taxi.replace(start_lines('city'), start))
            self.assertNotIn('starts in a taxi at the city', text)
            self.assertIn(agent.CITY_IN_THE_TAXI, text)
            self.assertNotIn('x=-418, z=75', text)
        # Somebody on foot at the same start stands there themselves.
        on_foot = agent.first_sight(GAME.replace(START, start_lines('city')))
        self.assertIn('The game starts on foot at the city, x=-418, z=75 with', on_foot)
        self.assertIn(agent.CITY, on_foot)
        self.assertNotIn('taxi', on_foot)

    def test_the_words_about_the_taxi_fit_its_world(self):
        world = next(world for world in worlds.worlds() if world['slug'] == 'taxi')
        self.assertEqual(sum(new.count(agent.TAXI) for _, new in world['edits']), 1)
        x, z = re.search(r'P\.set\((-\d+),P\.y,(\d+)\)', agent.TAXI).groups()
        self.assertIn(f'start at x={x}, z={z} with', agent.CITY_IN_THE_TAXI)
        free = r'x from (-\d+) to (-\d+), z from (\d+) to (\d+)'
        self.assertEqual(re.search(free, agent.CITY_IN_THE_TAXI).groups(), re.search(free, agent.CITY).groups())
        half, block, wide = map(int, re.search(r'CH=(\d+),BK=(\d+),ST=(\d+)', GAME).groups())
        near, far = map(int, re.search(r'The street straight ahead, z from (\d+) to (\d+),', agent.CITY_IN_THE_TAXI).groups())
        self.assertEqual(((near + half) % block, far - near), (0, wide), 'a street between the houses')
        self.assertTrue(near < int(z) < far)

    def test_the_lines_that_place_the_player_are_shown_with_every_wish(self):
        for wish in ('add a castle', 'اجعل الثلج يتساقط', 'x', 'A rule of my game. ' * 1500):
            for game, start in ((GAME, START), (BEACH, start_lines('beach')), (MOVED, start_lines('beach').replace('785', '690'))):
                self.assertEqual(focus(game, wish, base=GAME)[0].count(start), 1, wish[:20])

    def test_a_start_that_an_earlier_change_moved_in_another_way_gets_the_general_rule_too(self):
        weapon = "  currentWeapon='minigun';\n"
        for change, old, new in (('on foot', "isFlying=true;mode='walk';\n  const ff", "isFlying=false;mode='walk';\n  const ff"),
                                 ('on foot, in a later line', weapon, weapon + '  isFlying=false;\n'), ('in a car', weapon, weapon + '  mountVehicle(vehicles[0]);\n'),
                                 ('higher up', weapon, weapon + '  P.y+=300;\n')):
            with self.subTest(change=change):
                self.assertEqual(GAME.count(old), 1)
                text = agent.first_sight(GAME.replace(old, new))
                self.assertIn(agent.OTHER_START, text)
                self.assertEqual((agent.WALKS in text, agent.FLIES in text, agent.SMALL in text), (True, False, False) if change.startswith('on foot') else (False, True, True))
        for change in ('  playMusic();\n', "  showTip('Welcome');\n", '  if(P.y===0)yaw==1;\n'):
            self.assertIn(agent.CITY_START, agent.first_sight(GAME.replace(weapon, weapon + change)), change)

    def test_only_a_player_who_flies_is_told_that_they_fly(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'game.html')
            for game in (GAME, BEACH, MOVED):
                file.write_text(game, encoding='utf-8')
                sent = game_response(file).body.decode()
                self.assertEqual(sent.count("if(locked&&isFlying)showTip(isMobile?'Flying from the mountains!"), 1)
                self.assertEqual(sent.count('Flying from the mountains!'), GAME.count('Flying from the mountains!'))

    def test_a_changed_world_is_not_told_that_it_is_the_whole_game(self):
        self.assertIn('You receive the parts of the game HTML that matter here', self.told(GAME))
        self.assertIn('You receive the FULL game HTML', self.told(GAME, own_key=True))

    def test_the_free_keys_are_free(self):
        free = re.search(r'one of the free keys ((?:[A-Z], )+[A-Z]) \(G is full screen, X shoots\)', agent.SYSTEM_PROMPT)[1].split(', ')
        server = Path(agent.__file__).with_name('base_game_startup.py').read_text(encoding='utf-8')
        for key in free:
            self.assertNotIn(f"'Key{key}'", GAME + server)
        for key in 'GX':
            self.assertIn(f"event.code==='Key{key}'", server)
        self.assertIn('<div id="mobile-center-btns">\n<div id="btn-veh-m" class="mc-btn">', GAME)

    def test_the_line_with_the_first_words_is_shown_with_every_wish(self):
        self.assertIn('stand in the only line with `showTip(isMobile?`', self.told(GAME))
        for game in (GAME, BEACH, MOVED):
            self.assertEqual(game.count('showTip(isMobile?'), 1)
            for wish in ('add a castle', 'make it night', 'A rule of my game. ' * 1500):
                self.assertEqual(focus(game, wish, base=GAME)[0].count("showTip(isMobile?'"), 1, wish[:20])

    def test_the_direction_of_a_shot_is_as_long_as_the_text_says(self):
        self.assertIn('`dir` is as long as the gun reaches there, so take `dir.clone().normalize()` for it', self.told(GAME))
        self.assertLess(GAME.index('dir.multiplyScalar(w.range)'), GAME.index('for(const npc of npcs){\n            const toN='))

    def test_every_name_in_the_text_exists_in_the_game(self):
        text = self.told(GAME)
        names = set(re.findall(r'`([A-Za-z_]\w*)', text[text.index('### Key Variables & Objects'):text.index('### What NOT to do')] + agent.FIRST_SIGHT + agent.CITY_START + agent.PLACE_START + agent.OTHER_START + agent.WALKS + agent.FLIES + agent.OTHER_PLACE))
        self.assertGreater(len(names), 14)
        for name in names - {'Math', 'window', 'document', 'style', 'fog'}:  # fog: a switch of every Three.js material
            with self.subTest(name=name):
                self.assertRegex(GAME, rf'(?:\b(?:const|let|var|function)\s+|[,;]\s*){name}\s*[=(,;:]|THREE\.{name}\(')
