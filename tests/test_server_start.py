"""The site answers first and copies everything afterwards. Real starts in a folder of their own; no network, no provider."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STARTS = r'''
import json, os, sqlite3, threading, time
from pathlib import Path
from app.backend import main
folder, copy, sleep, gate, idle, seen = Path(main.DATA_DIR) / 'recovery', main.snapshot, time.sleep, threading.Event(), threading.Event(), []
query = lambda statement: sqlite3.connect(Path(main.DATA_DIR) / 'openworld.db').execute(statement).fetchall()
copies = lambda: len(list(folder.glob('snapshot-*.zip')))
def copying(*where):
    on_main = threading.current_thread() is threading.main_thread()
    seen.append([on_main, 'auth_revision' in [row[1] for row in query('PRAGMA table_info(users)')]])
    if not on_main: gate.wait()
    return copy(*where)
def sleeping(seconds):
    if seconds < 3600: return sleep(seconds)
    idle.set(); threading.Event().wait()
main.snapshot, time.sleep = copying, sleeping
def start(name):
    seen.clear(); gate.clear(); idle.clear(); main.on_startup()
    result = results[name] = {'copies when it answers': copies(), 'answers': main.recovery_health(main.DATA_DIR)['ok']}
    gate.set(); idle.wait()  # until the copies of this start are made
    result.update({'copies made (before the site answers, new column there)': list(seen), 'copies afterwards': copies(),
                   'left': sorted(p.name for p in folder.iterdir() if p.suffix != '.zip')})
results = {}
start('first')
start('ordinary')
(folder / 'snapshot-1.partial').write_text('private'); (folder / 'tmp12345').mkdir(); (folder / 'tmp12345' / 'openworld.db').write_text('private')
db = sqlite3.connect(Path(main.DATA_DIR) / 'openworld.db'); db.execute('ALTER TABLE users DROP COLUMN auth_revision'); db.commit(); db.close()
start('older tables')
for old in folder.glob('snapshot-*.zip'): os.utime(old, (time.time() - 49 * 3600,) * 2)
start('old copy')
db = sqlite3.connect(Path(main.DATA_DIR) / 'openworld.db'); db.execute('CREATE VIRTUAL TABLE words USING fts5(word)'); db.commit(); db.close()
start('a table that cannot be tried')
class Enough(BaseException): pass
def failing(*where): tries.append(1); raise RuntimeError('a copy that fails')
def nap(seconds):
    if threading.current_thread() is not threading.main_thread(): return sleep(seconds)
    naps.append(seconds)
    if len(naps) == 3: raise Enough
main.snapshot, time.sleep = failing, nap
for just_copied in (False, True):
    tries, naps = [], []
    try: main._recovery_loop(just_copied)
    except Enough: results['tries in three rounds'] = [*results.get('tries in three rounds', []), [len(tries), *naps]]
print('RESULT' + json.dumps(results), flush=True)
os._exit(0)
'''


class ServerStart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            run = subprocess.run([sys.executable, '-W', 'ignore', '-c', STARTS], cwd=ROOT, capture_output=True, text=True, timeout=900, env={
                'PATH': os.environ['PATH'], 'HOME': folder, 'PYTHONPATH': str(ROOT), 'DATA_DIR': folder + '/data', 'VERSIONS_DIR': folder + '/versions',
                'JWT_SECRET': 'synthetic-start-secret-with-32-characters', 'SEED_DEMO_STORE': '0'})
        lines = [line for line in run.stdout.splitlines() if line.startswith('RESULT')]
        if not lines:
            raise AssertionError(run.stderr[-2000:])
        cls.starts = json.loads(lines[0][6:])

    def made(self, name):
        return self.starts[name]['copies made (before the site answers, new column there)']

    def test_an_ordinary_start_answers_before_its_copy(self):
        ordinary = self.starts['ordinary']
        self.assertEqual(self.made('ordinary'), [[False, True]], 'one copy, and not before the site answers')
        self.assertTrue(ordinary['answers'])
        self.assertEqual((ordinary['copies when it answers'], ordinary['copies afterwards']), (1, 2), 'the copy still comes')

    def test_the_first_start_has_a_copy_before_anybody_plays(self):
        self.assertEqual(self.made('first'), [[True, True]])
        self.assertTrue(self.starts['first']['answers'])

    def test_everything_is_copied_before_the_tables_change(self):
        self.assertEqual(self.made('older tables')[0], [True, False], 'the copy holds the tables as they were')
        self.assertEqual(self.made('older tables')[1:], [[False, True]])

    def test_without_a_copy_of_the_last_two_days_the_copy_comes_first(self):
        self.assertEqual(self.made('old copy'), [[True, True]])
        self.assertTrue(self.starts['old copy']['answers'])

    def test_when_the_tables_cannot_be_tried_the_copy_comes_first(self):
        self.assertEqual(self.made('a table that cannot be tried'), [[True, True], [False, True]])

    def test_no_unfinished_copy_stays(self):
        self.assertEqual([start['left'] for start in self.starts.values() if 'left' in start], [[]] * 5)

    def test_copies_go_on_after_one_that_fails(self):
        self.assertEqual(self.starts['tries in three rounds'], [[3, *[12 * 3600] * 3], [2, *[12 * 3600] * 3]])


if __name__ == '__main__':
    unittest.main()
