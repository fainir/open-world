"""One edit reads the parts of the real game it needs; everything it did not see stays exactly as it was."""
import os
import unittest
from pathlib import Path
from types import SimpleNamespace

import test_security
from app.backend.agent import _locate_anchor, run_agent
from app.backend.database import SessionLocal, init_db
from app.backend.focus import ALWAYS, LIMIT, MARK, RULE, focus, spoken_words, unfold
from app.backend.models import ChatMessage, ChatSession, GameVersion

GAME = Path(__file__).parents[1] / 'index.html'
WISHES = ('Add a dragon', 'make all cars blue and twice as fast', 'zombies that chase me and die when I shoot them',
          'quiero que el personaje sea una chica con pelo rosa', 'اجعل الثلج يتساقط في كل مكان', 'x', 'A rule of my game. ' * 2000)


class Focus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = GAME.read_text()

    def test_the_whole_game_comes_back_exactly_and_the_view_stays_inside_its_size(self):
        for wish in WISHES:
            for room in (LIMIT, LIMIT - 40_000):
                with self.subTest(wish=wish[:30], room=room):
                    view, hidden = focus(self.game, wish, base=self.game, limit=room)
                    self.assertLessEqual(len(view), room)
                    self.assertGreater(len(view), room - 15_000)
                    self.assertGreater(len(hidden), 100)
                    self.assertEqual(unfold(view, hidden), self.game)

    def test_every_section_title_stays_word_for_word(self):
        view, _ = focus(self.game, 'Add a dragon')
        titles = [line for line in self.game[self.game.index('<script type="module"'):].split('\n') if (RULE.match(line) or [''])[0] and RULE.match(line)[1]]
        self.assertGreater(len(titles), 150)
        shown = view.split('\n')
        self.assertEqual([title for title in titles if title not in shown], [])

    def test_the_sections_a_wish_is_about_are_shown(self):
        for wish, code in (('make all cars red', 'function mkCar('), ('I want a pink skateboard', 'function mkSkateboard('),
                           ('monsters that hunt me', 'function spawnAlien('), ('Quiero más aliens', 'function spawnAlien('),
                           ('a ship I can sail', 'function mkBoat(')):
            with self.subTest(wish=wish):
                self.assertIn(code, self.game)
                self.assertIn(code, focus(self.game, wish)[0])

    def test_the_code_most_changes_touch_is_shown_for_any_wish(self):
        for wish in WISHES:
            lines = focus(self.game, wish, base=self.game, limit=LIMIT - len(wish.encode()))[0].split('\n')
            for title in ('STATE', 'GAME UPDATE', 'WALKING', 'SKY', 'LIGHTING'):
                self.assertIn(title, ALWAYS)
                at = next(n for n, line in enumerate(lines) if (RULE.match(line) or [0, ''])[1].split(' (')[0] == title)
                self.assertFalse(lines[at + 1].startswith(MARK), (wish[:30], title))

    def test_make_it_bigger_shows_what_the_last_edit_added(self):
        mark = '// ══════════════ ZIPLINE NETWORK ══════════════\n'
        lantern = 'function mkLantern(){\n' + '\n'.join(f'  part({n}, 4, 1, 0xffa040);' for n in range(300)) + '\n}\n'
        world = self.game.replace(mark, '// ══════════════ LANTERN ══════════════\n' + lantern + mark)
        view, hidden = focus(world, 'make it twice as big', base=self.game)
        self.assertIn(lantern, view)
        self.assertEqual(unfold(view, hidden), world)
        self.assertNotIn(lantern, focus(world, 'make it twice as big')[0])

    def test_a_wish_in_unknown_words_gets_the_helpers_most_of_the_game_uses(self):
        for wish in ('x', 'اجعل الثلج يتساقط في كل مكان'):
            view, _ = focus(self.game, wish)
            for helper in ('function getH(', 'function fwd('):
                self.assertIn(helper, self.game)
                self.assertIn(helper, view)

    def test_a_lost_repeated_or_moved_part_is_noticed(self):
        view, hidden = focus(self.game, 'Add a dragon')
        lines = [line for line in view.split('\n') if line.startswith(MARK)]
        self.assertIsNone(unfold(view.replace(lines[3] + '\n', ''), hidden))
        self.assertIsNone(unfold(view.replace(lines[3], lines[3] + '\n' + lines[3]), hidden))
        self.assertIsNone(unfold(view.replace(lines[3], 'SWAP').replace(lines[4], lines[3]).replace('SWAP', lines[4]), hidden))

    def test_a_small_game_and_one_that_already_holds_the_mark_are_shown_whole(self):
        for code in ('<p>small</p>', self.game + f'\n{MARK}3: 5 lines'):
            self.assertEqual(focus(code, 'Add a dragon'), (code, {}))

    def test_words_are_read_the_way_people_and_code_write_them(self):
        self.assertEqual(spoken_words('NPCs updateHUD zombies cities boxes grass'), ['npc', 'update', 'hud', 'zombie', 'city', 'box', 'grass'])

    def test_a_title_with_a_word_more_or_less_is_still_one_place(self):
        code = '\n'.join(['// ─── Hit test for aliens (alive + dead) ───', 'a();', '// ─── Hit test for NPCs (alive + dead bodies) ───', 'b();', '  // ═══ VEHICLE MENU ═══', 'c();'])
        found = lambda title: (lambda place: place and code[place[0]:place[1]].strip())(_locate_anchor(code, title))
        self.assertEqual(found('// ─── Hit test for aliens (alive + dead bodies) ───'), '// ─── Hit test for aliens (alive + dead) ───')
        self.assertEqual(found('// ═══ VEHICLE MENU SYSTEM ═══'), '// ═══ VEHICLE MENU ═══')
        for title in ('// ─── Hit test (alive + dead) ───', '// ═══ VEHICLES ═══', '// Something else', 'VEHICLE MENU SYSTEM'):
            self.assertIsNone(found(title), title)


