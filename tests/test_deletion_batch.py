"""Guarded deletion batches, using synthetic data and no provider actions."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import assistant_kit
import deletion_batch
import server
from identity_helpers import observation


ROOT = Path(__file__).resolve().parents[1]
SOURCE_CASES = (
    ('X', 'reply', 'https://x.com/ridge_fixture', 'https://x.com/ridge_fixture/status/98301'),
    ('YouTube', 'comment', 'https://www.youtube.com/@ridge_fixture',
     'https://www.youtube.com/watch?v=FixtureVideo&lc=FixtureComment'),
    ('Facebook', 'reply', 'https://www.facebook.com/ridge_fixture',
     'https://www.facebook.com/parent_fixture/posts/40851?comment_id=61380&reply_comment_id=63901'),
    ('Reddit', 'comment', 'https://www.reddit.com/user/ridge_fixture',
     'https://www.reddit.com/r/example/comments/qz9test/fixture/r8test/'),
    ('Instagram', 'reply', 'https://www.instagram.com/ridge_fixture',
     'https://www.instagram.com/p/FixturePost/?comment_id=89123'),
    ('LinkedIn', 'reply', 'https://www.linkedin.com/in/ridge_fixture',
     'https://www.linkedin.com/feed/update/urn:li:activity:80123/?commentUrn=urn:li:comment:89123'),
    ('YouTube', 'reply', 'https://www.youtube.com/@ridge_fixture',
     'https://www.youtube.com/post/Ugkx_FixtureVideo?lc=UgzFixture.1.2'),
)
OUTER_FLAGS = {'evidence_current': True, 'identity_current': True,
               'edit_current': True, 'user_completed': False}


class DeletionBatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name).resolve()
        self.directory = self.temp / 'data'
        self.store = server.Store(self.directory)
        self.accounts = {}
        self.cli = ROOT / 'delete_batch_cli.py'
        self.cli_commands = set()

    def queue(self, case=0):
        platform, kind, profile, source = SOURCE_CASES[case]
        if platform not in self.accounts:
            self.accounts[platform] = self.store.mutate('POST', '/api/accounts', {
                'platform': platform, 'handle': 'ridge_fixture', 'url': profile,
            })[1]['account']
        account = self.accounts[platform]
        review = self.store.mutate('POST', '/api/reviews', {
            'account_id': account['id'], 'kind': kind, 'source_url': source,
            'title': 'Review this fixture', 'excerpt': f'A fixture {kind} numbered {case}.',
            'severity': 'attention', 'finding': 'An invented concern in a test fixture.',
        })[1]['review']
        request = self.store.mutate('POST', '/api/action-requests', {
            'review_id': review['id'], 'action': 'delete',
        })[1]['action_request']
        item = {'id': request['id'], 'text': review['excerpt'] + '\nSecond line. Café.',
                'effect': f'Permanently delete this {kind}.'}
        return item, request, account, review

    def dispatch(self, op, **fields):
        return deletion_batch.dispatch(self.directory, {'op': op, **fields})

    def run_cli(self, op, *, allowed=True, **fields):
        argv = (sys.executable, '-I', '-B', str(self.cli))
        self.cli_commands.add(argv)
        packet = json.dumps({'op': op, **fields}, ensure_ascii=False)
        env = dict(os.environ, RESONANCE_DATA_DIR=str(self.directory))
        result = subprocess.run(argv, cwd=self.temp, env=env, input=packet + '\n',
                                encoding='utf-8', capture_output=True, timeout=12)
        self.assertEqual(len(result.stdout.splitlines()), 1, (result.stdout, result.stderr))
        reply = json.loads(result.stdout)
        self.assertIs(reply['ok'], allowed, reply)
        if allowed:
            self.assertEqual(result.returncode, 0, result.stderr)
            return reply['result']
        self.assertTrue(reply['error'], reply)
        return reply

    def confirm(self, name, *items):
        batch = self.dispatch('prepare', batch=name, items=list(items))
        return self.dispatch('confirm', batch=name, digest=batch['digest'])

    def start_fields(self, batch, fixture, **observed_changes):
        item, request, account, _ = fixture
        return dict(batch=batch['batch'], digest=batch['digest'], **item,
                    observation=observation(account, request, **observed_changes))

    def receipt_fields(self, batch, started, fixture, *, outcome='verified'):
        _, request, _, _ = fixture
        verified = outcome == 'verified'
        return dict(batch=batch['batch'], digest=batch['digest'], id=request['id'],
                    attempt_id=started['attempt_id'], outcome=outcome,
                    reason='' if verified else 'The fixture has no observed result.',
                    receipt_url=request['source_url'] if verified else '',
                    receipt_note='Fixture shows removal and absence from the own list.' if verified else '',
                    next_move='none')

    def test_one_named_confirmation_for_seven_items_and_fixed_kit_command(self):
        # Publish the verified kit in a temporary location and invoke it from elsewhere.
        bundle = self.temp / 'bundle'
        contents = {name: (ROOT / name).read_bytes() for name in assistant_kit.PUBLIC}
        for name, data in contents.items():
            source = bundle / name
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(data)
        (bundle / assistant_kit.MANIFEST_NAME).write_bytes(assistant_kit.make_manifest(contents))
        kit = assistant_kit.ensure(bundle, self.temp / 'kits', frozen=True)
        self.cli = kit / 'delete_batch_cli.py'

        fixtures = [self.queue(index) for index in range(len(SOURCE_CASES))]
        items = [fixture[0] for fixture in fixtures]
        candidates = self.run_cli('candidates')['items']
        self.assertEqual({row['id'] for row in candidates}, {item['id'] for item in items})
        self.assertEqual(len({row['platform'] for row in candidates}), 6)
        self.assertTrue(all('may_click' not in row for row in candidates))
        prepared = self.run_cli('prepare', batch='seven-reviewed-items', items=items)
        self.assertEqual(prepared['state'], 'prepared')
        self.assertEqual([(row['id'], row['text'], row['effect']) for row in prepared['items']],
                         [(row['id'], row['text'], row['effect']) for row in items])
        self.run_cli('start', allowed=False, **self.start_fields(prepared, fixtures[0]))
        confirmed = self.run_cli('confirm', batch=prepared['batch'], digest=prepared['digest'])
        self.assertEqual(confirmed['state'], 'confirmed')

        for fixture in fixtures:
            with self.subTest(platform=fixture[2]['platform'], kind=fixture[3]['kind']):
                started = self.run_cli('start', **self.start_fields(confirmed, fixture))
                self.assertIs(started['may_click'], True)
                self.assertEqual({key: started[key] for key in OUTER_FLAGS}, OUTER_FLAGS)
                receipt = self.run_cli('receipt', **self.receipt_fields(confirmed, started, fixture))
                self.assertEqual(receipt['item']['execution_state'], 'verified')
                canonical = self.store.request_snapshot(fixture[0]['id'])['action_request']
                self.assertEqual(canonical['receipt_url'], fixture[1]['source_url'])
                self.assertEqual(canonical['attempt_id'], started['attempt_id'])
        status = self.run_cli('status', batch=confirmed['batch'])
        self.assertEqual(Counter(row['disposition'] for row in status['items']), {'verified': 7})
        self.assertEqual(sum(bool(row['receipt_note']) for row in status['items']), 7)
        self.assertTrue(all('may_click' not in row for row in status['items']))
        saved = self.run_cli('save-summary', batch=confirmed['batch'], digest=confirmed['digest'])
        receipt_path = Path(saved['receipt_path'])
        self.assertEqual(receipt_path, self.directory / 'deletion-batches' / 'batch-seven-reviewed-items.receipt.json')
        self.assertEqual(json.loads(receipt_path.read_bytes())['items'], status['items'])
        self.assertEqual(self.cli_commands, {(sys.executable, '-I', '-B', str(self.cli))})
        self.assertEqual(assistant_kit.ensure(bundle, self.temp / 'kits', frozen=True), kit)

    def test_expanding_or_changing_a_confirmed_manifest_requires_a_new_yes(self):
        first, extra = self.queue(0), self.queue(1)
        confirmed = self.confirm('first-choice', first[0])
        with self.assertRaises(server.Invalid):
            self.dispatch('prepare', batch=confirmed['batch'], items=[first[0], extra[0]])
        with self.assertRaises(server.Invalid):
            self.dispatch('start', **self.start_fields(confirmed, extra))
        for key in ('text', 'effect'):
            with self.subTest(key=key), self.assertRaises(server.Invalid):
                changed = self.start_fields(confirmed, first)
                changed[key] += ' Changed during execution.'
                self.dispatch('start', **changed)
        self.assertIsNone(self.store.request_snapshot(first[0]['id'])['action_request']['attempt_id'])

        # Every CLI call is a new process. The new manifest uses the same command,
        # while its pending approval remains independent from the previous batch.
        new = self.run_cli('prepare', batch='added-item', items=[extra[0]])
        self.run_cli('confirm', allowed=False, batch=new['batch'], digest=confirmed['digest'])
        self.run_cli('start', allowed=False, **self.start_fields(new, extra))
        self.run_cli('confirm', batch=new['batch'], digest=new['digest'])
        self.assertTrue(self.run_cli('start', **self.start_fields(new, extra))['may_click'])
        self.assertEqual(len(self.cli_commands), 1)

    def test_rejected_and_cancelled_batches_cannot_issue_start_permission(self):
        first, second = self.queue(0), self.queue(1)
        rejected = self.dispatch('prepare', batch='rejected', items=[first[0]])
        cancelled = self.dispatch('cancel', batch=rejected['batch'], digest=rejected['digest'])
        self.assertEqual(cancelled['state'], 'cancelled')
        with self.assertRaises(server.Invalid):
            self.dispatch('confirm', batch=cancelled['batch'], digest=cancelled['digest'])
        with self.assertRaises(server.Invalid):
            self.dispatch('start', **self.start_fields(cancelled, first))

        approved = self.confirm('cancel-after-confirmation', first[0], second[0])
        started = self.dispatch('start', **self.start_fields(approved, first))
        self.assertTrue(started['may_click'])
        stopped = self.dispatch('cancel', batch=approved['batch'], digest=approved['digest'])
        self.assertEqual(stopped['state'], 'cancelled')
        with self.assertRaises(server.Invalid):
            self.dispatch('start', **self.start_fields(stopped, second))
        canonical = self.store.request_snapshot(first[0]['id'])['action_request']
        self.assertEqual(canonical['attempt_id'], started['attempt_id'])
        self.assertIsNone(self.store.request_snapshot(second[0]['id'])['action_request']['attempt_id'])

    def test_mismatched_active_account_or_author_and_changed_saved_evidence_stop(self):
        first, second, third = self.queue(0), self.queue(1), self.queue(2)
        approved = self.confirm('drift', first[0], second[0], third[0])
        for change in (
            {'handle': 'other_fixture', 'profile_url': 'https://x.com/other_fixture'},
            {'author_handle': 'other_fixture', 'author_profile_url': 'https://x.com/other_fixture'},
        ):
            with self.subTest(change=change), self.assertRaises(server.Invalid):
                self.dispatch('start', **self.start_fields(approved, first, **change))
        self.store.mutate('PATCH', '/api/accounts/' + second[2]['id'], {'daring': 'bold'})
        with self.assertRaises(server.Invalid):
            self.dispatch('start', **self.start_fields(approved, second))
        review = third[3]
        self.store.mutate('POST', '/api/reviews', {
            **{key: review[key] for key in ('account_id', 'kind', 'source_url', 'severity')},
            'title': 'New concern', 'finding': 'New evidence after batch approval.',
            'excerpt': 'The saved fixture now has different words.',
        })
        with self.assertRaises(server.Invalid):
            self.dispatch('start', **self.start_fields(approved, third))
        for fixture in (first, second, third):
            current = self.store.request_snapshot(fixture[0]['id'])['action_request']
            self.assertIsNone(current['attempt_id'])

    def test_missing_outer_flag_fails_closed_even_with_a_true_nested_value(self):
        original = server.Store.request_snapshot
        for index, (key, value) in enumerate(OUTER_FLAGS.items()):
            fixture = self.queue(index)
            approved = self.confirm('missing-' + key.replace('_', '-'), fixture[0])

            def missing_flag(store, request_id):
                snapshot = original(store, request_id)
                if snapshot['action_request']['execution_state'] == 'running':
                    snapshot.pop(key, None)
                    snapshot['action_request'][key] = value
                return snapshot

            with self.subTest(key=key), patch.object(server.Store, 'request_snapshot', missing_flag):
                started = self.dispatch('start', **self.start_fields(approved, fixture))
                self.assertIs(started['may_click'], False)
                self.assertEqual(original(self.store, fixture[0]['id'])['action_request']['attempt_id'],
                                 started['attempt_id'])

    def test_interrupted_after_durable_start_allows_verification_only_in_fresh_process(self):
        first, second = self.queue(0), self.queue(1)
        approved = self.confirm('interrupted-attempt', first[0], second[0])
        crash = """
