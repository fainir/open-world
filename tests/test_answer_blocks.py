"""An answer of the model is read completely or not at all, also when it slips in the lines around its code."""
import re
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import test_security  # installs the existing disposable SQLite environment first

from app.backend.answer_blocks import declared_twice, read_blocks, without_saved_draft, without_stray_ends
from app.backend.game_security import game_response
from app.backend.worlds import build_world, worlds

TAGS = '<description>A dragon flies over the city.</description>\n<suggestions>[]</suggestions>\n'
ONE = '<<<SEARCH\nlet a=1;\n===\nconst dragon=1;\nlet a=1;\n>>>SEARCH\n'
TWO = '<<<SEARCH\n// SKY\n===\nfly(dt);\n// SKY\n>>>SEARCH\n'
PREFIX = 'ant' + 'ml:'  # some models write their tool calls with it
FIRST, SECOND = ('let a=1;', 'const dragon=1;\nlet a=1;'), ('// SKY', 'fly(dt);\n// SKY')


class AnswerBlocks(unittest.TestCase):
    def test_every_slip_with_one_reading_gives_the_blocks_that_were_meant(self):
        both = ONE + TWO
        for name, answer in {
            'as asked': both + TAGS,
            'the description first': TAGS + both,
            'a description of several lines': '<description>\nA dragon flies.\nIt is big.\n</description>\n<suggestions>[]</suggestions>\n' + both,
            'a sentence between two blocks': 'Here it is.\n' + ONE + '\nNow the flight:\n' + TWO + TAGS,
            'a quoted line in a sentence of its own': ONE + 'The line\nlet a=1;\nis still there.\n' + TWO + TAGS,
            'the other word at the end': both.replace('>>>SEARCH', '>>>REPLACE') + TAGS,
            'words behind the last line': both.replace('>>>SEARCH', '>>>>>>> REPLACE the sky') + TAGS,
            'the signs of a merge': both.replace('<<<SEARCH', '<<<<<<< SEARCH').replace('===', '=======').replace('>>>SEARCH', '>>>>>>> REPLACE') + TAGS,
            'all in a frame': '```\n' + both + '```\n' + TAGS,
            'a sign too many': both.replace('<<<SEARCH', '<<<<SEARCH').replace('>>>SEARCH', '>>>>SEARCH') + TAGS,
            'a rule behind every block': both.replace('>>>SEARCH\n', '>>>SEARCH\n===\n') + TAGS,
            'lines of a text around the blocks': '---\n' + ONE + '...\n---\n' + TWO + '---\n' + TAGS,
            'a title with a rule under it': 'The dragon\n===\n' + ONE + 'The flight\n===\n' + TWO + TAGS,
            # Three wishes of January 1, 2027 were refused for a tag in the code that ended and that nobody had opened.
            'the end of the script behind the last code': TAGS + ONE + TWO.replace('>>>SEARCH', '</script>\n>>>SEARCH'),
            'the end of the page behind the last code': TAGS + ONE + TWO.replace('>>>SEARCH', '</script>\n</body>\n</html>\n\n>>>SEARCH'),
            'the end of the page behind every block': both.replace('>>>SEARCH', '  </script>  \n</body> </html>\n>>>SEARCH') + TAGS,
            'the end of the script in place of the last line': TAGS + ONE + TWO.replace('>>>SEARCH\n', '</script>\n'),
            'the end of what we give the game in': both.replace('>>>SEARCH', '</current_game_code>\n>>>SEARCH') + TAGS,
            'the end of an answer behind a mark on the same line': both.replace('\n>>>SEARCH', '\n</answer>>>>SEARCH') + TAGS,
            # The slips that saved answers really had.
            'a second === before the end': both.replace('>>>SEARCH', '===\n>>>SEARCH') + TAGS,
            'a second === as the end': both.replace('>>>SEARCH', '===') + TAGS,
            'no last line before the next block': ONE.replace('>>>SEARCH\n', '\n\n') + TWO + TAGS,
            'no last line before the description': ONE + TWO.replace('>>>SEARCH\n', '\n') + TAGS,
            'half a tag in front of the last line': both.replace('>>>SEARCH', '</\n>>>SEARCH') + TAGS,
            'signs in front of the last line': both.replace('>>>SEARCH', '</>>>SEARCH') + TAGS,
            'and one more': both.replace('>>>SEARCH', '</>>>>SEARCH') + TAGS,
            'a misspelt last line': both.replace('>>>SEARCH', '</<SEARCH') + TAGS,
            'only the word as last line': both.replace('>>>SEARCH', 'SEARCH') + TAGS,
            'a closing tag as last line': both.replace('>>>SEARCH', '</SEARCH>') + TAGS,
            'the word and then the last line': both.replace('>>>SEARCH', 'SEARCH\n>>>SEARCH') + TAGS,
            'the end of a description in front of the last line': both.replace('>>>SEARCH', '</description>\n>>>SEARCH') + TAGS,
            'the ends of a tool call in front of the last line': both.replace('>>>SEARCH', '</parameter>\n' * 51 + '>>>SEARCH') + TAGS,
            'the ends of a tool call as last line': both.replace('>>>SEARCH', '  </parameter>\n</invoke>\n</function_calls>') + TAGS,
            'the end of a tool call as the very last line': (TAGS + both.replace('>>>SEARCH', '</invoke>')).strip(),
            'the ends of a tool call with a prefix': both.replace('>>>SEARCH', '</' + PREFIX + 'parameter>\n</' + PREFIX + 'invoke>\n>>>SEARCH') + TAGS,
            'the signs behind the word': both.replace('>>>SEARCH', 'SEARCH>>>') + TAGS,
            'the word, a second === and the next block': both.replace('>>>SEARCH', 'SEARCH\n===') + TAGS,
            'the word, a second === and the last line': both.replace('>>>SEARCH', 'SEARCH\n===\n>>>SEARCH') + TAGS,
            'the last line behind the code': both.replace('\n>>>SEARCH', ' >>>SEARCH') + TAGS,
            'the next first line behind the code': both.replace('\n>>>SEARCH\n<<<SEARCH', '<<<SEARCH') + TAGS,
            'the description behind the code': (both + TAGS).replace('\n>>>SEARCH\n<desc', '<desc'),
            'no first line behind another block': ONE + '\n' + TWO.replace('<<<SEARCH\n', '') + TAGS,
            'two changes in one block': both.replace('>>>SEARCH\n<<<SEARCH\n', '===\n') + TAGS,
            'the description first, then two changes in one block': TAGS + both.replace('>>>SEARCH\n<<<SEARCH\n', '===\n\n'),
            # Nothing stands behind the last block when the description came first.
            'the answer ends without a last line': TAGS + both[:-len('>>>SEARCH\n')],
            'the answer ends with a second ===': TAGS + both.replace('>>>SEARCH', '==='),
            'the answer ends with the word': TAGS + both.replace('>>>SEARCH', 'REPLACE'),
        }.items():
            with self.subTest(name):
                blocks, shape = read_blocks(answer)
                self.assertEqual(blocks, [FIRST, SECOND], shape)

    def test_what_has_no_single_reading_is_not_read_at_all(self):
        for name, answer in {
            'a rule in the middle of the code': ONE.replace('const dragon=1;\n', 'const dragon=1;\n===\n') + TAGS,
            'no rule': ONE.replace('===\n', '') + TAGS,
            'four rules, which make no pairs': (ONE + TWO).replace('>>>SEARCH\n<<<SEARCH\n', '===\nlet b=2;\n===\n') + TAGS,
            'two changes in one block, the second without new code': (ONE + TWO).replace('>>>SEARCH\n<<<SEARCH\n', '===\n').replace('fly(dt);\n// SKY\n>>>', '>>>') + TAGS,
            'two changes in one block that never ends': (ONE + TWO).replace('>>>SEARCH\n<<<SEARCH\n', '===\n').replace('>>>SEARCH\n', '') + TAGS,
            # Rules that belong to the code itself: a title between two lines of signs, in a comment and in a text.
            'a title in a comment': ONE.replace('const dragon=1;\n', '/*\n=====\nTHE SKY\n=====\n*/\nconst dragon=1;\n') + TAGS,
            'a title in a comment that begins with a line of code': ONE.replace('const dragon=1;\n', '/* const a=1;\n=====\nTHE SKY\n=====\n*/\nconst dragon=1;\n') + TAGS,
            'a title in a text': ONE.replace('const dragon=1;\n', 'const sign=`The sign;\n=====\nTHE SKY\n=====\n`;\n') + TAGS,
            'a title in a tag': ONE.replace('const dragon=1;\n', '<pre>\n=====\nTHE SKY\n=====\n</pre>\n') + TAGS,
            'a function that goes on behind a rule': ONE.replace('const dragon=1;\n', 'function fly(){\n=====\n// SKY\n=====\n}\n') + TAGS,
            'two first lines': '<<<SEARCH\n' + ONE + TAGS,
            'no quote': '<<<SEARCH\n===\nconst dragon=1;\n>>>SEARCH\n' + TAGS,
            'code behind the end': ONE + 'const more=1;\n>>>SEARCH\n' + TAGS,
            'code and a rule behind the end': ONE + 'const more=1;\n===\n>>>SEARCH\n' + TAGS,
            'code behind the end, and only the word': ONE + 'const more=1;\nSEARCH\n' + TAGS,
            'an unknown last line': ONE.replace('>>>SEARCH', '<<<END') + TAGS,
            'signs without a word': ONE.replace('>>>SEARCH', '>>>\n>>>SEARCH') + TAGS,
            'a frame that ends in the code': '```\n' + ONE.replace('>>>SEARCH', '```') + TAGS,
            'the only block has another first line': ONE.replace('<<<SEARCH', '<<<SEARCH the sky') + TAGS,
            'a second block with another first line and no last one': ONE + TWO.replace('<<<SEARCH', '<<<SEARCH the sky').replace('>>>SEARCH\n', '') + TAGS,
            'the word right under the rule': ONE.replace('===\n', '===\nREPLACE\n') + TAGS,
            'the last line one line too early': ONE.replace('let a=1;\n>>>SEARCH\n', '>>>SEARCH\nlet a=1;\n') + TAGS,
            # Without a last line the code has to be complete, or a sentence or an open bracket would stop the game.
            'a sentence behind the code': ONE.replace('>>>SEARCH', '\nThe dragon flies over the city:') + TWO + TAGS,
            'a sentence in brackets behind the code': ONE.replace('>>>SEARCH', 'Now the sky (press E to ride it)') + TWO + TAGS,
            'a remark in brackets behind the code': ONE.replace('>>>SEARCH', '(it glows)') + TWO + TAGS,
            'a sentence with a call behind the code': ONE.replace('>>>SEARCH', 'Now fly(dt) moves it') + TWO + TAGS,
            'a sentence in front of the signs of a merge': ONE.replace('>>>SEARCH', 'Now the sky') + TWO.replace('<<<SEARCH', '<<<<<<< SEARCH') + TAGS,
            'a sentence and the end of a description in the code': ONE.replace('>>>SEARCH', 'A dragon flies.</description>\n>>>SEARCH') + TWO + TAGS,
            'a sentence that ends in a call': ONE.replace('>>>SEARCH', 'Now the loop calls fly(dt)') + TWO + TAGS,
            'a bracket left open': ONE.replace('>>>SEARCH\n', 'function fly(){\n  up();\n') + TWO + TAGS,
            # Where nothing follows either, the answer may have broken off. Without the quoted line the game would have lost it.
            'no last line and no description': ONE.replace('>>>SEARCH\n', ''),
            'nothing behind the rule at the very end': TAGS + '<<<SEARCH\nlet a=1;\n===\n',
            'the quoted line does not come back at the very end': TAGS + '<<<SEARCH\nlet a=1;\n===\nscene.add(dragon);\n',
            'one of two quoted lines does not come back at the very end': TAGS + '<<<SEARCH\nlet a=1;\nfly(dt);\n===\nlet a=2;\nscene.add(dragon);\n',
            'it ends in the middle of a quoted line': TAGS + '<<<SEARCH\nlet a=1;\nfly(dt);\n===\nlet a=1;\nfly(dt);\nlet a=\n',
            'only a similar name comes back at the very end': TAGS + '<<<SEARCH\nlet a=1;\n===\nlet about=1;\n',
        }.items():
            with self.subTest(name):
                self.assertIsNone(read_blocks(answer)[0])

    def test_a_line_that_can_be_no_code_is_never_saved(self):
        lines = ['</>>>', '</>', '>>', '===>', '>>>;', '<<', '<< the sky', '==', '=', '**', '/', '\\', '<!--', '<<<search>>>', '[/SEARCH]', '---', '...', '->', '"', '#', '<|endoftext|>', '</END>', '/* x */ </search>',
                 '=== The sky ===', '```js here', '@@ -1,2 +3,4 @@', 'x=1;</script>', '<function_calls>',
                 '<parameter name="content">', f'<{PREFIX}invoke name="edit">', f'x=1;</{PREFIX}parameter>', 'x=1;</parameter>']
        for line in lines:
            for answer in (ONE.replace('>>>SEARCH', line + '\n>>>SEARCH'), ONE.replace('>>>SEARCH', line) + TWO, ONE.replace('const dragon', line + '\nconst dragon')):
                self.assertIsNone(read_blocks(answer + TAGS)[0], line)
        # The end of something alone behind the last code is left out. In front of code nobody knows what it means.
        for line in ('</search>', '</answer>', '</thinking>', '</code>', '</Description>', '</script>', '</style>', '</BODY></HTML>'):
            self.assertEqual(read_blocks(ONE.replace('>>>SEARCH', line + '\n>>>SEARCH') + TAGS)[0], [FIRST], line)
            self.assertEqual(read_blocks(ONE.replace('>>>SEARCH', line) + TWO + TAGS)[0], [FIRST, SECOND], line)
            self.assertIsNone(read_blocks(ONE.replace('const dragon', line + '\nconst dragon') + TAGS)[0], line)
        for signs in ('/', '=', '**', '\\', '"', '# ', '- '):
            self.assertIsNone(read_blocks(ONE.replace('>>>SEARCH', signs + '>>>SEARCH') + TAGS)[0], signs)
        # The log says what is wrong when the signs of the lines do not.
        self.assertEqual([read_blocks(ONE.replace('const dragon', line + '\nconst dragon'))[1] for line in ('</script>', '</p><p>\ny=2;</DIV></b>', '</secretcastle>', '<parameter name="a">')],
                         ['S.=.s, a tag ends that nobody opened: script in line 1 of 3', 'S.=.s, a tag ends that nobody opened: div in line 2 of 4, b in line 2 of 4',
                          'S.=.s, a tag ends that nobody opened: unknown in line 1 of 3', 'S.=.s, a tag of the answer in the code'])

    def test_the_end_of_the_page_behind_the_last_code_is_left_out(self):
        def read(*blocks):
            return read_blocks(TAGS + ''.join(f'<<<SEARCH\n{quote}\n===\n{code}\n>>>SEARCH\n' for quote, code in blocks))[0]
        # What the quote ends itself stays, and so does what the new code opened. Code needs no semicolon, and a comment may stand behind it.
        for quote, code in (('</body>', '<b>1</b>\n</body>'), ('draw();\n</script>', 'fly();\n</script>'), ('<p>Map</p>', '<p>Map</p>\n<div>\n<b>1</b>\n</div>'),
                            ('let a=1;', 'hud.innerHTML=`<ul>\n<li>1</li>\n</ul>`;\nlet a=1;'), ('let a=1;', 'let a=1;\nfly(); // over the city'), ('let a=1;', 'let a=2'), ('let a=1;', '// no second <script> here\nlet a=1;'),
                            ('.hud{}', '.hud{color:red}\n/* the map */')):
            for ends in ('', '\n</html>', '</html>' if code.endswith('</div>') else '\n\n</html>\n', '\n</answer>\n</html>'):
                self.assertEqual(read((quote, code + ends)), [(quote, code)], ends)
        # The end of the page shows that the answer did not break off. So the last line of the block may be missing behind any code.
        for code in ('let a=1;\nfly(); // over the city', 'let a=1;\nlet b=2'):
            self.assertEqual(read_blocks(TAGS + f'<<<SEARCH\nlet a=1;\n===\n{code}\n</script>\n')[0], [('let a=1;', code)])
            self.assertEqual(read_blocks(TAGS + f'<<<SEARCH\nlet a=1;\n===\n{code}\n'), (None, 'TTS.=.'))
            self.assertIsNone(read_blocks(f'<<<SEARCH\nlet a=1;\n===\n{code}\n</script>\n')[0])
        self.assertEqual(read_blocks(TAGS + '<<<SEARCH\nlet a=1;\n===\nlet a=1;\n</div>\n')[1], 'TTS.=., a tag ends that nobody opened: div in line 2 of 2')
        # Of two changes only the one that ended the script by mistake loses its last line.
        ends = ('draw();\n</script>', 'fly();\n</script>')
        self.assertEqual(read(ends, ('let a=1;', 'let a=1;\n</script>')), [ends, ('let a=1;', 'let a=1;')])

    def test_an_end_that_may_be_meant_is_not_left_out(self):
        def read(*blocks):
            return read_blocks(TAGS + ''.join(f'<<<SEARCH\n{quote}\n===\n{code}\n>>>SEARCH\n' for quote, code in blocks))[0]
        for blocks in (
            # A part of the page: perhaps the rest shall stand outside of it, perhaps its beginning is missing.
            *([('<b>1</b>', f'<b>1</b>\n</{name}>')] for name in ('div', 'p', 'h5', 'details', 'canvas', 'secretbox')), [('let a=1;', 'let a=1;\n</div>\n</body>')],
            [('<p>Map</p>', '<div>\n<p>Map</p>'), ('let a=1;', 'let a=1;\n</div>')],
            # Something opens it: another change, the quote, or the lines in front of it, and then the one too many stands further up.
            [('<p>Map</p>', '<p>Map</p>\n<style>'), ('<p>Help</p>', '.hud{}\n</style>')], [('<style>', '.hud{}\n</style>')], [('<p>Map</p>', '<p>Map</p>\n</style>\n<style>\n.hud{}\n</style>')],
            [('</style>\n<p>Map</p>', '<p>Map</p>'), ('.hud{}', '.hud{}\n</style>')],
            # A word in a comment or a text opens nothing, and a browser ends the script of the game at the first </script>.
            [('let a=1;', '// no second <script> here\nlet a=1;\n</script>\n</body>')], [('let a=1;', "a.text='<script>';\nlet a=1;\n</script></body>")],
            [('let a=1;', '// <script>\nlet a=1;</script>\n</body>')], [('let a=1;', '// <script>\nlet a=1;\n</SCRIPT> // the end\n</body>')],
            [('let a=1;', '// <script>\nlet a=1;\n</script>\n<!-- the end -->\n</body>')],
            # What is left is not a change that stands on its own, or more than a page has was left out.
            [('let a=1;', '</script>')], [('let a=1;', 'let a=1;\nNow the dragon flies over\n</script>')], [('let a=1;', 'function fly(){\n  up();\n</script>')],
            [('let a=1;', 'let a=1;\n}\nloop();\n})();\n</script>')], [('let a=1;', 'let a=1;' + '\n</body>' * 9)],
        ):
            self.assertIsNone(read(*blocks), blocks)

    def test_new_code_may_open_and_close_tags(self):
        for quote, code in (('</body>', '<div id="hud">\n<b>SEARCH</b>\n</div>\n</body>'), ('<p>A</p>', '<P>A</p>'), ('</div>\n</div>', '</div>\n<br>\n</div>'),
                            ('let a=1;', "let a=1;\nhud.innerHTML='<b>'+a+'</b>';\nfor(let i=0;i<b.length;i++)b[i]>>=1;"), ('<div>', '<div class="a">'), ('<div>', '<div></div>'),
                            ('</body>', '<!--\nThe sky\n-->\n</body>'), ('<!-- the\nsky -->', '<!-- a -->'), ('<!-- the', '<!-- a'), ('sky -->', 'dragon -->'), ('while(a-->0)', 'while(b-->0)'), ('while(a-->0)', 'while(a>0)')):
            self.assertEqual(read_blocks(f'<<<SEARCH\n{quote}\n===\n{code}\n>>>SEARCH\n{TAGS}')[0], [(quote, code)])

    def test_the_last_block_without_a_last_line_may_replace_what_it_quotes(self):
        for quote, code in (('let a=1;', 'let  a = 2;'), ("showTip('Flying!')", "showTip('A dragon!')"), ('scene.fog=new THREE.Fog(1);', 'scene.fog=null;'),
                            ('<h1>OPEN WORLD</h1>', '<h1>DRAGON WORLD</h1>'), ('// SKY', 'fly(dt);\n// SKY'), ('function up(x){', 'function up(x){\n  if(x)return;')):
            self.assertEqual(read_blocks(f'{TAGS}<<<SEARCH\n{quote}\n===\n{code}\n')[0], [(quote, code)])

    def test_three_changes_in_one_block(self):
        packed = '<<<SEARCH\n' + '\n===\n'.join(('a();', 'b();', 'c();', 'd();', 'e();', 'f();\ng();')) + '\n>>>SEARCH\n'
        self.assertEqual(read_blocks(packed + TAGS), ([('a();', 'b();'), ('c();', 'd();'), ('e();', 'f();\ng();')], 'S.=.=.=.=.=.sTT, several changes in one block'))
        # The log does not call a block with an even number of rules so.
        self.assertEqual(read_blocks(packed.replace('===\nf();', 'f();') + TAGS), (None, 'S.=.=.=.=.sTT'))

    def test_a_second_rule_ends_the_code_whatever_it_looks_like(self):
        self.assertEqual(read_blocks(f'<<<SEARCH\nlet a=1;\n===\nlet a=2; // the dragon\n===\n{TAGS}')[0], [('let a=1;', 'let a=2; // the dragon')])

    def test_a_block_without_new_code_deletes(self):
        for end in ('>>>SEARCH\n', '>>>REPLACE\n', '===\n>>>SEARCH\n', ''):
            self.assertEqual(read_blocks('<<<SEARCH\n<p>GONE</p>\n===\n' + end + ONE + TAGS)[0], [('<p>GONE</p>', ''), FIRST], end)
        # A line that opens a bracket does not go without a word, nor does a line whose block has no first line.
        self.assertIsNone(read_blocks('<<<SEARCH\nfunction up(x){\n===\n' + ONE + TAGS)[0])
        self.assertIsNone(read_blocks(ONE + 'let b=2;\n===\n>>>SEARCH\n' + TAGS)[0])

    def test_code_that_only_resembles_a_mark_stays_code(self):
        for line in ('// SEARCH', '  >>> 0;', 'SEARCH: 1,', "const search='<<<';", '// ====', 'a===b', '<search>', '/>', '>', '//', '*/', '// END', '<!-- END -->', '=> 1', '"end",', '["end"],'):
            code = f'const hash=(a*31)\n{line}\nlet a=1;'
            self.assertEqual(read_blocks(f'<<<SEARCH\nlet a=1;\n===\n{code}\n>>>SEARCH\n{TAGS}')[0], [('let a=1;', code)], line)
        # A button that says SEARCH, with and without the last line. And a tag in front of the last line on the same line.
        code = '<button>\nSEARCH\n</button>\n</body>'
        for end in ('\n>>>SEARCH\n', '\n', '>>>SEARCH\n', ' >>>SEARCH\n'):
            self.assertEqual(read_blocks(f'<<<SEARCH\n</body>\n===\n{code}{end}{TAGS}')[0], [('</body>', code)], end)

    def test_an_answer_in_words_has_no_blocks(self):
        for answer in ('I cannot do that.', TAGS, 'Your plan\n=========\nA dragon.', ''):
            self.assertEqual(read_blocks(answer)[0], [], answer)

    def test_the_shape_has_a_sign_for_every_kind_of_line_and_no_word(self):
        answer = 'SECRET\n' + ONE.replace('>>>SEARCH', '===\nSECRET\n<<<SECRET\n<<<END SECRET\n<<<REPLACE SECRET\nSEARCH\n>>>SEARCH SECRET') + '```secret\n' + TAGS
        self.assertEqual(read_blocks(answer), (None, '.S.=.=.?ERmsFTT'))
        self.assertLess(len(read_blocks('>>>SEARCH\n' * 5000)[1]), 400)

    def test_empty_lines_around_a_quote_do_not_belong_to_it(self):
        # "// SKY" and an empty line, replaced by a text that ends with "// SKY", made a comment of the next line of the game.
        for quote in ('\n  // SKY', '  // SKY\n', '\n \n  // SKY\n\t\n'):
            self.assertEqual(read_blocks(f'<<<SEARCH\n{quote}\n===\n  fly(dt);\n  // SKY\n>>>SEARCH\n')[0], [('  // SKY', '  fly(dt);\n  // SKY')])
        self.assertEqual(read_blocks('<<<SEARCH\na();\n\nb();\n===\n\nc();\n\n>>>SEARCH\n')[0], [('a();\n\nb();', '\nc();\n')])

    def test_every_edit_of_the_ready_made_worlds_is_read(self):
        worlds = sorted((Path(__file__).parents[1] / 'app' / 'worlds').glob('*.txt'))
        self.assertGreater(len(worlds), 11)
        for path in worlds:
            edits = path.read_text(encoding='utf-8').partition('\n\n')[2]
            plain = re.findall('<<<SEARCH\n+(.*?)\n+===\n(.*?)\n>>>SEARCH', edits, re.DOTALL)
            self.assertTrue(read_blocks(edits)[0] == plain, path.name)

    def test_a_game_that_was_saved_with_a_stray_end_is_sent_without_it(self):
        city = (Path(__file__).parents[1] / 'index.html').read_text(encoding='utf-8')
        good, line = game_response(Path(__file__).parents[1] / 'index.html').body, 'let introTime=0;\n'
        self.assertEqual(city.count(line), 1)
        with TemporaryDirectory() as directory:
            file = Path(directory) / 'world.html'
            for ends in ('</\n', '</description>\n', '  </parameter>\n' * 51):
                file.write_text(city.replace(line, line + ends), encoding='utf-8')
                self.assertTrue(game_response(file).body == good, ends[:20])
                self.assertEqual(file.read_text(encoding='utf-8'), city.replace(line, line + ends))
        for world in worlds():
            html = build_world(world, city)
            self.assertTrue(without_stray_ends(html) == html, world['slug'])

    def test_a_change_that_was_written_twice_counts_once_in_its_last_version(self):
        # November 18, 2026 and January 2, 2027: both worlds stayed black, and the second one had been shared.
        draft = '<<<SEARCH\nlet a=1;\n===\n// DRAGON\nconst dragon=1;\n// It flies\nfunction fly(dt){\n  dragon+=dt;\n}\nlet a=1;\n>>>SEARCH\n'
        final = draft.replace('// It flies\n', '')
        last = ('let a=1;', '// DRAGON\nconst dragon=1;\nfunction fly(dt){\n  dragon+=dt;\n}\nlet a=1;')
        self.assertEqual(read_blocks(draft + final + TWO + TAGS)[0], [last, SECOND])
        self.assertEqual(read_blocks(draft + TWO + draft + final + TAGS)[0], [SECOND, last])
        self.assertEqual(read_blocks(draft + final.replace('\nlet a=1;\n===', '\n  let a=1;\n===') + TAGS)[0], [('  let a=1;', last[1])])
        self.assertEqual(read_blocks(draft + final.replace('const dragon', 'const wing=2;\nconst dragon') + TAGS)[0][0][1].count('dragon=1'), 1)
        # Another name, another place, or nothing declared: these are two changes.
        for other in (final.replace('function fly', 'function swim'), final.replace('let a=1;', 'let b=1;')):
            self.assertEqual(len(read_blocks(draft + other + TAGS)[0]), 2, other)
        plain = '<<<SEARCH\n// SKY\n===\nscore++;\n// SKY\n>>>SEARCH\n'
        self.assertEqual(len(read_blocks(plain + plain + TAGS)[0]), 2)

    def test_a_name_counts_twice_only_in_one_scope_of_one_script(self):
        def names(text):
            return [name for name, *_ in declared_twice(text)]
        self.assertEqual(names('const a=1;\nfunction b(){\n}\nconst a=2;\nfunction b(){\n}'), ['a', 'b'])
        self.assertEqual(names('function f(){\nconst a=1;\n}\nfunction g(){\nconst a=1;\n}\nconst a=1;'), [])
        self.assertEqual(names('<script>\nconst a=1;\n</script>\n<script type="module">\nconst a=1;\n</script>'), [])
        self.assertEqual(names('const a=1;\n  const a=2;\nvar c;\nvar c;'), [])
        self.assertEqual(names('function f(){\nlet a=1;\nlet a=2;\n}'), ['a'])

    def test_a_game_that_was_saved_with_its_draft_is_sent_without_it(self):
        city, line = (Path(__file__).parents[1] / 'index.html').read_text(encoding='utf-8'), 'let introTime=0;\n'
        self.assertEqual(declared_twice(city), [])
        for world in worlds():
            self.assertEqual(declared_twice(build_world(world, city)), [], world['slug'])
        draft = 'const dragon=new THREE.Group();\n// It flies\nfunction fly(dt){\n  dragon.position.y+=dt;\n}\n'
        final = draft.replace('// It flies\n', '')
        with TemporaryDirectory() as directory:
            file = Path(directory) / 'world.html'
            file.write_text(city.replace(line, final + line), encoding='utf-8')
            good = game_response(file).body
            black = city.replace(line, draft + final + line)
            file.write_text(black, encoding='utf-8')
            self.assertTrue(game_response(file).body == good)
            self.assertEqual(file.read_text(encoding='utf-8'), black)
        # Something that the last version does not have: nobody knows what was meant, so nothing is taken away.
        odd = city.replace(line, draft + 'const wing=1;\n' + final + line)
        self.assertTrue(without_saved_draft(odd) == odd)

    def test_no_game_holds_up_the_server(self):
        for text in ('const a=1;\n' * 100000, ''.join(f'const a{n}=1;\n' for n in range(50000)) * 2, '{' * 500000, '{}' * 300000, '{\nconst a=1;\n' * 50000):
            start = time.process_time()
            without_saved_draft(text)
            self.assertLess(time.process_time() - start, 1, text[:30])

    def test_no_answer_holds_up_the_server(self):
        # One answer of 5 KB full of these signs once held up every other visitor for six seconds.
        for text in ('<<<SEARCH\n' * 300 + '===\n' * 600, '<<<SEARCH\nx\n' * 300 + '===\nx\n' * 600, '<<<SEARCH\n' + 'x\n' * 20000, '<<<SEARCH\n' + '\n' * 20000,
                     ONE + 'x\n\n' * 10000, 'x\n>>>SEARCH\n' * 10000, 'x' + ' ' * 100000, '<' * 100000, 'x SEARCH ' * 10000, '<<<SEARCH\nx\n===\nx' + '\n' * 60000 + 'x',
                     '<<<SEARCH\nx\n===\n' + 'SEARCH\n' * 15000 + 'x', ONE + 'x\n===\n' * 15000, '<<<SEARCH\n' + 'x\n===\n' * 15000, '<<<SEARCH\nx\n===\nx\n===\n' * 6000, '<<<SEARCH\n' + 'x\n\n===\n' * 15001 + 'x\n>>>SEARCH\n',
                     '<<<SEARCH\nx;\n===\nx;\n===\nx;\n===\nx;\n>>>SEARCH\n' * 2500,
                     TAGS + '<<<SEARCH\nx\n===\n' + 'a(b)' * 30000 + 'x', TAGS + '<<<SEARCH\n' + 'x\n' * 30000 + '===\n' + 'y\n' * 30000, TAGS + ONE + 'a(' * 60000,
                     TAGS + '<<<SEARCH\n' + 'ab\n' * 20000 + '===\n' + 'aa\n' * 20000 + 'ab\n',
                     '<<<SEARCH\nx\n===\n' + '<b></i>' * 15000 + '\n>>>SEARCH\n', '<<<SEARCH\nx;\n===\nx;\n' + '</b>\n' * 20000 + '>>>SEARCH\n', '<<<SEARCH\nx;\n===\nx;\n</b>\n>>>SEARCH\n' * 3000,
                     '<<<SEARCH\nx;\n===\n' + '<i>\n' * 20000 + '</html>\n' * 8 + '>>>SEARCH\n', '<<<SEARCH\nx;\n===\nx;' + '</html>' * 14000 + '\n>>>SEARCH\n',
                     ''.join(f'<<<SEARCH\n<t{n}>\n===\n<t{n}>\n</html>\n>>>SEARCH\n' for n in range(2200)), '<<<SEARCH\nx;\n===\nconst a=1;\nx;\n>>>SEARCH\n' * 2500, '=' * 100000 + 'x', '<' * 50000 + '=' * 50000 + 'x', ONE + 'x\n' * 60000):
            start = time.process_time()
            read_blocks(text)
            self.assertLess(time.process_time() - start, 1, text[:30])


if __name__ == '__main__':
    unittest.main()
