"""What a game saves survives a reload: where the two scripts stand and what the pages allow. Behaviour: qa/check-kept-notes.mjs."""
import base64
import hashlib
import os
import re
import secrets
from pathlib import Path
import unittest
import test_security  # installs the existing disposable SQLite environment first
import httpx
from app.backend.database import init_db, SessionLocal
from app.backend.kept_notes import IN_THE_GAME, ON_THE_PAGE, ON_THE_PAGE_CSP
from app.backend.main import app
from app.backend.models import User, ChatSession, GameVersion


class KeptNotes(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        init_db(); self.db = SessionLocal(); suffix = secrets.token_hex(5)
        self.owner = User(email=suffix+'@owner.invalid', username='owner'+suffix, password_hash='unused'); self.db.add(self.owner); self.db.flush()
        self.session = ChatSession(user_id=self.owner.id); self.db.add(self.session); self.db.flush()
        self.file = Path(os.environ['VERSIONS_DIR']) / (suffix+'.html')
        self.file.write_text('<!doctype html><html><body><script>window.gameCode=1</script></body></html>')
        self.version = GameVersion(session_id=self.session.id, user_id=self.owner.id, version_number=1, description='Synthetic',
                                   file_path=self.file.name, is_shared=True, share_slug=secrets.token_hex(16))
        self.db.add(self.version); self.db.commit()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://test.invalid')

    async def asyncTearDown(self):
        await self.client.aclose(); self.db.delete(self.version); self.db.delete(self.session); self.db.delete(self.owner)
        self.db.commit(); self.db.close(); self.file.unlink()

    async def test_shared_page_allows_exactly_the_script_it_carries(self):
        r = await self.client.get('/shared/' + self.version.share_slug)
        script = re.search(r'<script>(.*?)</script>', r.text, re.S).group(1)
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertEqual(ON_THE_PAGE_CSP, "'sha256-" + digest + "'")
        self.assertIn(ON_THE_PAGE_CSP, r.headers['content-security-policy'])
        self.assertNotIn("'unsafe-inline' 'sha256", r.headers['content-security-policy'])
        # The script starts the game, so it stands behind the frame, and the frame does not load the game a second time.
        self.assertLess(r.text.index('id="ow-game"'), r.text.index(ON_THE_PAGE))
        self.assertNotIn(' src="/game/', r.text)

    async def test_studio_has_the_script_before_its_own(self):
        r = await self.client.get('/')
        self.assertEqual(r.text.count(ON_THE_PAGE), 1)
        self.assertLess(r.text.index('id="ow-game"'), r.text.index(ON_THE_PAGE))
        self.assertLess(r.text.index(ON_THE_PAGE), r.text.index('OWKept.listen($('))

    async def test_every_game_gets_its_note_before_its_own_code(self):
        for path in ['/game/shared/' + self.version.share_slug, '/game/base', '/game/base?autoplay=1']:
            r = await self.client.get(path); self.assertEqual(r.status_code, 200)
            self.assertEqual(r.text.count(IN_THE_GAME), 1, path)
            self.assertLess(r.text.index(IN_THE_GAME), r.text.index('<html'), path)
            self.assertNotIn('<script', r.text[:r.text.index(IN_THE_GAME)], path)

    def test_both_sides_agree_and_stay_one_script(self):
        limit = re.findall(r'LONGEST ?= ?(\d+)', ON_THE_PAGE) + re.findall(r'LONGEST=(\d+)', IN_THE_GAME)
        self.assertEqual(limit, ['20000', '20000'])
        for text in (ON_THE_PAGE, IN_THE_GAME):
            self.assertEqual((text.lower().count('<script'), text.lower().count('</script'), text.count('<!--')), (1, 1, 0))


if __name__ == '__main__':
    unittest.main()
