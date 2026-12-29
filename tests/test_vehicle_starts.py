from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.backend import worlds
from app.backend.game_security import game_response
from app.backend.vehicle_starts import GROUND, PIECES, vehicles_where_they_work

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

    def test_a_ground_that_an_edit_changed_is_only_cut_in_two_where_that_is_safe(self):
        # The new text ends getH and starts a second function, so a value from above that place would be missing below it.
        top = 'function getH(x,z){\n'
        self.assertEqual(OLDER.count(top), 1)
        for name, first, cut in (('a level field', '  if(x>-480&&x<-420&&z>855&&z<985)return 3.5;\n', True),
                                 ('a comment', '  // the ground\n', True),
                                 ('a value', '  const hill=5;\n', False),
                                 ('a field in several lines', '  if(x>5){\n    return 3.5;\n  }\n', False)):
            with self.subTest(edit=name):
                html = vehicles_where_they_work(OLDER.replace(top, top + first, 1))
                self.assertEqual(html.count('function exactGroundH(x,z){'), int(cut))
                self.assertEqual(html.count(GROUND), 1)
        for name, before, after in (('a value in the first line', top, 'function getH(x,z){const hill=5;\n'),
                                    ('one more argument', top, 'function getH(x,z,level){\n'),
                                    ('a value inside a condition', top, top + '  if(x>5){var hill=5}if(z>5)return 0;\n'),
                                    ('a formula that calls itself', GROUND, GROUND + '\n  if(x<-900&&z===7)return getH(x,0);')):
            with self.subTest(edit=name):
                self.assertNotIn('exactGroundH', vehicles_where_they_work(OLDER.replace(before, after, 1)))
        renamed = vehicles_where_they_work(OLDER.replace(top, 'function baseH(x,z){\n', 1))
        self.assertIn('function baseH(x,z){\n  return x<-CH-20', renamed)
        other_points = vehicles_where_they_work(OLDER.replace('PlaneGeometry(10000,10000,220,220)', 'PlaneGeometry(10000,10000,99,99)', 1))
        self.assertNotIn('exactGroundH', other_points)

    def test_the_oldest_builds_can_not_look_for_roofs_so_their_planes_start_as_before(self):
        html = vehicles_where_they_work(OLDER.replace('function colBldgY(', 'function another('))
        self.assertNotIn('roofAhead', html)
        self.assertEqual(html.count('currentVeh.mesh.rotation.set(0,yaw+Math.PI/2,0)'), 1)

    def test_a_game_whose_new_lines_were_edited_does_not_get_them_twice(self):
        # Whoever changes a ready-made world edits a file that has the new lines already.
        for before, after in (('x<-CH-150?h:', 'x<-CH-160?h:'), ('function exactGroundH(x,z){\n', 'function exactGroundH(x,z){\n  const hill=5;\n'),
                              ('roofAhead+8):null;', 'roofAhead+30):null;'), (' // set it upright', ' // upright')):
            with self.subTest(edit=after):
                self.assertEqual(GAME.count(before), 1)
                edited = GAME.replace(before, after, 1)
                self.assertTrue(vehicles_where_they_work(edited) == edited)

    def test_no_ready_made_world_puts_an_old_line_back(self):
        # The offline packages for game portals are built without the server.
        for world in worlds.worlds():
            with self.subTest(world=world['slug']):
                html = worlds.build_world(world, GAME)
                self.assertTrue(vehicles_where_they_work(html) == html)


if __name__ == '__main__':
    unittest.main()
