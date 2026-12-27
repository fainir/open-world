from pathlib import Path
from tempfile import TemporaryDirectory
import re
import unittest

from app.backend.base_game_startup import MOBILE_INPUT, PLAY_KEYS, with_base_startup
from app.backend.game_security import GAME_CSP, game_response


class BaseStartupTests(unittest.TestCase):
    def test_known_demo_response_keeps_disk_and_shared_game_unchanged(self):
        with TemporaryDirectory() as directory:
            game = Path(directory) / 'base.html'
            game.write_bytes(Path('index.html').read_bytes())
            original = game.read_bytes()

            base = game_response(game, base_demo=True)
            home = game_response(game, base_demo=True, autoplay=True, guide=True)
            shared = game_response(game)

            self.assertIn(b'Loading game', base.body)
            self.assertIn(b'id="ow-base-module"', base.body)
            self.assertIn(b"document.dispatchEvent(new Event('ow-base-ready'))", base.body)
            self.assertIn(b"matchMedia('(pointer: coarse)').matches", base.body)
            self.assertIn(b"canvas.requestPointerLock()?.catch", base.body)
            self.assertNotIn(b'startGame(false);', base.body)
            self.assertIn(b"document.dispatchEvent(new Event('ow-base-ready'));\nstartGame(false);", home.body)
            self.assertIn(b'if(!immersive)return;\n  if(!isMobile)try{canvas.requestPointerLock()', home.body)
            self.assertIn(b'aria-keyshortcuts="G"', home.body)
            self.assertIn(b'id="ow-play-guide"', home.body)
            self.assertIn(b'cityPlayGuide.update()', home.body)
            self.assertNotIn(b'id="ow-play-guide"', shared.body)
            # While it loads, a phone reads how to steer. It has none of the keys on the list.
            self.assertIn(b'<p id="ow-base-touch">You start in the air. Use the stick to steer and tilt, and hold Rise to climb.', home.body)
            self.assertIn(b'@media(pointer:coarse){\n  #overlay .controls{display:none}', home.body)
            for other in (base, shared):
                self.assertNotIn(b'<p id="ow-base-touch"', other.body)
            self.assertIn(b"window.addEventListener('resize',_applyRotation)", home.body)
            self.assertIn(b'Click or press anything to start', shared.body)
            self.assertIn(MOBILE_INPUT.encode(), shared.body)
            self.assertNotIn(b'ow-base-ready', shared.body)
            self.assertEqual(base.headers['Content-Security-Policy'], GAME_CSP)
            self.assertEqual(dict(base.headers.items()) | {'content-length': ''},
                             dict(shared.headers.items()) | {'content-length': ''})
            self.assertEqual(game.read_bytes(), original)

    def test_the_x_key_does_all_that_the_shoot_button_does(self):
        # A world's own robot looks for `shooting` or keys['mouse0'], as the instructions for the model say.
        game = Path('index.html').read_text(encoding='utf-8')
        pressed = re.search(r"\(\)=>\{(shooting=true;keys\['mouse0'\]=true)\},", game)[1]
        held = re.search(r'const holdFire=on=>\{(.+?)=on\};', PLAY_KEYS)[1].split('=')
        self.assertLessEqual({part.split('=')[0] for part in pressed.split(';')}, set(held))
        self.assertIn(PLAY_KEYS, with_base_startup(game))

    def test_unknown_or_split_module_is_unchanged(self):
        original = Path('index.html').read_text(encoding='utf-8')
        for game in (
            '<html><body>Other game</body></html>',
            original.replace('</body>', '<script>console.log("later")</script>\n</body>', 1),
        ):
            with self.subTest(size=len(game)):
                self.assertEqual(with_base_startup(game, autoplay=True), game)
