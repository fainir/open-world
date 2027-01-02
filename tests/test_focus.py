"""One edit reads the parts of the real game it needs; everything it did not see stays exactly as it was."""
import os
import re
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import test_security
from app.backend.agent import GOOD_PLACES, NO_FIT, SYSTEM_PROMPT, _locate_anchor, good_places, run_agent
from app.backend.database import SessionLocal, init_db
from app.backend.focus import ALWAYS, LEAST, LIMIT, MARK, RULE, focus, spoken_words, unfold
from app.backend.models import ChatMessage, ChatSession, GameVersion
from app.backend.wish_start import CHOSEN, MARK as MARK_OF_THE_START, START, start_lines, with_start
from app.backend.worlds import build_world, worlds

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

    def test_every_edit_sees_what_stands_there_already(self):
        # Without it a second thing lands on top of the first one: nothing in these wishes speaks of the castle.
        mark = '// ══════════════ ZIPLINE NETWORK ══════════════\n'
        self.assertEqual(self.game.count(mark), 1)
        castle = '// ══════════════ CASTLE ══════════════\n(function buildCastle(){\n  const cx=-790,cz=380;\n' + '  tower(cx, cz);\n' * 60 + '})();\n'
        world = self.game.replace(mark, castle + mark)
        for wish in ('add a race track', 'make it night', 'let me start in a car', 'أضف بركانا', 'A rule of my game. ' * 700):
            view, hidden = focus(world, wish, base=self.game, limit=LIMIT - len(wish.encode()))
            self.assertIn(castle, view, wish[:30])
            self.assertEqual(unfold(view, hidden), world)

    def test_a_world_from_an_older_city_still_shows_what_a_wish_is_about(self):
        # It differs in a short line here and there, nearly everywhere. Nothing of that was built by an edit.
        world = '\n'.join(line + ' // old' if n % 7 == 0 and len(line) < 120 and line.endswith(';') else line for n, line in enumerate(self.game.split('\n')))
        self.assertGreater(world.count(' // old'), 400)
        for wish, code in (('make all cars red', 'function mkCar('), ('a ship I can sail', 'function mkBoat(')):
            view, hidden = focus(world, wish, base=self.game)
            self.assertLessEqual(len(view), LIMIT)
            self.assertEqual(unfold(view, hidden), world)
            self.assertIn(code, view)

    def test_a_wish_in_unknown_words_gets_the_helpers_most_of_the_game_uses(self):
        for wish in ('x', 'اجعل الثلج يتساقط في كل مكان'):
            view, _ = focus(self.game, wish)
            for helper in ('function getH(', 'function fwd('):
                self.assertIn(helper, self.game)
                self.assertIn(helper, view)

    def test_the_helpers_the_text_warns_about_exist_only_inside_a_function(self):
        warning = next(line for line in SYSTEM_PROMPT.split('\n') if 'defined inside another function' in line)
        names = re.findall(r'`(\w+)`', warning)
        self.assertGreater(len(names), 1)
        for name in names:
            with self.subTest(name=name):
                self.assertRegex(self.game, rf'(?m)^[ \t]+(?:const|let|function)\s+{name}\b')
                self.assertNotRegex(self.game, rf'(?m)^(?:const|let|var|function)\s+(?:[^\n]*,)?{name}\b')

    def test_a_lost_repeated_or_moved_part_is_noticed(self):
        view, hidden = focus(self.game, 'Add a dragon')
        lines = [line for line in view.split('\n') if line.startswith(MARK)]
        self.assertIsNone(unfold(view.replace(lines[3] + '\n', ''), hidden))
        self.assertIsNone(unfold(view.replace(lines[3], lines[3] + '\n' + lines[3]), hidden))
        self.assertIsNone(unfold(view.replace(lines[3], 'SWAP').replace(lines[4], lines[3]).replace('SWAP', lines[4]), hidden))

    def test_an_edit_that_writes_into_the_line_of_a_part_is_noticed(self):
        view, hidden = focus(self.game, 'Add a dragon')
        line = next(line for line, _ in hidden.values() if ', ' in line)
        name = line.split(', ')[-1]
        for other in ('mkDragon', 'function mkDragon(){\n  return 1;\n}'):
            self.assertIsNone(unfold(view.replace(line, line.replace(name, other)), hidden), other)
        # A line copied without its list of names still stands for the same part.
        self.assertEqual(unfold(view.replace(line, '  ' + line.split(' with ')[0]), hidden), self.game)

    def test_a_small_game_and_one_that_already_holds_such_a_line_are_shown_whole(self):
        for code in ('<p>small</p>', self.game + f'\n{MARK}3: 5 lines'):
            self.assertEqual(focus(code, 'Add a dragon'), (code, {}))

    def test_the_words_of_the_mark_inside_a_world_change_nothing(self):
        world = self.game.replace('</body>', f"<script>const sign='{MARK}TREASURE'</script></body>", 1)
        view, hidden = focus(world, 'Add a dragon', base=self.game)
        self.assertLessEqual(len(view), LIMIT)
        self.assertGreater(len(hidden), 100)
        self.assertEqual(unfold(view, hidden), world)

    def test_worlds_with_new_styles_and_scripts_in_odd_places_come_back_exactly(self):
        for added in ('\n<style>\n#big-score{position:fixed;top:8px}\n</style>\n', '\n\n\n<style>\n\n</style>\n\n',
                      '<style>#coins{color:gold}</style><script type="module">setInterval(()=>{},1000)</script>\n',
                      '<style>#a{color:red}</style><style>#b{color:red}</style>\n'):
            world = self.game.replace('</head>', added + '</head>', 1)
            for wish in ('Add a dragon', 'x', 'make the score bigger'):
                with self.subTest(added=added[:40], wish=wish):
                    view, hidden = focus(world, wish, base=self.game)
                    self.assertGreater(len(hidden), 100)
                    self.assertEqual(unfold(view, hidden), world)
        one_line = '<style></style><script type="module">' + 'x' * LIMIT
        self.assertEqual(unfold(*focus(one_line, 'Add a dragon')), one_line)

    def test_a_view_that_would_not_give_the_game_back_is_never_used(self):
        lines = self.game.count('\n') + 1
        with patch('app.backend.focus._parts', return_value=[(0, 900, 'PAGE'), (899, lines - 900, 'ONE LINE TWICE'), (lines - 900, lines, 'LOOP')]):
            self.assertEqual(focus(self.game, 'Add a dragon'), (self.game, {}))

    def test_a_long_run_of_blanks_costs_no_time(self):
        for line in ('// === castle' + ' ' * 3000 + 'notes', '// ' + '=' * 3000 + ' x', ' ' * 3000 + '// === a', '//// HIDDEN' + ' ' * 3000):
            world = self.game.replace('// ══════════════ ZIPLINE NETWORK', line + '\n// ══════════════ ZIPLINE NETWORK', 1)
            start = time.process_time()  # the clock on the wall also counts what else the computer does
            view, hidden = focus(world, 'Add a dragon', base=self.game)
            self.assertLess(time.process_time() - start, 5, line[:20])
            self.assertEqual(unfold(view, hidden), world)

    def test_a_wish_about_the_screen_brings_the_whole_stylesheet(self):
        styles = self.game[self.game.index('<style>'):self.game.index('</style>')]
        for wish in ('change the color of the HUD', 'make the score text pink', 'move the health bar to the top', 'make the minimap round',
                     'I cannot read the text, make it larger', 'make the start screen purple', 'make the buttons bigger'):
            self.assertIn(styles, focus(self.game, wish, base=self.game)[0], wish)
        view, _ = focus(self.game, 'Add a dragon', base=self.game)
        self.assertNotIn(styles, view)
        self.assertRegex(view, r'(?m)^//// HIDDEN \d+: \d+ lines with <style>, #overlay, #hud, ')

    def test_words_are_read_the_way_people_and_code_write_them(self):
        self.assertEqual(spoken_words('NPCs updateHUD zombies cities boxes grass'), ['npc', 'update', 'hud', 'zombie', 'city', 'box', 'grass'])

    def test_a_title_with_a_word_more_or_less_is_still_one_place(self):
        code = '\n'.join(['// ─── Hit test for aliens (alive + dead) ───', 'a();', '// ─── Hit test for NPCs (alive + dead bodies) ───', 'b();', '  // ═══ VEHICLE MENU ═══', 'c();'])
        found = lambda title, titles=True: (lambda place: place and code[place[0]:place[1]].strip())(_locate_anchor(code, title, titles))
        self.assertEqual(found('// ─── Hit test for aliens (alive + dead bodies) ───'), '// ─── Hit test for aliens (alive + dead) ───')
        self.assertEqual(found('// ═══ VEHICLE MENU SYSTEM ═══'), '// ═══ VEHICLE MENU ═══')
        for title in ('// ─── Hit test (alive + dead) ───', '// ═══ VEHICLES ═══', '// Something else', 'VEHICLE MENU SYSTEM', '// VEHICLE MENU SYSTEM'):
            self.assertIsNone(found(title), title)
        self.assertIsNone(found('// ═══ VEHICLE MENU SYSTEM ═══', titles=False))

    def test_only_a_section_title_can_be_quoted_loosely(self):
        code = '\n'.join(['// Cable from tower2 to post2', 'a();', '// ═══ LEVEL 2 CAVE ═══', 'b();'])
        for title in ('// Cable from tower1 to post1', '// Cable from tower2 to the post2 here', '// ═══ Cable from tower2 to post2 here ═══', '// ═══ LEVEL 1 CAVE ═══', '// ═══ LEVEL 2 CAVE ═══\nc();'):
            self.assertIsNone(_locate_anchor(code, title, True), title)
        self.assertEqual(_locate_anchor(code, '// ═══ LEVEL 2 CAVE AREA ═══', True), (code.index('// ═══'), code.index('\nb();')))


