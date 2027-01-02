"""Synthetic local beta acceptance. No live gateway/model/account request."""
import asyncio,base64,hashlib,json,os,re,secrets,subprocess,threading,time,unittest,uuid
from datetime import datetime,timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import test_security
import httpx
from app.backend.database import init_db,SessionLocal
from app.backend.models import ChatMessage,IncludedCreation,ChatSession,GameVersion,User
from app.backend.auth import create_access_token
from app.backend.main import app
from app.backend import included_ai as beta
from app.backend.request_limits import _buckets
from app.backend.wish_start import with_start
from app.backend.agent import CUT_OFF,NEXT_TRY,NO_FIT,PUBLICATION_LOCK,_shape

class IncludedBeta(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        init_db();_buckets.clear();self.db=SessionLocal();self.db.query(IncludedCreation).delete();self.db.commit()
        self.guest=secrets.token_urlsafe(32);self.headers={'X-OpenWorld-Guest':self.guest}
        session=ChatSession(guest_access_hash=hashlib.sha256(self.guest.encode()).hexdigest());self.db.add(session);self.db.flush()
        filename=uuid.uuid4().hex+'.html';Path(os.environ['VERSIONS_DIR'],filename).write_text('<!doctype html><html><body>OLD_BETA_MARKER</body></html>')
        version=GameVersion(session_id=session.id,version_number=0,description='Synthetic beta base',file_path=filename);self.db.add(version);self.db.commit()
        self.payload={'message':'Add a small blue building','session_id':session.id,'current_version_id':version.id,'funding':'included','request_id':str(uuid.uuid4())}
        self.client=httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='https://test.invalid')
    async def asyncTearDown(self):await self.client.aclose();self.db.close()
    def answer(self,reason='end_turn'):
        return SimpleNamespace(stop_reason=reason,content=[SimpleNamespace(type='text',text='<<<SEARCH\nOLD_BETA_MARKER\n===\nNEW_BETA_MARKER\n>>>SEARCH\n<description>A small blue building appeared.</description><suggestions>[]</suggestions>')])
    async def post(self,payload=None,headers=None):return await self.client.post('/api/chat',json=payload or self.payload,headers=headers or self.headers)
    async def lookup(self,guest=None,reference=None):
        return await self.client.get('/api/creation-result',headers={
            'X-OpenWorld-Guest':self.guest if guest is None else guest,
            'X-OpenWorld-Creation':self.payload['request_id'] if reference is None else reference,
        })
    async def test_default_off_never_calls_or_consumes(self):
        with patch.object(beta,'generate') as provider,patch('app.backend.agent.anthropic.Anthropic') as direct:
            self.assertFalse((await self.client.get('/api/creation-allowance',headers=self.headers)).json()['enabled'])
            result=await self.post();self.assertEqual(result.status_code,503);self.assertEqual(result.json()['dispatched'],False);provider.assert_not_called();direct.assert_not_called()
        self.assertEqual(self.db.query(IncludedCreation).count(),0)
    async def test_guest_success_real_patch_and_replay_without_charge(self):
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',return_value=self.answer()) as provider,patch('app.backend.agent.anthropic.Anthropic') as direct:
            first=await self.post();self.assertEqual(first.status_code,200,first.text);again=await self.post();self.assertEqual(again.status_code,200);self.assertEqual(first.json()['version_id'],again.json()['version_id']);self.assertEqual(provider.call_count,1);direct.assert_not_called()
        version=self.db.get(GameVersion,first.json()['version_id']);self.assertIn('NEW_BETA_MARKER',Path(os.environ['VERSIONS_DIR'],version.file_path).read_text());self.assertEqual(first.json()['included_remaining'],1)
        self.assertEqual(len(provider.call_args.args),2);self.assertNotIn(self.guest,json.dumps(provider.call_args.args));self.assertNotIn('api_key',provider.call_args.kwargs)
    async def test_included_anchors_target_the_exact_original_source(self):
        from app.backend.agent import _minify_game_code
        previous=self.db.get(GameVersion,self.payload['current_version_id'])
        source='<!doctype html>\n<html>\n<head><style>\n    body { color: white; background: black; }\n</style></head>\n<body>\n    <div id="exact-anchor"  data-label="two  spaces">OLD_BETA_MARKER</div>\n<script>\n    const label = "two  spaces"; // retained source context\n</script>\n</body></html>'
        anchor='    <div id="exact-anchor"  data-label="two  spaces">OLD_BETA_MARKER</div>'
        self.assertEqual(source.count(_minify_game_code(anchor)),0)
        original=Path(os.environ['VERSIONS_DIR'],previous.file_path);original.write_text(source)
        def exact(system,messages,**kwargs):
            prompt=messages[-1]['content'];self.assertIn('<current_game_code>\n'+source+'\n</current_game_code>',prompt)
            self.assertIn('exact original source',prompt);self.assertIn('anchors each occur once',prompt)
            return SimpleNamespace(stop_reason='end_turn',content=[SimpleNamespace(type='text',text='<<<SEARCH\n'+anchor+'\n===\n'+anchor.replace('OLD_BETA_MARKER','NEW_BETA_MARKER')+'\n>>>SEARCH\n<description>The marker changed.</description>')])
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',side_effect=exact) as provider:
            result=await self.post();self.assertEqual(result.status_code,200,result.text);self.assertEqual(provider.call_count,1)
        changed=self.db.get(GameVersion,result.json()['version_id']);self.assertEqual(Path(os.environ['VERSIONS_DIR'],changed.file_path).read_text(),source.replace('OLD_BETA_MARKER','NEW_BETA_MARKER'))
        self.assertEqual(original.read_text(),source)
    async def edit(self, source, text):
        previous = self.db.get(GameVersion, self.payload['current_version_id'])
        Path(os.environ['VERSIONS_DIR'], previous.file_path).write_text(source)
        answer = SimpleNamespace(stop_reason='end_turn', content=[SimpleNamespace(type='text', text=text)])
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', return_value=answer) as provider:
            result = await self.post()
        version_id = result.json().get('version_id')
        saved = Path(os.environ['VERSIONS_DIR'], self.db.get(GameVersion, version_id).file_path).read_text() if version_id else None
        return result, saved, provider

    async def test_included_patch_lands_when_only_the_anchor_spacing_changed(self):
        source = '<script>\n    function sky(){\n        paint(0x88bbdd);\n\n        fog( 1 );\n    }\n</script>'
        result, saved, _ = await self.edit(source,
            '<<<SEARCH\n  paint(0x88bbdd);  \n  fog( 1 );\n===\n        paint(0x6633aa);\n        fog( 2 );\n>>>SEARCH')
        self.assertEqual(result.status_code, 200, result.text)
        self.assertIn('paint(0x6633aa);\n        fog( 2 );\n    }', saved)
        self.assertNotIn('0x88bbdd', saved)

    async def test_included_patch_accepts_the_replace_ending_and_a_deletion(self):
        result, saved, _ = await self.edit('<body><p>KEEP</p><p>GONE</p><p>OLD</p></body>',
            '<<<SEARCH\n<p>GONE</p>\n===\n>>>REPLACE\n<<<SEARCH\n<p>OLD</p>\n===\n<p>NEW</p>\n>>>REPLACE')
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(saved, '<body><p>KEEP</p><p>NEW</p></body>')

    async def test_a_block_without_its_closing_line_ends_where_the_next_one_starts(self):
        source = '<script>\nconst charG=new Group();\nfunction animate(){\n  // WALKING\n  walk();\n}\n</script>'
        result, saved, _ = await self.edit(source,
            '<<<SEARCH\nconst charG=new Group();\n===\nfunction updateDragon(){}\nconst charG=new Group();\n'
            '<<<SEARCH\n  // WALKING\n===\n  updateDragon();\n  // WALKING\n>>>SEARCH\n<description>A dragon.</description>')
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(saved, '<script>\nfunction updateDragon(){}\nconst charG=new Group();\nfunction animate(){\n  updateDragon();\n  // WALKING\n  walk();\n}\n</script>')

    async def test_the_last_block_without_its_closing_line_ends_at_the_description(self):
        result, saved, _ = await self.edit('<body><p>GONE</p><p>OLD</p></body>',
            '<<<SEARCH\n<p>GONE</p>\n===\n<<<SEARCH\n<p>OLD</p>\n===\n<p>NEW</p>\n<description>New words.</description>')
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(saved, '<body><p>NEW</p></body>')

    async def test_a_slip_around_the_code_does_not_cost_the_wish(self):
        source = '<script>\nlet introTime=0;\nfunction update(dt){\n  // SKY\n}\n</script>'
        built = '<script>\nfunction fly(dt){}\nlet introTime=0;\nfunction update(dt){\n  fly(dt);\n  // SKY\n}\n</script>'
        tags = '<description>A dragon flies.</description>\n<suggestions>["Make it red"]</suggestions>\n'
        first = '<<<SEARCH\nlet introTime=0;\n===\nfunction fly(dt){}\nlet introTime=0;\n'
        second = '  // SKY\n===\n  fly(dt);\n  // SKY\n'
        for name, text in {
            # On December 29, 2026 three of seven refused wishes had a rule too many and two no last line behind their last block.
            'a second rule': tags + first + '===\n>>>SEARCH\n<<<SEARCH\n' + second + '===\n>>>SEARCH',
            'the answer ends with the code': tags + first + '>>>SEARCH\n<<<SEARCH\n' + second,
            # Before, the call of a function was lost here without a word, or the function that is called.
            'the second block has no first line': first + '>>>SEARCH\n\n' + second + '>>>SEARCH\n' + tags,
        }.items():
            with self.subTest(name):
                self.payload['request_id'] = str(uuid.uuid4()); self.db.query(IncludedCreation).delete(); self.db.commit()
                result, saved, _ = await self.edit(source, text)
                self.assertEqual(result.status_code, 200, result.text)
                self.assertEqual(saved, built)
                self.assertEqual((result.json()['description'], result.json()['suggestions']), ('A dragon flies.', ['Make it red']))

    async def test_an_answer_that_cannot_be_read_completely_is_never_saved(self):
        for text in [
            '<<<SEARCH\nOLD\n===\nNEW\n>>>SEARCH\n<<<SEARCH\n</body>\n===\n<p>Never closed</p></body>\nI added a line.',
            '<<<SEARCH\nOLD\n===\nNEW\n<<<END\n>>>SEARCH',
            '<<<SEARCH\nOLD\n===\nNEW\n===\nNEWER\n>>>SEARCH',
            '```\n<<<SEARCH\nOLD\n===\nNEW\n```\n<description>New words.</description>',
            '<<<SEARCH\nOLD\n===\nNEW\n>>>SEARCH\nMORE\n>>>SEARCH\n<description>New words.</description>',
            '<description>New words.</description>\n<<<SEARCH\nOLD\n===\nNEW\nThat is all.',
        ]:
            self.payload['request_id'] = str(uuid.uuid4());self.db.query(IncludedCreation).delete();self.db.commit()
            result, saved, _ = await self.edit('<body>OLD</body>', text)
            self.assertEqual(result.status_code, 400, text)
            self.assertEqual(result.json()['detail'], NO_FIT)
            self.assertIsNone(saved)

    async def test_loose_spacing_never_guesses_between_two_places(self):
        result, saved, _ = await self.edit('<script>\n    jump( 1 );\n    walk();\n        jump( 1 );\n    walk();\n</script>',
            '<<<SEARCH\n jump( 1 );\n walk();\n===\nfly();\n>>>SEARCH')
        self.assertEqual(result.status_code, 400)
        self.assertIsNone(saved)

    async def test_large_wishes_are_told_to_build_one_visible_part(self):
        _, _, provider = await self.edit('<body>OLD</body>', '<<<SEARCH\nOLD\n===\nNEW\n>>>SEARCH')
        prompt = provider.call_args.args[1][-1]['content']
        self.assertIn('build its most visible part now', prompt)
        self.assertIn('Always return at least one SEARCH/REPLACE block', prompt)

    async def test_ambiguous_included_patch_still_preserves_all_previous_versions(self):
        previous=self.db.get(GameVersion,self.payload['current_version_id']);original=Path(os.environ['VERSIONS_DIR'],previous.file_path)
        source='<!doctype html><html><body><p>REPEATED_MARKER</p><p>REPEATED_MARKER</p></body></html>';original.write_text(source)
        count=self.db.query(GameVersion).filter(GameVersion.session_id==self.payload['session_id']).count()
        answer=SimpleNamespace(stop_reason='end_turn',content=[SimpleNamespace(type='text',text='<<<SEARCH\nREPEATED_MARKER\n===\nNEW_MARKER\n>>>SEARCH')])
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',return_value=answer) as provider:
            result=await self.post();self.assertEqual(result.status_code,400);self.assertEqual(result.json()['detail'],NO_FIT)
            again=await self.post();self.assertEqual(again.status_code,409);self.assertEqual(provider.call_count,1)
        self.assertEqual(original.read_text(),source);self.assertEqual(self.db.query(GameVersion).filter(GameVersion.session_id==self.payload['session_id']).count(),count)
    MISFIT = '<<<SEARCH\nWORDS_OF_A_VISITOR stand nowhere\n===\nNEW\n>>>SEARCH\n<description>Added a castle.</description>'
    def told(self, text):
        return SimpleNamespace(stop_reason='end_turn', content=[SimpleNamespace(type='text', text=text)])
    def chat(self):
        self.db.expire_all()
        return [(m.role, m.content) for m in self.db.query(ChatMessage).filter_by(session_id=self.payload['session_id']).order_by(ChatMessage.created_at)]

    async def test_a_refused_wish_can_be_sent_again_and_the_next_answer_knows_why(self):
        again = {**self.payload, 'request_id': str(uuid.uuid4())}
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', side_effect=[self.told(self.MISFIT), self.answer()]) as provider:
            first = await self.post()
            self.assertEqual(first.status_code, 400, first.text)
            self.assertEqual(first.json(), {'detail': NO_FIT, 'code': 'not_applied', 'dispatched': True, 'included_remaining': 1, 'session_id': self.payload['session_id']})
            self.assertEqual((await self.lookup()).json(), {'status': 'failed'})
            self.assertEqual(self.chat(), [('user', self.payload['message']), ('assistant', NO_FIT)])
            # Nothing happens by itself: the old reference stays used up, only a new one of the visitor asks again.
            self.assertEqual((await self.post()).status_code, 409)
            self.assertEqual(provider.call_count, 1)
            self.assertNotIn('Your last answer', provider.call_args.args[1][-1]['content'])
            second = await self.client.post('/api/chat/again', json=again, headers=self.headers)
            self.assertEqual(second.status_code, 200, second.text)
            self.assertEqual(second.json()['included_remaining'], 0)
            messages = provider.call_args.args[1]
            self.assertEqual([m['role'] for m in messages], ['user', 'assistant', 'user'])
            self.assertEqual(messages[1]['content'], NO_FIT)
            self.assertTrue(messages[-1]['content'].endswith(NEXT_TRY[NO_FIT]))
            # The two tries a day stay two.
            third = await self.post({**self.payload, 'request_id': str(uuid.uuid4())})
            self.assertEqual((third.status_code, third.json()['code'], provider.call_count), (429, 'daily_limit', 2))
        saved = self.db.get(GameVersion, second.json()['version_id'])
        self.assertIn('NEW_BETA_MARKER', Path(os.environ['VERSIONS_DIR'], saved.file_path).read_text())

    async def test_an_answer_that_was_cut_off_is_followed_by_a_smaller_one(self):
        cut = beta.IncludedError('invalid_result', CUT_OFF, dispatched=True, status=502)
        for first in (cut, self.answer('max_tokens')):
            self.db.query(IncludedCreation).delete(); self.db.query(ChatMessage).delete(); self.db.commit()
            with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', side_effect=[first, self.answer()]) as provider:
                result = await self.post({**self.payload, 'request_id': str(uuid.uuid4())})
                self.assertEqual((result.json()['detail'], result.json()['dispatched'], result.json()['session_id']), (CUT_OFF, True, self.payload['session_id']))
                self.assertEqual(self.chat()[-1], ('assistant', CUT_OFF))
                self.assertEqual((await self.post({**self.payload, 'request_id': str(uuid.uuid4())})).status_code, 200)
                self.assertTrue(provider.call_args.args[1][-1]['content'].endswith(NEXT_TRY[CUT_OFF]))
        # The next wish after a saved one is told nothing about it.
        self.db.query(IncludedCreation).delete(); self.db.commit()
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', return_value=self.told(self.MISFIT)) as provider:
            await self.post({**self.payload, 'message': 'Make it red', 'request_id': str(uuid.uuid4())})
            self.assertNotIn('Your last answer', provider.call_args.args[1][-1]['content'])

    async def test_a_refusal_is_not_added_to_a_chat_that_was_closed_meanwhile(self):
        def closes(*args, **kwargs):
            with SessionLocal() as db:
                db.query(ChatMessage).filter_by(session_id=self.payload['session_id']).delete()
                db.query(ChatSession).filter_by(id=self.payload['session_id']).delete(); db.commit()
            return self.told(self.MISFIT)
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', side_effect=closes):
            result = await self.post()
        self.assertEqual(result.status_code, 400, result.text)
        self.assertNotIn('session_id', result.json())
        self.assertEqual(self.chat(), [])

    def shared_world(self, text='<body>OLD_BETA_MARKER of somebody else</body>'):
        """A game that somebody else has shared, with its address /v/<id>."""
        owner = ChatSession(guest_access_hash='e' * 64); self.db.add(owner); self.db.flush()
        name = uuid.uuid4().hex + '.html'; Path(os.environ['VERSIONS_DIR'], name).write_text(text)
        game = GameVersion(session_id=owner.id, version_number=3, description='Shared', file_path=name, is_shared=True, share_slug=uuid.uuid4().hex)
        self.db.add(game); self.db.commit()
        return game.id, owner.id

    async def test_a_refused_wish_for_somebody_elses_game_goes_on_in_its_own_copy(self):
        game, owner = self.shared_world()
        wish = lambda **more: {'message': 'Add a castle', 'current_version_id': game, 'funding': 'included', 'request_id': str(uuid.uuid4()), **more}
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', side_effect=[self.told(self.MISFIT), self.answer()]) as provider:
            first = await self.post(wish())
            self.assertEqual((first.status_code, first.json()['code']), (400, 'not_applied'), first.text)
            chat = first.json()['session_id']
            # The page still shows the address of the shared game, so the next try names both. So does a reload.
            second = await self.client.post('/api/chat/again', json=wish(session_id=chat), headers=self.headers)
            self.assertEqual(second.status_code, 200, second.text)
            self.assertTrue(provider.call_args.args[1][-1]['content'].endswith(NEXT_TRY[NO_FIT]))
        self.assertEqual(second.json()['session_id'], chat)
        # One copy of the shared game and the saved change, nothing else.
        self.assertEqual([v.version_number for v in self.db.query(GameVersion).filter_by(session_id=chat).order_by(GameVersion.version_number)], [0, 2])
        saved = self.db.get(GameVersion, second.json()['version_id'])
        self.assertEqual(Path(os.environ['VERSIONS_DIR'], saved.file_path).read_text(), '<body>NEW_BETA_MARKER of somebody else</body>')
        self.assertEqual(self.db.query(GameVersion).filter_by(session_id=owner).count(), 1)

    async def test_a_wish_for_somebody_elses_game_never_lands_in_a_chat_about_another_game(self):
        game, _ = self.shared_world()
        mine = self.payload['session_id']
        for before in ('an untouched copy of another game', 'a saved change'):
            self.db.query(IncludedCreation).delete(); self.db.commit()
            with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', return_value=self.answer()):
                if before == 'a saved change':
                    self.assertEqual((await self.post({**self.payload, 'request_id': str(uuid.uuid4())})).status_code, 200)
                count = self.db.query(GameVersion).filter_by(session_id=mine).count()
                result = await self.post({**self.payload, 'current_version_id': game, 'request_id': str(uuid.uuid4())})
            self.assertEqual(result.status_code, 200, (before, result.text))
            self.assertNotEqual(result.json()['session_id'], mine)
            self.assertEqual(self.db.query(GameVersion).filter_by(session_id=mine).count(), count)
            saved = self.db.get(GameVersion, result.json()['version_id'])
            self.assertEqual(Path(os.environ['VERSIONS_DIR'], saved.file_path).read_text(), '<body>NEW_BETA_MARKER of somebody else</body>')
        # Somebody else's private game stays out of reach.
        self.db.get(GameVersion, game).is_shared = False; self.db.commit(); self.db.query(IncludedCreation).delete(); self.db.commit()
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate') as provider:
            self.assertEqual((await self.post({**self.payload, 'current_version_id': game, 'request_id': str(uuid.uuid4())})).status_code, 404)
        provider.assert_not_called()

    async def test_a_refusal_waits_for_a_snapshot_without_stopping_the_server(self):
        held, longest = threading.Event(), 0
        def snapshot():
            with PUBLICATION_LOCK:
                held.set(); time.sleep(.8)
        async def others():
            nonlocal longest
            while not done.is_set():
                before = time.perf_counter(); await asyncio.sleep(.01); longest = max(longest, time.perf_counter() - before)
        def slow_answer(*args, **kwargs):
            threading.Thread(target=snapshot).start(); held.wait(5)
            return self.told(self.MISFIT)
        done = asyncio.Event(); watcher = asyncio.create_task(others())
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', side_effect=slow_answer):
            result = await self.post()
        done.set(); await watcher
        self.assertEqual(result.json()['session_id'], self.payload['session_id'])
        self.assertLess(longest, .5, 'the server stood still while the refusal waited')

    async def test_a_refusal_that_cannot_be_written_down_is_still_told(self):
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', return_value=self.told(self.MISFIT)), \
             patch('app.backend.agent.ChatMessage', side_effect=RuntimeError('database is locked')), patch('builtins.print') as log:
            result = await self.post()
        self.assertEqual((result.status_code, result.json()), (400, {'detail': NO_FIT, 'code': 'not_applied', 'dispatched': True, 'included_remaining': 1}))
        self.assertEqual((await self.lookup()).json(), {'status': 'failed'})
        self.assertIn('[Edit] a refusal was not kept in its chat: RuntimeError', [' '.join(map(str, call.args)) for call in log.call_args_list])

    async def test_an_account_that_was_closed_meanwhile_gets_the_reason_too(self):
        user = User(email=secrets.token_hex(6) + '@example.invalid', username=secrets.token_hex(6), password_hash='x'); self.db.add(user); self.db.commit()
        user_id, headers = user.id, {**self.headers, 'Authorization': 'Bearer ' + create_access_token(user.id)}
        def closes(*args, **kwargs):
            with SessionLocal() as db:
                db.query(User).filter_by(id=user_id).delete(); db.commit()
            return self.told(self.MISFIT)
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', side_effect=closes):
            result = await self.post({'message': 'Add a castle', 'funding': 'included', 'request_id': str(uuid.uuid4())}, headers)
        self.assertEqual((result.status_code, result.json()['detail'], result.json()['dispatched']), (400, NO_FIT, True), result.text)

    async def test_with_an_own_key_the_next_try_knows_why_as_well(self):
        body = {'message': 'Add a castle', 'funding': 'byok', 'api_key': 'synthetic-own-provider-key'}
        for first, why in ((self.told(self.MISFIT), NO_FIT), (self.answer('max_tokens'), CUT_OFF)):
            with patch('app.backend.agent.anthropic.Anthropic') as direct:
                direct.return_value.messages.create.return_value = first
                refused = await self.post(body)
                self.assertEqual((refused.status_code, refused.json()['detail']), (400, why), refused.text)
                self.assertEqual(set(refused.json()), {'detail', 'session_id'})
                await self.post({**body, 'session_id': refused.json()['session_id']})
                self.assertTrue(direct.return_value.messages.create.call_args.kwargs['messages'][-1]['content'].endswith(NEXT_TRY[why]))

    async def test_the_log_of_a_refused_answer_has_sizes_and_no_words(self):
        told = {
            '<<<SEARCH\n// ══════════════ PARTICLES ══════════════ WORDS_OF_A_VISITOR\n===\nNEW\n>>>SEARCH': 'no single place: 1 lines, ',
            '<<<SEARCH\nOLD\n===\nWORDS_OF_A_VISITOR\n===\n<<<WORDS_OF_A_VISITOR\n>>>SEARCH': 'its blocks cannot be read: S.=.=?s',
            '<<<SEARCH\nOLD\n===\nOLD\n>>>SEARCH\n<description>WORDS_OF_A_VISITOR</description>': '1 blocks change nothing',
            '<<<SEARCH\nWORDS_OF_A_VISITOR': 'its blocks cannot be read: S.',
            # Two changes in one block count only when they quote two places of the game.
            '<<<SEARCH\nOLD\n===\nOLD\nNEW;\n===\nWORDS_OF_A_VISITOR\n===\nWORDS_OF_A_VISITOR\n>>>SEARCH': 'block 2 of 2 quotes no single place: 1 lines, ',
            '<<<SEARCH\nOLD\n===\nOLD\nNEW;\n===\nOLD\n===\nWORDS_OF_A_VISITOR;\n>>>SEARCH': 'several changes in one block quote the same place',
            # No browser runs a game that declares a name twice, so it is never saved.
            '<<<SEARCH\nOLD\n===\nOLD\nconst WORDS_OF_A_VISITOR=1;\nconst WORDS_OF_A_VISITOR=2;\n>>>SEARCH': 'the game would declare 1 names twice',
        }
        for text, why in told.items():
            self.db.query(IncludedCreation).delete(); self.db.commit()
            self.payload['request_id'] = str(uuid.uuid4())
            with patch('builtins.print') as log:
                result, saved, _ = await self.edit('<body>OLD</body>', text)
            lines = [' '.join(map(str, call.args)) for call in log.call_args_list if '[Edit]' in str(call.args)]
            self.assertIsNone(saved); self.assertEqual(result.json()['detail'], NO_FIT)
            self.assertEqual(len(lines), 1, text); self.assertIn(why, lines[0]); self.assertNotIn('WORDS_OF', lines[0])
        # What it names is a line of our own city, never the quote.
        self.assertEqual(_shape('// ══════════════ PARTICLES ══════════════ castle', 'x', 'x', 'const a=1;\n// ══════════════ PARTICLES ══════════════'),
                         "1 lines, 49 signs, found 0 times in what was shown and 0 times in the file, first line 0 times, most like our line '// ══════════════ PARTICLES ══════════════'")

    def test_serialized_quote_overhead_is_refused_before_transport(self):
        with patch.dict(os.environ,{'OPENWORLD_INCLUDED_AI_ENABLED':'1','JWT_SECRET':'a'*64}),patch.object(beta,'build_opener') as opener:
            with self.assertRaises(beta.IncludedError) as caught:
                beta.generate('Synthetic bounds',[{'role':'user','content':'"'*(beta.MAX_CONTEXT_BYTES//2)}],request_id=str(uuid.uuid4()),actor='a'*64,network='b'*64)
            self.assertEqual(caught.exception.code,'context_limit');self.assertIs(caught.exception.dispatched,False);opener.assert_not_called()
    async def test_actor_daily_limit_is_persistent(self):
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',return_value=self.answer()) as provider:
            for _ in range(2):
                response=await self.post({**self.payload,'request_id':str(uuid.uuid4())});self.assertEqual(response.status_code,200,response.text)
            self.db.close();self.db=SessionLocal()
            response=await self.post({**self.payload,'request_id':str(uuid.uuid4())});self.assertEqual(response.status_code,429);self.assertEqual(response.json()['code'],'daily_limit');self.assertEqual(provider.call_count,2)
    async def test_ip_limit_survives_new_guest_ids(self):
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',return_value=SimpleNamespace(stop_reason='end_turn',content=[SimpleNamespace(type='text',text='Synthetic counted response')])) as provider:
            for i in range(5):
                body={'message':'A small blue building','funding':'included','request_id':str(uuid.uuid4())}
                response=await self.post(body,{'X-OpenWorld-Guest':secrets.token_urlsafe(32)})
                self.assertEqual(response.status_code,200 if i<4 else 429,response.text)
            self.assertEqual(provider.call_count,4)
    async def test_unknown_outcome_held_and_never_falls_back(self):
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',side_effect=beta.IncludedError('uncertain','Result unknown')) as provider,patch('app.backend.agent.anthropic.Anthropic') as direct:
            self.assertEqual((await self.post()).status_code,503)
            result=await self.lookup()
            self.assertEqual(result.status_code,200)
            self.assertEqual(result.json(),{'status':'unknown'})
            self.assertEqual(result.headers['cache-control'],'no-store')
            self.assertEqual((await self.post()).status_code,409)
            self.assertEqual(provider.call_count,1);direct.assert_not_called()
        self.db.expire_all();self.assertEqual(self.db.get(IncludedCreation,self.payload['request_id']).status,'unknown')
    async def test_terminal_gateway_failure_is_counted_without_a_saved_version(self):
        from io import BytesIO
        from urllib.error import HTTPError

        gateway_body = {
            'ok': False, 'dispatched': True, 'request_id': self.payload['request_id'],
            'error': {'code': 'invalid_result', 'message': 'PRIVATE_GATEWAY_TEXT'},
        }
        version_count = self.db.query(GameVersion).filter_by(session_id=self.payload['session_id']).count()
        error = HTTPError(beta.GATEWAY, 502, 'Bad gateway', {}, BytesIO(json.dumps(gateway_body).encode()))
        with (patch.object(beta, 'ready', return_value=True),
              patch.object(beta, 'build_opener') as opener,
              patch('app.backend.agent.anthropic.Anthropic') as direct):
            opener.return_value.open.side_effect = error
            result = await self.post()
            self.assertEqual(result.status_code, 502)
            self.assertEqual(result.json()['code'], 'invalid_result')
            self.assertIs(result.json()['dispatched'], True)
            self.assertEqual(result.json()['included_remaining'], 1)
            self.assertEqual(result.json()['detail'], CUT_OFF)
            self.assertEqual(result.json()['session_id'], self.payload['session_id'])
            self.assertNotIn('PRIVATE_GATEWAY_TEXT', result.text)
            lookup = await self.lookup()
            self.assertEqual(lookup.status_code, 200)
            self.assertEqual(lookup.json(), {'status': 'failed'})
            self.assertEqual((await self.post()).status_code, 409)
            opener.return_value.open.assert_called_once()
            direct.assert_not_called()
            signed_request = opener.return_value.open.call_args.args[0]
            messages = json.loads(signed_request.data)['input']['messages']
            self.assertIn('shortest exact unique SEARCH anchors', messages[-1]['content'])
        self.db.expire_all()
        self.assertEqual(self.db.query(GameVersion).filter_by(session_id=self.payload['session_id']).count(), version_count)

    async def test_a_long_design_is_sent_once_and_stays_known_in_the_next_edit(self):
        design = ('Rule one of my game. ' * 750).strip()  # 15,749 characters: people paste whole game designs
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', return_value=self.answer()) as provider:
            first = await self.post({**self.payload, 'message': design})
            self.assertEqual(first.status_code, 200, first.text)
            sent = provider.call_args.args[1]
            self.assertEqual([m['role'] for m in sent], ['user'])
            self.assertEqual(sent[0]['content'].count(design), 1)
            provider.return_value = SimpleNamespace(stop_reason='end_turn', content=[SimpleNamespace(type='text',
                text='<<<SEARCH\nNEW_BETA_MARKER\n===\nNEXT_BETA_MARKER\n>>>SEARCH')])
            second = await self.post({**self.payload, 'message': 'Now build rule two', 'request_id': str(uuid.uuid4()),
                                      'current_version_id': first.json()['version_id']})
            self.assertEqual(second.status_code, 200, second.text)
        sent = provider.call_args.args[1]
        self.assertEqual([m['role'] for m in sent], ['user', 'assistant', 'user'])
        self.assertEqual(sent[0]['content'], design)
        self.assertEqual(sum(m['content'].count('Now build rule two') for m in sent), 1)

    async def test_a_later_edit_still_opens_with_the_visitors_own_words(self):
        for number in range(4):
            self.db.add(ChatMessage(session_id=self.payload['session_id'], role='user', content=f'Wish {number}'))
            self.db.commit()
            self.db.add(ChatMessage(session_id=self.payload['session_id'], role='assistant', content=f'Done {number}'))
            self.db.commit()
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate', return_value=self.answer()) as provider:
            result = await self.post()
        self.assertEqual(result.status_code, 200, result.text)
        sent = provider.call_args.args[1]
        self.assertEqual([m['content'] for m in sent[:-1]], ['Wish 1', 'Done 1', 'Wish 2', 'Done 2', 'Wish 3', 'Done 3'])

    async def test_a_wish_over_the_limit_costs_nothing(self):
        with patch.object(beta, 'ready', return_value=True), patch.object(beta, 'generate') as provider:
            result = await self.post({**self.payload, 'message': 'x' * 40001})
            self.assertEqual(result.status_code, 422)
            provider.assert_not_called()
            allowance = await self.client.get('/api/creation-allowance', headers=self.headers)
        self.assertEqual(allowance.json()['remaining'], 2)

    async def test_a_world_far_over_the_wire_limit_is_still_edited(self):
        game = (Path(__file__).parents[1] / 'index.html').read_text()
        castle = '// ══════════════ CASTLE ══════════════\nconst castleParts=[];\n' + '\n'.join(
            f'function castleWall{n}(){{castleParts.push(box({n},4,1,0x887766))}}' for n in range(5000)) + '\n'
        mark = '// ══════════════ ZIPLINE NETWORK ══════════════\n'
        world = game.replace(mark, castle + mark)
        self.assertGreater(len(world.encode()), beta.MAX_CONTEXT_BYTES)
        result, saved, provider = await self.edit(world, f'<<<SEARCH\n{mark}===\nconst smallBlueBuilding=1;\n{mark}>>>SEARCH')
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(saved, with_start(world.replace(mark, 'const smallBlueBuilding=1;\n' + mark), ''))
        self.assertLess(len(provider.call_args.args[1][-1]['content']), 175_000)

    def used(self, hours_ago, actor='a'*64, network='b'*64, status='complete'):
        self.db.add(IncludedCreation(id=str(uuid.uuid4()), actor=actor, network=network, payload_hash='x', status=status,
                                     created_at=datetime.utcnow() - timedelta(hours=hours_ago)))
        self.db.commit()

    def test_who_has_no_free_try_left_hears_when_the_next_one_comes_back(self):
        me, home = 'a'*64, 'b'*64
        self.assertIsNone(beta.next_try(self.db, me, home))
        self.used(20.8)
        self.used(1, status='rejected')  # never reached the AI, so it is not one of the two
        self.assertEqual((beta.allowance(self.db, me, home), beta.next_try(self.db, me, home)), (1, None))
        self.used(3)
        self.assertEqual((beta.allowance(self.db, me, home), beta.next_try(self.db, me, home)), (0, 'in 4 hours'))  # 3 hours and 12 minutes: never too early
        with self.assertRaises(beta.IncludedError) as refused:
            beta.reserve(self.db, str(uuid.uuid4()), me, home, {})
        self.assertEqual((refused.exception.code, refused.exception.status, refused.exception.dispatched), ('daily_limit', 429, False))
        self.assertIn('The next one comes back in 4 hours.', str(refused.exception))
        # Exactly when it comes back there is nothing left to wait for, and the message still is a sentence.
        with patch.object(beta, 'next_try', return_value=None), self.assertRaises(beta.IncludedError) as refused:
            beta.reserve(self.db, str(uuid.uuid4()), me, home, {})
        self.assertIn('The next one comes back in 1 minute.', str(refused.exception))
        # Somebody else on the same connection has both own tries, but the connection has used its four. The refused one is none of them.
        self.used(23.99, actor='c'*64)
        self.assertEqual((beta.allowance(self.db, 'd'*64, home), beta.next_try(self.db, 'd'*64, home)), (1, None))
        self.used(2, actor='c'*64)
        self.assertEqual((beta.allowance(self.db, 'd'*64, home), beta.next_try(self.db, 'd'*64, home)), (0, 'in 1 minute'))
        # When both ceilings are reached, the later one counts.
        self.assertEqual(beta.next_try(self.db, me, home), 'in 4 hours')
        self.assertEqual(beta.next_try(self.db, me, 'e'*64), 'in 4 hours')
        self.used(23, actor='f'*64, network='g'*64); self.used(5, actor='f'*64, network='g'*64)
        self.assertRegex(beta.next_try(self.db, 'f'*64, 'g'*64), r'^in (60|61) minutes$')

    async def test_the_pages_hear_that_the_free_ai_is_paused_until_a_wish_gets_through(self):
        from urllib.error import HTTPError
        import io
        class Gateway:
            def __init__(self, status, body): self.status, self.body = status, json.dumps(body).encode()
            def open(self, *args, **kwargs):
                if self.status != 200: raise HTTPError(beta.GATEWAY, self.status, 'no', {}, io.BytesIO(self.body))
                return self
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size): return self.body
        def ask(status, late=None, **body):
            request_id = str(uuid.uuid4())
            body = {'request_id': request_id, **body}
            def gateway(*handlers):
                if late: clock[0] += 1; late(); clock[0] += 1  # meanwhile, before this answer comes
                return Gateway(status, body)
            with patch.object(beta, 'build_opener', side_effect=gateway):
                try: return beta.generate('system', [{'role': 'user', 'content': 'request'}], request_id=request_id, actor='a'*64, network='b'*64)
                except beta.IncludedError as error: return error
        no = lambda code, dispatched=False: {'ok': False, 'dispatched': dispatched, 'error': {'code': code}}
        yes = {'ok': True, 'dispatched': True, 'model': beta.MODEL, 'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': 'x'}]}
        async def page(): return (await self.client.get('/api/creation-allowance', headers=self.headers)).json()
        clock = [1000.0]
        with patch.dict(os.environ, {'OPENWORLD_INCLUDED_AI_ENABLED': '1', 'JWT_SECRET': 'a'*64}), patch.object(beta, 'refusals', None), patch.object(beta, 'time', SimpleNamespace(time=time.time, monotonic=lambda: clock[0])):
            self.assertEqual({k: (await page())[k] for k in ('enabled', 'paused', 'remaining', 'next')}, {'enabled': True, 'paused': False, 'remaining': 2, 'next': None})
            for status, answer in ((429, no('quota_exhausted')), (503, no('unavailable')), (401, no('invalid_signature')), (504, no('outcome_unknown', None)), (503, no('budget_paused', None))):
                ask(status, **answer)
                self.assertFalse((await page())['paused'], answer)  # about one visitor, for a moment, or not certain
            for code in ('budget_paused', 'profile_disabled'):
                error = ask(503, **no(code))
                self.assertEqual((str(error), error.dispatched), (beta.PAUSED, False))
                self.assertEqual({k: (await page())[k] for k in ('enabled', 'paused', 'remaining')}, {'enabled': True, 'paused': True, 'remaining': 2})
                clock[0] += 1
                ask(429, **no('quota_exhausted'))
                self.assertTrue((await page())['paused'])  # says nothing about the others
                self.assertEqual(ask(200, **yes).stop_reason, 'end_turn')
                self.assertFalse((await page())['paused'], 'a wish got through')
            ask(503, **no('budget_paused')); clock[0] += 1
            ask(502, **no('invalid_result', True))  # a bad answer is an answer
            self.assertFalse((await page())['paused'])
            # Running requests can hold the last money for a minute: one refusal is soon forgotten, another one right after it as well.
            ask(503, **no('budget_paused')); clock[0] += 60
            ask(503, **no('budget_paused')); clock[0] += 599
            self.assertTrue((await page())['paused'])
            clock[0] += 2
            self.assertFalse((await page())['paused'], 'offered again, so somebody finds out')
            # The next one is refused too, so this is no squeeze: now it counts for hours.
            ask(503, **no('budget_paused')); clock[0] += 6 * 3600 - 1
            self.assertTrue((await page())['paused'])
            clock[0] += 2
            self.assertFalse((await page())['paused'], 'offered again after hours')
            ask(503, **no('budget_paused')); clock[0] += 1
            ask(200, **yes)
            ask(503, **no('budget_paused')); clock[0] += 601
            self.assertFalse((await page())['paused'], 'an answer in between: it begins with one refusal again')
            # The answer to a wish from before the refusal says nothing about now.
            ask(200, late=lambda: ask(503, **no('budget_paused')), **yes)
            self.assertTrue((await page())['paused'], 'refused while the other one was running')
            # So two short squeezes with answers around them do not count for hours.
            clock[0] += 700
            ask(200, late=lambda: ask(503, **no('budget_paused')), **yes)
            clock[0] += 590
            self.assertTrue((await page())['paused'])
            clock[0] += 20
            self.assertFalse((await page())['paused'], 'only the last refusal has no answer behind it')
            ask(503, **no('budget_paused')); clock[0] += 1; ask(200, **yes)
            for hours in (1, 2):
                self.used(hours, actor=beta.actor_id(None, hashlib.sha256(self.guest.encode()).hexdigest()))
            self.assertEqual({k: (await page())[k] for k in ('remaining', 'next')}, {'remaining': 0, 'next': 'in 22 hours'})

    async def test_pre_dispatch_refusal_does_not_consume(self):
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',side_effect=beta.IncludedError('budget','Shared beta budget unavailable',dispatched=False)) as provider:
            response=await self.post();self.assertEqual(response.status_code,503);self.assertEqual(response.json()['included_remaining'],2)
            self.assertEqual((await self.post()).status_code,409);self.assertEqual(provider.call_count,1)
    async def test_saved_result_requires_its_account_and_live_version(self):
        key=secrets.token_hex(8)
        owner=User(username='editor'+key,email=key+'@example.invalid',password_hash='unused')
        self.db.add(owner);self.db.commit()
        headers={**self.headers,'Authorization':'Bearer '+create_access_token(owner.id),
                 'X-OpenWorld-Creation':self.payload['request_id']}
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',return_value=self.answer()) as provider:
            saved=await self.post(headers=headers)
            self.assertEqual(saved.status_code,200,saved.text)
            result=await self.client.get('/api/creation-result',headers=headers)
            self.assertEqual(result.json(),{'status':'complete','version_id':saved.json()['version_id']})
            self.assertEqual((await self.lookup()).status_code,404)
            self.db.expire_all();self.db.query(GameVersion).filter_by(id=saved.json()['version_id']).delete();self.db.commit()
            self.assertEqual((await self.client.get('/api/creation-result',headers=headers)).status_code,404)
            self.assertEqual(provider.call_count,1)
    async def test_context_boundary_and_refusal_do_not_save_game(self):
        with self.assertRaises(beta.IncludedError) as error:beta.generate('x'*(beta.MAX_CONTEXT_BYTES+1),[{'role':'user','content':'small edit'}],request_id=str(uuid.uuid4()),actor='a'*64,network='b'*64)
        self.assertEqual(error.exception.code,'context_limit');self.assertFalse(error.exception.dispatched)
        before=self.db.query(GameVersion).count()
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',return_value=self.answer('max_tokens')):
            response=await self.post();self.assertEqual(response.status_code,400)
        self.assertEqual(self.db.query(GameVersion).count(),before)
    async def test_uuid_payload_binding_and_missing_guest(self):
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',return_value=self.answer()) as provider:
            self.assertEqual((await self.post()).status_code,200)
            response=await self.post({**self.payload,'message':'Different payload'});self.assertEqual(response.status_code,409);self.assertEqual(response.json()['code'],'request_conflict');self.assertEqual(provider.call_count,1)
            response=await self.client.post('/api/chat',json={**self.payload,'session_id':None,'current_version_id':None,'request_id':str(uuid.uuid4())});self.assertEqual(response.status_code,400)
    async def test_client_cancellation_cannot_retry_an_already_started_call(self):
        import threading
        started=threading.Event();release=threading.Event()
        def generate(*args,**kwargs):started.set();release.wait(5);return self.answer()
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',side_effect=generate) as provider:
            request=asyncio.create_task(self.post())
            while not started.is_set():await asyncio.sleep(.01)
            pending=await self.lookup()
            self.assertEqual(pending.status_code,200)
            self.assertEqual(pending.json(),{'status':'reserved'})
            request.cancel();release.set()
            try:await request
            except asyncio.CancelledError:pass
            for _ in range(100):
                self.db.expire_all();record=self.db.get(IncludedCreation,self.payload['request_id'])
                if record.status=='complete':break
                await asyncio.sleep(.01)
            self.assertEqual(record.status,'complete')
            completed=await self.lookup()
            self.assertEqual(completed.json(),{'status':'complete','version_id':record.version_id})
            for denied in (await self.lookup(guest=''),await self.lookup(guest=secrets.token_urlsafe(32)),
                           await self.lookup(reference='bad'),await self.lookup(reference=str(uuid.uuid4()))):
                self.assertEqual(denied.status_code,404)
                self.assertEqual(denied.json(),{'detail':'Creation not found'})
                self.assertEqual(denied.headers['cache-control'],'no-store')
            replay=await self.post();self.assertEqual(replay.status_code,200);self.assertEqual(provider.call_count,1)

    async def test_closed_session_is_not_recreated_after_included_call(self):
        def generate(*args,**kwargs):
            with SessionLocal() as db:
                db.query(ChatSession).filter_by(id=self.payload['session_id']).delete();db.commit()
            return self.answer()
        before=self.db.query(GameVersion).count()
        with patch.object(beta,'ready',return_value=True),patch.object(beta,'generate',side_effect=generate):
            response=await self.post();self.assertEqual(response.status_code,400);self.assertIn('session was closed',response.text)
        self.assertEqual(self.db.query(GameVersion).count(),before)

    async def test_byok_still_uses_original_sdk_and_budget(self):
        body={**self.payload,'funding':'byok','api_key':'synthetic-own-provider-key'}
        with patch.object(beta,'generate') as included,patch('app.backend.agent.anthropic.Anthropic') as direct:
            direct.return_value.messages.create.return_value=self.answer();response=await self.post(body);self.assertEqual(response.status_code,200);included.assert_not_called();self.assertEqual(direct.call_args.kwargs['api_key'],body['api_key']);self.assertEqual(direct.return_value.messages.create.call_args.kwargs['max_tokens'],16000)
        self.assertEqual(self.db.query(IncludedCreation).count(),0)

class SigningAndQuota(unittest.TestCase):
    def test_cross_language_signature_contract(self):
        from app.backend.portfolio_signing import public_key,sign
        body=b'{"version":1,"app":"openworld","request_id":"synthetic"}';timestamp=12345
        with patch.dict(os.environ,{'JWT_SECRET':'a'*64}):key=public_key();signature=sign(body,'synthetic',timestamp)
        script="""const c=require('crypto'),[pub,sig,body]=process.argv.slice(1);const message=['portfolio-claude/v1','POST','/api/claude/v1/complete','openworld','generate','synthetic','12345',c.createHash('sha256').update(Buffer.from(body,'base64')).digest('hex')].join('\\n');const seed=c.hkdfSync('sha256',Buffer.from('a'.repeat(64)),Buffer.alloc(0),Buffer.from('portfolio-claude/v1/openworld'),32);const priv=c.createPrivateKey({key:Buffer.concat([Buffer.from('302e020100300506032b657004220420','hex'),Buffer.from(seed)]),format:'der',type:'pkcs8'});if(c.createPublicKey(priv).export({format:'der',type:'spki'}).toString('base64url')!==pub||!c.verify(null,Buffer.from(message),c.createPublicKey({key:Buffer.from(pub,'base64url'),format:'der',type:'spki'}),Buffer.from(sig,'base64url')))process.exit(1);"""
        subprocess.run(['node','-e',script,key,signature,base64.b64encode(body).decode()],check=True,capture_output=True)
    def test_no_dispatch_refunds_actor_but_bounds_network_storage(self):
        init_db()
        with SessionLocal() as db:
            db.query(IncludedCreation).delete();db.commit()
            for i in range(beta.REFUSED_LIMIT):
                db.add(IncludedCreation(id=str(uuid.uuid4()),actor='refused-actor',network='refused-network',payload_hash=str(i),status='rejected'));db.commit()
                self.assertEqual(beta.allowance(db,'refused-actor','refused-network'),min(2,beta.REFUSED_LIMIT-1-i))
            self.assertEqual(beta.allowance(db,'somebody-else','refused-network'),0)
            with self.assertRaises(beta.IncludedError):beta.reserve(db,str(uuid.uuid4()),'somebody-else','refused-network',{})
            self.assertEqual(beta.allowance(db,'refused-actor','other-network'),2)

    def test_atomic_daily_reservations(self):
        from concurrent.futures import ThreadPoolExecutor
        init_db()
        with SessionLocal() as db:db.query(IncludedCreation).delete();db.commit()
        def reserve(i):
            with SessionLocal() as db:
                try:beta.reserve(db,str(uuid.uuid4()),'synthetic-concurrent-actor','synthetic-network',{'index':i});return True
                except beta.IncludedError:return False
        with ThreadPoolExecutor(max_workers=4) as pool:self.assertEqual(sum(pool.map(reserve,range(4))),2)

class GatewayTransport(unittest.TestCase):
    def test_strict_signed_fixed_gateway_and_response(self):
        request_id=str(uuid.uuid4());captured=[]
        class Response:
            status=200
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,size):return json.dumps({'ok':True,'request_id':request_id,'model':beta.MODEL,'content':[{'type':'text','text':'Synthetic text'}],'stop_reason':'end_turn','usage':{'input_tokens':1,'output_tokens':1}}).encode()
        class Opener:
            def open(self,request,timeout):captured.append((request,timeout));return Response()
        with patch.dict(os.environ,{'OPENWORLD_INCLUDED_AI_ENABLED':'1','JWT_SECRET':'a'*64}),patch.object(beta,'build_opener',return_value=Opener()) as opener:
            result=beta.generate('Synthetic system',[{'role':'user','content':'Synthetic request'}],request_id=request_id,actor='a'*64,network='b'*64)
        request,timeout=captured[0];body=json.loads(request.data);self.assertEqual(request.full_url,beta.GATEWAY);self.assertEqual(timeout,110)
        self.assertEqual(set(body),{'version','app','feature','request_id','actor','actor_ip','input'});self.assertEqual(body['input']['messages'][0]['content'],'Synthetic request');self.assertNotIn('model',body);self.assertEqual(result.content[0].text,'Synthetic text')
        self.assertIsNone(opener.call_args.args[0].redirect_request(None,None,None,None,None,None))
        self.assertTrue(request.get_header('X-portfolio-signature'));self.assertTrue(request.get_header('X-portfolio-timestamp'))
    def wire(self, system, messages):
        """The messages that would leave for the gateway. No network."""
        with (patch.object(beta, 'ready', return_value=True), patch('app.backend.portfolio_signing.sign', return_value='signed'),
              patch.object(beta, 'build_opener') as opener):
            opener.return_value.open.side_effect = OSError('no network in tests')
            with self.assertRaises(beta.IncludedError) as error:
                beta.generate(system, messages, request_id=str(uuid.uuid4()), actor='a' * 64, network='b' * 64)
        self.assertEqual(error.exception.code, 'outcome_unknown', str(error.exception))
        body = opener.return_value.open.call_args.args[0].data
        self.assertLessEqual(len(body), beta.MAX_CONTEXT_BYTES)
        return json.loads(body)['input']['messages']

    def sent(self, wish, talk=(), all_of_it=False):
        from app.backend.agent import run_agent
        seen = {}
        def provider(system, messages):
            seen['sent'] = [{'role': 'system', 'content': system}] * all_of_it + self.wire(system, messages)
            raise beta.IncludedError('stop', 'stop')
        with self.assertRaises(beta.IncludedError):
            run_agent('', wish, SimpleNamespace(messages=[SimpleNamespace(**m) for m in [*talk, {'role': 'user', 'content': wish}]]), None,
                      str(Path(__file__).parents[1] / 'index.html'), included_provider=provider)
        return seen['sent']

    def test_the_longest_wish_the_page_allows_leaves_most_of_the_room_to_the_game(self):
        for rule, least in (('- A rule of my game: \u201cbig\u201d waves.\n', 100_000), ('\u05d7\u05d5\u05e7 \u05d1\u05de\u05e9\u05d7\u05e7 ', 99_000)):
            with self.subTest(rule=rule):
                wish = (rule * 4000)[:40000]
                text = self.sent(wish)[-1]['content']
                self.assertEqual(text.count(wish), 1)
                shown = text[text.index('<current_game_code>'):text.index('</current_game_code>')]
                self.assertGreater(len(shown), least)
                self.assertLess(len(text) + len(wish.encode()) - len(wish), 183_000)  # 100,000 tokens, where the price goes up

    def test_an_edit_stays_below_the_size_where_the_price_goes_up(self):
        # Real edits have 1.88 characters per token, and from 100,000 tokens on every token costs five times as much.
        # So a new line in the instructions takes its room from here: shorten another one before this number is raised.
        long_talk = [{'role': role, 'content': f'{role} ' + 'x' * 30000} for role in ('user', 'assistant') * 3]
        for wish, talk in (('Add a tree', ()), ('Add a tree', long_talk), ('A long rule. ' * 3000, long_talk)):
            with self.subTest(wish=len(wish), talk=len(talk)):
                rules, *rest = self.sent(wish, talk, all_of_it=True)
                self.assertGreater(len(rules['content']), 20_000)
                self.assertLess(sum(len(message['content']) for message in [rules, *rest]), 186_000)

    def test_the_oldest_messages_go_first_when_they_would_crowd_out_the_game(self):
        talk = [{'role': role, 'content': f'{number} {role} ' + 'x' * 18000} for number, role in enumerate(('user', 'assistant', 'user', 'assistant'))]
        for wish, kept in (('Add a tree', 2), ('A long rule. ' * 1000, 2), ('A long rule. ' * 3000, 0)):
            with self.subTest(wish=len(wish)):
                sent = self.sent(wish, talk)
                self.assertEqual(sent[:-1], talk[4 - kept:])
                self.assertEqual(sum(m['content'].count(wish) for m in sent), 1)

    def test_terminal_gateway_failure_requires_matching_dispatched_proof(self):
        from io import BytesIO
        from urllib.error import HTTPError

        request_id = str(uuid.uuid4())
        for reference, dispatched in ((str(uuid.uuid4()), True), (request_id, None), (request_id, False)):
            with self.subTest(reference_matches=reference == request_id, dispatched=dispatched):
                body = {'ok': False, 'dispatched': dispatched, 'request_id': reference,
                        'error': {'code': 'invalid_result'}}
                error = HTTPError(beta.GATEWAY, 502, 'Bad gateway', {}, BytesIO(json.dumps(body).encode()))
                with (patch.object(beta, 'ready', return_value=True),
                      patch.object(beta, 'build_opener') as opener):
                    opener.return_value.open.side_effect = error
                    with self.assertRaises(beta.IncludedError) as caught:
                        beta.generate('system', [{'role': 'user', 'content': 'request'}],
                                      request_id=request_id, actor='a'*64, network='b'*64)
                self.assertEqual(caught.exception.code, 'outcome_unknown')
                self.assertEqual(caught.exception.status, 503)

    def test_typed_dispatch_proof_and_timeout_hold(self):
        from urllib.error import HTTPError
        import io
        class Opener:
            def __init__(self,error):self.error=error
            def open(self,*args,**kwargs):raise self.error
        for code,dispatched,expected in [('budget_paused',False,False),('budget_paused',None,None),('outcome_unknown',False,None)]:
            error=HTTPError(beta.GATEWAY,503,'unavailable',{},io.BytesIO(json.dumps({'ok':False,'dispatched':dispatched,'error':{'code':code,'message':'PRIVATE_GATEWAY_TEXT'}}).encode()))
            with patch.dict(os.environ,{'OPENWORLD_INCLUDED_AI_ENABLED':'1','JWT_SECRET':'a'*64}),patch.object(beta,'build_opener',return_value=Opener(error)):
                with self.assertRaises(beta.IncludedError) as caught:beta.generate('system',[{'role':'user','content':'request'}],request_id=str(uuid.uuid4()),actor='a'*64,network='b'*64)
            self.assertIs(caught.exception.dispatched,expected);self.assertNotIn('PRIVATE_GATEWAY_TEXT',str(caught.exception))
        with patch.dict(os.environ,{'OPENWORLD_INCLUDED_AI_ENABLED':'1','JWT_SECRET':'a'*64}),patch.object(beta,'build_opener',return_value=Opener(TimeoutError())):
            with self.assertRaises(beta.IncludedError) as caught:beta.generate('system',[{'role':'user','content':'request'}],request_id=str(uuid.uuid4()),actor='a'*64,network='b'*64)
        self.assertIsNone(caught.exception.dispatched);self.assertEqual(caught.exception.code,'outcome_unknown')
