from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.backend.game_security import game_response
from app.backend.upright_phone import LOOK, LOOK_AS_SEEN, STICK, STICK_AS_SEEN, steered_upright

GAME = Path('index.html').read_text(encoding='utf-8')
# The city on the live server and every world that was saved before the repair still read the finger this way.
OLDER = GAME.replace(STICK_AS_SEEN, STICK, 1).replace(LOOK_AS_SEEN, LOOK, 1)


class UprightPhoneTests(unittest.TestCase):
    def test_an_older_game_gets_the_lines_of_the_game_in_this_repository(self):
        self.assertEqual((OLDER.count(STICK), OLDER.count(LOOK)), (1, 1))
        self.assertEqual(steered_upright(OLDER), GAME)

    def test_a_game_that_has_them_is_left_alone(self):
        # Turned twice, the stick would point the wrong way again.
        self.assertEqual(steered_upright(GAME), GAME)

    def test_every_game_the_site_sends_turns_the_finger_once(self):
        with TemporaryDirectory() as directory:
            for text in (OLDER, GAME):
                file = Path(directory) / 'world.html'
                file.write_text(text, encoding='utf-8')
                for page, options in (('home', dict(base_demo=True, autoplay=True, guide=True)),
                                      ('published demo', dict(base_demo=True)), ('saved or shared world', {})):
                    with self.subTest(page=page, older=text is OLDER):
                        html = game_response(file, **options).body.decode()
                        for line in (STICK_AS_SEEN, LOOK_AS_SEEN):
                            self.assertEqual(html.count(line), 1)
                        self.assertNotIn(STICK, html)
                        self.assertNotIn(LOOK, html)
                        self.assertNotIn('[dx,dy]=[dy,-dx]', html)
                self.assertEqual(file.read_text(encoding='utf-8'), text)

    def test_a_world_that_repaired_the_stick_itself_is_not_turned_twice(self):
        stick, look = STICK.splitlines(keepends=True)[0], LOOK.splitlines(keepends=True)[0]
        self.assertEqual((OLDER.count(stick), OLDER.count(look)), (1, 1))
        own = OLDER.replace(stick, stick + '    if(innerHeight>innerWidth)[dx,dy]=[dy,-dx];\n', 1)
        own = own.replace(look, look + '        const turned=innerHeight>innerWidth;\n', 1)
        self.assertEqual(steered_upright(own), own)

    def test_a_game_that_reads_the_finger_its_own_way_is_sent_as_it_is(self):
        own = OLDER.replace(STICK, '    let dx=(tx-joyCX)*2,dy=(ty-joyCY)*2;\n', 1).replace(LOOK, LOOK + LOOK.replace('const', '//const'), 1)
        self.assertEqual(steered_upright(own).replace(LOOK_AS_SEEN, LOOK), own)
        twice = OLDER.replace(STICK, STICK + STICK, 1)
        self.assertEqual(steered_upright(twice).count(STICK), 2)


if __name__ == '__main__':
    unittest.main()
