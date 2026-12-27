from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.backend.game_security import game_response
from app.backend.readable_messages import PIECES, readable_messages

GAME = Path('index.html').read_text(encoding='utf-8')
# The city on the live server and every world that was saved before the repair still have the old lines.
OLDER = GAME.replace('Tap SHOOT to fire', 'Tap FIRE to shoot', 1)
for before, after in PIECES:
    OLDER = OLDER.replace(after, before, 1)


class ReadableMessagesTests(unittest.TestCase):
    def test_an_older_game_gets_the_lines_of_the_game_in_this_repository(self):
        self.assertEqual([OLDER.count(before) for before, _ in PIECES], [1] * len(PIECES))
        self.assertEqual(readable_messages(OLDER), GAME)

    def test_a_game_that_has_them_is_left_alone(self):
        self.assertEqual([GAME.count(after) for _, after in PIECES], [1] * len(PIECES))
        self.assertEqual(readable_messages(GAME), GAME)

    def test_every_game_the_site_sends_has_them_once_and_the_file_stays_as_it_is(self):
        with TemporaryDirectory() as directory:
            for text in (OLDER, GAME):
                file = Path(directory) / 'world.html'
                file.write_text(text, encoding='utf-8')
                for page, options in (('home', dict(base_demo=True, autoplay=True, guide=True)),
                                      ('published demo', dict(base_demo=True)), ('saved or shared world', {})):
                    with self.subTest(page=page, older=text is OLDER):
                        html = game_response(file, **options).body.decode()
                        self.assertEqual([html.count(after) for _, after in PIECES], [1] * len(PIECES))
                        self.assertNotIn('FIRE to shoot', html)
                self.assertEqual(file.read_text(encoding='utf-8'), text)

    def test_a_world_that_placed_a_message_itself_keeps_its_place(self):
        own = OLDER.replace('#tip{position:fixed;bottom:80px;left:50%;', '#tip{position:fixed;top:20%;left:50%;', 1)
        html = readable_messages(own)
        self.assertIn('#tip{position:fixed;top:20%;left:50%;', html)
        self.assertEqual([html.count(after) for _, after in PIECES], [1, 0] + [1] * (len(PIECES) - 2))

    def test_a_message_names_the_button_as_it_is_labelled(self):
        self.assertIn('SHOOT</div>', GAME)
        self.assertEqual(readable_messages("'Hold FIRE to breathe fire! Tap FIRE again, FIRE at will'"),
                         "'Hold SHOOT to breathe fire! Tap SHOOT again, FIRE at will'")


if __name__ == '__main__':
    unittest.main()