class FocusedEdit(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        self.addCleanup(self.db.close)
        self.game = GAME.read_text()

    def edit(self, wish, answer, source=None):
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
        result = run_agent('', wish, session, self.db, str(source or GAME), included_provider=provider)
        saved = self.db.get(GameVersion, result['version_id']) if result.get('version_id') else None
        return result, saved and Path(os.environ['VERSIONS_DIR'], saved.file_path).read_text(), shown

    def test_an_edit_changes_its_own_lines_and_nothing_else(self):
        mark = '// ══════════════ ZIPLINE NETWORK ══════════════\n'
        result, saved, shown = self.edit('Add a dragon', f'<<<SEARCH\n{mark}===\nconst dragon=1;\n{mark}>>>SEARCH\n<description>A dragon.</description>')
        self.assertEqual(saved, with_start(self.game.replace(mark, 'const dragon=1;\n' + mark), ''), result)
        self.assertIn('You receive the parts of the game HTML that matter here', shown['system'])
        self.assertIn('never remove or repeat a //// HIDDEN line', shown['text'])

    def test_two_changes_in_one_block_are_both_saved(self):
        # Seen on January 1, 2027: a === stood where one block should have ended and the next one begun.
        first, second = '// ══════════════ ZIPLINE NETWORK ══════════════\n', '// ══════════════ PARTICLES ══════════════\n'
        result, saved, _ = self.edit('Add a dragon', f'<description>A dragon.</description>\n<<<SEARCH\n{first}===\nconst dragon=1;\n{first}===\n{second}===\nconst fire=1;\n{second}>>>SEARCH')
        self.assertEqual(saved, with_start(self.game.replace(first, 'const dragon=1;\n' + first).replace(second, 'const fire=1;\n' + second), ''), result)

    def test_a_change_that_claude_revised_inside_of_its_block_is_not_saved_twice(self):
        # Both would stand in the game, and a name that is declared twice leaves it black.
        sky = '// ══════════════ PHYSICS TUNING ══════════════\n'
        before = self.db.query(GameVersion).count()
        for again in (sky, '  ' + sky, '// ══════════════ THE PHYSICS TUNING ══════════════\n', sky.strip() + '\n' + self.game.partition(sky)[2].partition('\n')[0] + '\n'):
            result, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n{sky}===\nconst dragon=1;\n{sky}===\n{again}===\nconst dragon=2;\n{again}>>>SEARCH\n<description>A dragon.</description>')
            self.assertIsNone(saved, again)
            self.assertTrue(result['error'], again)
        self.assertEqual(self.db.query(GameVersion).count(), before)

    def test_the_place_that_an_answer_names_is_the_start_of_the_saved_game(self):
        mark = '// ══════════════ ZIPLINE NETWORK ══════════════\n'
        answer = lambda place, name: f'<start>{place}</start>\n<<<SEARCH\n{mark}===\nconst {name}=1;\n{mark}>>>SEARCH\n<description>A {name}.</description>'
        result, castle, shown = self.edit('Add a castle', answer('meadow', 'castle'))
        self.assertEqual(castle, self.game.replace(mark, 'const castle=1;\n' + mark).replace(START, start_lines('meadow') + MARK_OF_THE_START))
        self.assertEqual(result['description'], 'A castle.')
        self.assertIn('The very first line of your answer is <start>meadow</start>, or beach, sea, desert, city, air, same or own in place of meadow.', shown['text'])
        # The next wish in this world is told where the player stands now, and may go somewhere else.
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, 'game.html')
            source.write_text(castle)
            for place, comment in (('meadow', MARK_OF_THE_START), ('sea', CHOSEN)):
                result, saved, shown = self.edit('Add a dragon', answer(place, 'dragon'), source)
                self.assertEqual(saved.count(start_lines(place) + comment), 1, result)
                self.assertEqual(saved.count(MARK_OF_THE_START) + saved.count(CHOSEN), 1)
                self.assertIn('The game starts on foot at the meadow, x=-450, z=862', shown['system'])
                self.assertIn('The very first line of your answer is <start>meadow</start>, or another place that the request names.', shown['text'])

    def test_the_line_that_names_the_place_never_becomes_code_or_chat(self):
        mark = '// ══════════════ ZIPLINE NETWORK ══════════════\n'
        code = 'function castle(){\n  const g=1;\n%s  return g;\n}\n'
        clean = self.edit('Add a castle', f'<start>meadow</start>\n<<<SEARCH\n{mark}===\n{code % ""}{mark}>>>SEARCH\n<description>A castle.</description>')[1]
        self.assertIn(code % '', clean)
        for name, answer in {'inside a function': f'<<<SEARCH\n{mark}===\n{code % ("<start>meadow</start>" + chr(10))}{mark}>>>SEARCH\n<description>A castle.</description>',
                             'first in the new code': f'<<<SEARCH\n{mark}===\n<start>meadow</start>\n{code % ""}{mark}>>>SEARCH\n<description>A castle.</description>',
                             'behind a block that nobody closed': f'<<<SEARCH\n{mark}===\n{code % ""}{mark}<start>meadow</start>\n<description>A castle.</description>',
                             'in the description': f'<<<SEARCH\n{mark}===\n{code % ""}{mark}>>>SEARCH\n<description><start>meadow</start>\nA castle.</description>'}.items():
            with self.subTest(name):
                result, saved, _ = self.edit('Add a castle', answer)
                self.assertEqual(result['description'], 'A castle.')
                self.assertEqual(saved, clean)

    def test_a_wish_for_another_start_needs_no_code(self):
        for line in ('', '---\n'):
            result, saved, _ = self.edit('Let me start at the beach', f'<start>beach</start>\n{line}<description>You start at the beach.</description>')
            self.assertEqual(saved, self.game.replace(START, start_lines('beach') + MARK_OF_THE_START), line)
            self.assertEqual(result['description'], 'You start at the beach.')
        # An answer in words that only begins with the line out of habit saves nothing, and neither does the start one has.
        for answer in ('<start>beach</start>\nI cannot do that.', '<start>same</start>\n<description>Nothing to do.</description>', '<start>air</start>\n<description>Nothing to do.</description>'):
            result, saved, _ = self.edit('Do something else', answer)
            self.assertIsNone(saved, answer)
            self.assertNotIn('<start>', result['message'])

    def test_a_block_that_cannot_be_read_is_never_saved_as_done(self):
        # The start alone would move, and the player would read about a castle that nobody built.
        for block in ('<<<<<<< SEARCH\na\n=======\nb\n>>>>>>> REPLACE', '```js\nconst castle=1;\n```', '<<< SEARCH\na\n===\nb\n>>> SEARCH', '<<<SEARCH>>>\na\n===\nb\n<<<END>>>', ''):
            for place in ('meadow', 'beach')[:2 if block else 1]:
                result, saved, _ = self.edit('Add a castle', f'<start>{place}</start>\n{block}\n<description>Added a big stone castle.</description>')
                self.assertIsNone(saved, (place, block))
                self.assertIsNone(result.get('version_id'))

    def test_the_two_places_that_always_fit_are_shown_once_and_named(self):
        world, frame = (line for line, _ in GOOD_PLACES)
        answer = f'<<<SEARCH\n{world}\n===\nconst castle=1;\n{world}\n>>>SEARCH\n<<<SEARCH\n{frame}\n===\n  castleFrame(dt);\n{frame}\n>>>SEARCH\n<description>A castle.</description>'
        result, saved, shown = self.edit('Add a castle', answer)
        code, _, said = shown['text'].partition('\n</current_game_code>')
        self.assertIn('The safest SEARCH text is one of these lines alone', said)
        # Two edits in a row may both write `const t=...` for every frame, and new things need new names.
        self.assertIn('put that code into its own { }', said)
        self.assertIn('names that the code does not have yet', said)
        for line in (world, frame):
            self.assertEqual((code.count(line), said.count(f'`{line}`'), self.game.count(line)), (1, 1, 1), line)
        self.assertEqual(saved, with_start(self.game.replace(world, 'const castle=1;\n' + world).replace(frame, '  castleFrame(dt);\n' + frame), ''), result)
        # A world in which one of them stands twice names only the other one.
        path = Path(os.environ['VERSIONS_DIR'], 'twice.html')
        path.write_text(self.game.replace(world, f'{world}\n// {world}'))  # as code it would be a saved draft, and that goes
        _, _, shown = self.edit('Add a castle', '<description>-</description>', path)
        said = shown['text'].partition('\n</current_game_code>')[2]
        self.assertEqual((said.count(world), said.count(f'`{frame}`')), (0, 1))
        # The second place is part of update() itself, behind no return but the one inside a mini game.
        update = self.game[self.game.index('\nfunction update(dt){'):self.game.index(frame)]
        self.assertEqual([line for line in update.split('\n') if re.match(r'(?:  )?return\b|  if\(.*\breturn\b', line)],
                         ['  if(zoneManager.activeZone){zoneManager.update(dt);return}'])

    def test_every_name_of_the_game_exists_at_the_first_place_also_in_the_public_worlds(self):
        # Code that runs before a name behind it is declared stops the whole game: the screen stays black.
        first, frame = (line for line, _ in GOOD_PLACES)
        for name, game in [('city', self.game), *((made['slug'], build_world(made, self.game)) for made in worlds())]:
            behind = game.partition(first)[2].partition('</script>')[0]
            late = re.findall(r'^(?:const|let|var|class)\s+([\w$]+)', behind, re.MULTILINE)
            # The stunt plane keeps the game's own showTip under a name there, for its own message filter only.
            # The ski race keeps its own names there. Nothing in front of them uses one before the first frame.
            own = {'plane': r'_tipOrig', 'ski': r'ski[A-Z]\w*|_skZ'}.get(name)
            self.assertEqual([word for word in late if not (own and re.fullmatch(own, word))], [], name)
            self.assertEqual(bool(late), bool(own), name)
            self.assertEqual([place.split('`')[1] for place in good_places(game, game)], [frame] if late else [first, frame], name)
            view, _ = focus(game, 'Add two more of them', base=self.game, limit=LIMIT)
            self.assertEqual((view.count(first), view.count(frame)), (1, 1), name)
        # A world with a name behind it is told the other place alone.
        late = self.game.replace(first, first + '\nconst castleStone=1;')
        self.assertEqual([place.split('`')[1] for place in good_places(late, late)], [frame])

    def test_the_log_names_the_line_of_our_city_that_a_refused_quote_is_most_like(self):
        with patch('builtins.print') as log:
            result, saved, _ = self.edit('Add a castle', '<<<SEARCH\n// ══════════════ PARTICLE SYSTEM ══════════════\n===\nconst castle=1;\n>>>SEARCH')
        self.assertIsNone(saved)
        self.assertEqual(result, {'error': NO_FIT, 'refused': True})
        said, = [call.args[1] for call in log.call_args_list if call.args[0] == '[Edit] refused:']
        self.assertEqual(said, "block 1 of 1 quotes no single place: 1 lines, 48 signs, found 0 times in what was shown and 0 times in the file, "
                               "first line 0 times, most like our line '// ══════════════ PARTICLES ══════════════'")

    def test_a_place_that_was_not_shown_is_never_changed(self):
        view, hidden = focus(self.game, 'Add a dragon', base=self.game, limit=LIMIT - len('Add a dragon'))
        line = next(line for _, text in hidden.values() for line in text.split('\n') if len(line) > 40 and self.game.count(line) == 1 and line not in view)
        result, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n{line}\n===\nGONE\n>>>SEARCH')
        self.assertIsNone(saved)
        self.assertEqual(result['error'], NO_FIT)

    def test_a_place_shown_once_is_clear_even_when_a_hidden_part_has_it_too(self):
        view, hidden = focus(self.game, 'Add a dragon', base=self.game, limit=LIMIT - len('Add a dragon'))
        away = '\n'.join(text for _, text in hidden.values())
        line = next(line for line in view.split('\n') if len(line.strip()) > 12 and view.count(line) == 1 and line in away)
        at = unfold(view.replace(line, 'CHANGED HERE'), hidden)
        _, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n{line}\n===\nCHANGED HERE\n>>>SEARCH')
        self.assertEqual(saved, with_start(at, ''))
        self.assertEqual(saved.count('CHANGED HERE'), 1)

    def test_an_edit_that_removes_a_hidden_part_is_not_saved(self):
        def answer(text):
            lines = text.split('\n')
            n = next(n for n, line in enumerate(lines) if line.startswith(MARK) and text.count(lines[n - 1]) == 1)
            return f'<<<SEARCH\n{lines[n - 1]}\n{lines[n]}\n===\n{lines[n - 1]}\n>>>SEARCH'
        result, saved, _ = self.edit('Add a dragon', answer)
        self.assertIsNone(saved)
        self.assertEqual(result['error'], NO_FIT)

    def test_an_answer_that_only_touches_the_line_of_a_part_is_never_saved(self):
        view, hidden = focus(self.game, 'Add a dragon', base=self.game, limit=LIMIT - len('Add a dragon'))
        name = next(name for name in (line.split(', ')[-1] for line, _ in hidden.values() if ', ' in line) if view.count(name) == 1)
        for other in ('mkDragon', 'function mkDragon(){\n  return 1;\n}', ''):
            result, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n{name}\n===\n{other}\n>>>SEARCH\n<description>A dragon flies over the city.</description>')
            self.assertIsNone(saved, other)
            self.assertNotIn('dragon flies', str(result.get('message')) + str(result.get('description')))

    def test_a_piece_of_the_line_of_a_part_is_no_place_to_write(self):
        # The rest of such a line would be saved as game code, or the new code would go behind </style>.
        view, hidden = focus(self.game, 'Add a dragon', base=self.game, limit=LIMIT - len('Add a dragon'))
        line = next(line for line, _ in hidden.values() if '<style>' in line)
        other = next(line for line, _ in hidden.values() if ', ' in line and '<style>' not in line)
        self.assertEqual(view.count('<style>'), 1, 'only the line of the part names the stylesheet')
        for piece in (other[:other.index(' lines') + 6], line[:line.index('<style>') + 7], '<style>', other.split(', ')[-1]):
            result, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n{piece}\n===\n{piece}\nconst dragon=1;\n>>>SEARCH')
            self.assertIsNone(saved, piece)
            self.assertEqual(result['error'], NO_FIT)

    def test_new_code_can_follow_the_whole_line_of_a_part(self):
        view, hidden = focus(self.game, 'Add a dragon', base=self.game, limit=LIMIT - len('Add a dragon'))
        line, part = next(value for value in hidden.values() if '<style>' not in value[0])
        _, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n{line}\n===\n{line}\nconst dragon=1;\n>>>SEARCH')
        self.assertEqual(saved, with_start(unfold(view.replace(line, line + '\nconst dragon=1;'), hidden), ''))
        self.assertEqual(saved.replace('\nconst dragon=1;', '', 1).replace(MARK_OF_THE_START, ''), self.game)
        self.assertIn(part, saved)

    def test_a_world_can_be_changed_again_after_an_edit_added_a_style_behind_a_blank_line(self):
        added = '\n<style>\n#big-score{position:fixed;top:8px}\n</style>\n</head>'
        world = self.game.replace('</head>', added, 1)
        with patch(f'{__name__}.GAME', Path(self.enterContext(tempfile.TemporaryDirectory())) / 'world.html'):
            GAME.write_text(world)
            for n in range(1, 3):  # the same world again: nothing doubles
                _, saved, _ = self.edit('Add a dragon', f'<<<SEARCH\n</body>\n===\n<i>{n}</i></body>\n>>>SEARCH')
                world = with_start(world.replace('</body>', f'<i>{n}</i></body>'), '')
                self.assertEqual(saved, world)
                GAME.write_text(saved)

    def test_a_very_long_wish_in_any_script_leaves_the_game_its_share(self):
        for letter in ('木', 'ש', '🐉'):
            _, _, shown = self.edit(letter * 40_000, 'No change')
            game = shown['text'].split('<current_game_code>\n')[1].split('\n</current_game_code>')[0]
            self.assertGreater(len(game), LEAST - 15_000, letter)
            self.assertLessEqual(len(game), LEAST, letter)

    def test_a_whole_page_in_the_answer_never_replaces_a_game_shown_in_parts(self):
        for page in ('<game_code><!DOCTYPE html><html>short</html></game_code>', '<!DOCTYPE html><html>short</html>'):
            result, saved, _ = self.edit('Add a dragon', page)
            self.assertIsNone(saved, result)


if __name__ == '__main__':
    unittest.main()
