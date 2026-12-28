"""Exercise request.sh against a disposable curl double; nothing reaches Trello."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REQUEST = Path(__file__).with_name('request.sh')
FAKE_CURL = '''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
with Path(os.environ['CURL_TEST_TRACE']).open('a') as f:
    f.write(json.dumps({'args': args, 'config': sys.stdin.read()}) + '\\n')
Path(args[args.index('--output') + 1]).write_text(os.environ.get('CURL_TEST_BODY', '{"id":"synthetic-card"}'))
status, code = os.environ['CURL_TEST_RESULT'].split(':')
print(status, end='')
sys.exit(int(code))
'''


class RequestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        curl = bin_dir / 'curl'
        curl.write_text(FAKE_CURL)
        curl.chmod(0o700)
        self.workdir = self.root / 'work'
        self.workdir.mkdir()
        self.trace = self.root / 'trace.jsonl'
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('TRELLO_')}
        self.env.update(PATH=str(bin_dir) + os.pathsep + os.environ['PATH'],
                        CURL_TEST_TRACE=str(self.trace), CURL_TEST_RESULT='200:0')

    def tearDown(self):
        self.tmp.cleanup()

    def run_request(self, *args, **env):
        self.trace.write_text('')
        return subprocess.run(['bash', str(REQUEST), *args], cwd=self.workdir,
                              env=dict(self.env, **env), capture_output=True, text=True)

    def requests(self):
        return [json.loads(line) for line in self.trace.read_text().splitlines()]

    def test_statuses_credentials_and_single_dispatch(self):
        for outcome, expected_code, expected_body, diagnostic in (
            ('201:0', 0, '{"id":"synthetic-card"}', ''),
            ('000:52', 52, '', 'Outcome NOT_PROVEN'),
            ('429:0', 22, '', 'HTTP=429'),
        ):
            with self.subTest(outcome=outcome):
                result = self.run_request('POST', '/cards', '--data-urlencode', 'name=R&D + AI',
                                          TRELLO_API_KEY='synthetic-key', TRELLO_TOKEN='synthetic-token',
                                          CURL_TEST_RESULT=outcome)
                self.assertEqual(result.returncode, expected_code, result.stderr)
                self.assertEqual(result.stdout, expected_body)
                self.assertIn(diagnostic, result.stderr)
                requests = self.requests()
                self.assertEqual(len(requests), 1, 'A failed write must not be dispatched again')
                args, config = requests[0]['args'], requests[0]['config']
                # curl ignores user config only when --disable is its first argument.
                self.assertEqual(args[0], '--disable')
                self.assertIn('name=R&D + AI', args)
                self.assertEqual(args[-1], 'https://api.trello.com/1/cards')
                self.assertNotIn('synthetic', ' '.join(args))
                self.assertIn('oauth_consumer_key=\\"synthetic-key\\"', config)
                self.assertIn('oauth_token=\\"synthetic-token\\"', config)
                self.assertNotIn('synthetic-token', result.stdout + result.stderr)

    def test_get_parameters_go_to_the_query_string(self):
        result = self.run_request('GET', '/search', '--data-urlencode', 'query=R&D card',
                                  TRELLO_API_KEY='k', TRELLO_TOKEN='t')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--get', self.requests()[0]['args'])
        result = self.run_request('POST', '/cards', TRELLO_API_KEY='k', TRELLO_TOKEN='t')
        self.assertNotIn('--get', self.requests()[0]['args'])

    def test_reads_repository_env_without_executing_it(self):
        marker = self.root / 'executed'
        (self.workdir / '.env').write_text(
            f'OTHER=1\nexport TRELLO_API_KEY="env-key"\nTRELLO_TOKEN=$(touch {marker})\n')
        result = self.run_request('GET', '/members/me/boards')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists(), '.env must be read as data')
        config = self.requests()[0]['config']
        self.assertIn('oauth_consumer_key=\\"env-key\\"', config)
        self.assertIn(f'oauth_token=\\"$(touch {marker})\\"', config)

    def test_environment_wins_over_env_file(self):
        (self.workdir / '.env').write_text('TRELLO_API_KEY=file-key\nTRELLO_TOKEN=file-token\n')
        result = self.run_request('GET', '/members/me/boards',
                                  TRELLO_API_KEY='process-key', TRELLO_TOKEN='process-token')
        self.assertEqual(result.returncode, 0, result.stderr)
        config = self.requests()[0]['config']
        self.assertIn('process-key', config)
        self.assertNotIn('file-key', config)

    def test_missing_credentials_prevents_dispatch(self):
        result = self.run_request('POST', '/cards')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        self.assertIn('missing', result.stderr)
        self.assertEqual(self.requests(), [])

    def test_default_timeouts_are_overridable_and_error_excerpt_redacts_secrets(self):
        result = self.run_request(
            'POST', '/cards', '--max-time', '45',
            TRELLO_API_KEY='secret-key-123',
            TRELLO_TOKEN='secret-tok-456',
            CURL_TEST_RESULT='400:0',
            CURL_TEST_BODY='invalid request echoing secret-key-123 and secret-tok-456\r\nmore info',
        )
        self.assertEqual(result.returncode, 22)
        self.assertEqual(result.stdout, '')
        args = self.requests()[0]['args']
        self.assertIn('--connect-timeout', args)
        self.assertIn('--max-time', args)
        # Caller override appears after default so curl honors the later flag.
        self.assertGreater(args.index('45'), args.index('30'))
        self.assertIn('HTTP=400', result.stderr)
        self.assertIn('invalid request', result.stderr)
        self.assertNotIn('secret-key-123', result.stderr)
        self.assertNotIn('secret-tok-456', result.stderr)
        self.assertIn('[REDACTED]', result.stderr)

    def test_error_excerpt_redacts_secret_crossing_300_byte_boundary(self):
        token = 'dummy-boundary-token-9876543210'
        for label, body in (
            ('ascii', ('x' * 280) + token + ' trailing'),
            ('cyrillic', ('Я' * 200) + token + ' хвост'),
            ('repeated', (token + ' ') * 12),
        ):
            with self.subTest(case=label):
                result = self.run_request(
                    'POST', '/cards',
                    TRELLO_API_KEY='dummy-short-key',
                    TRELLO_TOKEN=token,
                    CURL_TEST_RESULT='400:0',
                    CURL_TEST_BODY=body,
                )
                self.assertEqual(result.returncode, 22)
                self.assertNotIn('dummy-boundary', result.stderr)
                self.assertNotIn('9876543210', result.stderr)
                self.assertIn('[REDACTED]', result.stderr)


if __name__ == '__main__':
    unittest.main()