import os
from pathlib import Path
import runpy
import sys

cli = Path(sys.argv[1])
sys.path.insert(0, str(cli.parent))
import server
original = server.Store.mutate

def interrupt_after_start(store, method, path, body):
    result = original(store, method, path, body)
    if method == 'POST' and path.endswith('/start'):
        os._exit(78)
    return result

server.Store.mutate = interrupt_after_start
sys.argv = [str(cli)]
runpy.run_path(str(cli), run_name='__main__')
"""
        packet = {'op': 'start', **self.start_fields(approved, first)}
        exit_before_reply = subprocess.run(
            [sys.executable, '-I', '-B', '-c', crash, str(self.cli)],
            cwd=self.temp, env=dict(os.environ, RESONANCE_DATA_DIR=str(self.directory)),
            input=json.dumps(packet) + '\n', encoding='utf-8', capture_output=True, timeout=12)
        self.assertEqual(exit_before_reply.returncode, 78, exit_before_reply.stderr)
        self.assertEqual(exit_before_reply.stdout, '')

        original_attempt = self.store.request_snapshot(first[0]['id'])['action_request']['attempt_id']
        self.assertTrue(original_attempt)
        candidates = self.run_cli('candidates')['items']
        self.assertNotIn(first[0]['id'], {row['id'] for row in candidates})
        self.assertIn(second[0]['id'], {row['id'] for row in candidates})
        fresh = self.run_cli('status', batch=approved['batch'])
        row = next(row for row in fresh['items'] if row['id'] == first[0]['id'])
        self.assertEqual(row['attempt_id'], original_attempt)
        self.assertEqual(row['execution_state'], 'running')
        self.assertEqual(row['disposition'], 'uncertain')
        self.assertNotIn('may_click', row)
        self.run_cli('start', allowed=False, **self.start_fields(approved, first))
        fields = self.receipt_fields(approved, {'attempt_id': original_attempt}, first, outcome='unknown')
        self.run_cli('receipt', allowed=False, **{**fields, 'attempt_id': 'different-attempt'})
        receipt = self.run_cli('receipt', **fields)
        self.assertEqual(receipt['item']['execution_state'], 'needs_verification')
        self.assertEqual(receipt['item']['attempt_id'], original_attempt)
        self.assertEqual(receipt['item']['disposition'], 'uncertain')
        self.run_cli('start', allowed=False, **self.start_fields(approved, first))
        canonical = self.store.request_snapshot(first[0]['id'])['action_request']
        self.assertEqual(canonical['attempt_id'], original_attempt)
        self.assertEqual(canonical['execution_state'], 'needs_verification')
        self.assertEqual(canonical['blocker_reason'], fields['reason'])
        summary = self.run_cli('status', batch=approved['batch'])
        self.assertEqual(Counter(row['disposition'] for row in summary['items']),
                         {'uncertain': 1, 'unsent': 1})