class FocusedEdit(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        self.addCleanup(self.db.close)
        self.game = GAME.read_text()

    def edit(self, wish, answer):
        session = ChatSession(guest_access_hash='f' * 64)
        self.db.add(session)
        self.db.commit()
        self.db.add(ChatMessage(session_id=session.id, role='user', content=wish))
        self.db.commit()
        self.db.refresh(session)
        shown = {}
        def provider(system, messages):
            shown['system'], shown['text'] = system, messages[-1]['content']
            text = answer(shown['text']) if callable(answer) else answer
            return SimpleNamespace(stop_reason='end_turn', content=[SimpleNamespace(type='text', text=text)])
        result = run_agent('', wish, session, self.db, str(GAME), included_provider=provider)
        saved = self.db.get(GameVersion, result['version_id']) if result.get('version_id') else None
        return result, saved and Path(os.environ['VERSIONS_DIR'], saved.file_path).read_text(), shown

    def test_an_edit_changes_its_own_lines_and_nothing_else(self):
        mark = '// ══════════════ ZIPLINE NETWORK ══════════════\n'
        result, saved, shown = self.edit('Add a dragon', f'<<<SEARCH\n{mark}===\nconst dragon=1;\n{mark}>>>SEARCH\n<description>A dragon.</description>')
        self.assertEqual(saved, self.game.replace(mark, 'const dragon=1;\n' + mark), result)
        self.assertIn('You receive the parts of the game HTML that matter here', shown['system'])
        self.assertIn('never remove or repeat a //// HIDDEN line', shown['text'])

    def test_a_place_that_was_not_shown_is_never_changed(self):
        view, hidden = focus(self.game, 'Add a dragon', base=self.game, limit=LIMIT - len('Add a dragon'))
        line = next(line for text in hidden.values() for line in text.split('\n') if len(line) > 40 and self.game.count(line) == 1 and line not in view)
        result, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n{line}\n===\nGONE\n>>>SEARCH')
        self.assertIsNone(saved)
        self.assertIn('did not match uniquely', result['error'])

    def test_a_place_shown_once_is_clear_even_when_a_hidden_part_has_it_too(self):
        view, hidden = focus(self.game, 'Add a dragon', base=self.game, limit=LIMIT - len('Add a dragon'))
        away = '\n'.join(hidden.values())
        line = next(line for line in view.split('\n') if len(line.strip()) > 12 and view.count(line) == 1 and line in away)
        at = unfold(view.replace(line, 'CHANGED HERE'), hidden)
        _, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n{line}\n===\nCHANGED HERE\n>>>SEARCH')
        self.assertEqual(saved, at)
        self.assertEqual(saved.count('CHANGED HERE'), 1)

    def test_an_edit_that_removes_a_hidden_part_is_not_saved(self):
        def answer(text):
            lines = text.split('\n')
            n = next(n for n, line in enumerate(lines) if line.startswith(MARK) and text.count(lines[n - 1]) == 1)
            return f'<<<SEARCH\n{lines[n - 1]}\n{lines[n]}\n===\n{lines[n - 1]}\n>>>SEARCH'
        result, saved, _ = self.edit('Add a dragon', answer)
        self.assertIsNone(saved)
        self.assertIn('not complete', result['error'])

    def test_a_whole_page_in_the_answer_never_replaces_a_game_shown_in_parts(self):
        for page in ('<game_code><!DOCTYPE html><html>short</html></game_code>', '<!DOCTYPE html><html>short</html>'):
            result, saved, _ = self.edit('Add a dragon', page)
            self.assertIsNone(saved, result)


if __name__ == '__main__':
    unittest.main()
