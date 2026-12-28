#!/usr/bin/env python3
"""Regression tests for the Edge profile boundary and MCP gate; no browser is contacted."""

import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import agent_edge
import edge_mcp_gate


PROFILE = '/tmp/Edge Automation'
EXE = '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'
LINUX_EXE = '/opt/microsoft/msedge/msedge'


class ProfileBindingTests(unittest.TestCase):
    def test_exact_arguments_allow_spaces_and_chromium_switch_prefixes(self):
        for args in (
            [EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-port=9223'],
            [EXE, '-user-data-dir=' + PROFILE, '-remote-debugging-port=9223'],
            [EXE, ' \t--user-data-dir=' + PROFILE + '\t ', '--remote-debugging-port=9223\n'],
        ):
            with self.subTest(args=args):
                agent_edge.verify_profile(args, PROFILE, 9223)

    def test_rejects_profile_and_port_prefixes_and_ambiguous_values(self):
        for args in (
            [EXE, '--user-data-dir=' + PROFILE + '-other', '--remote-debugging-port=9223'],
            [EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-port=92230'],
            [EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-port=9223', '--user-data-dir=/tmp/other'],
            [EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-port=9223', '--remote-debugging-port=9223'],
            [EXE, '--user-data-dir', '--remote-debugging-port=9223'],
            [EXE, '--', '--user-data-dir=' + PROFILE, '--remote-debugging-port=9223'],
            [EXE, '--title=--user-data-dir=' + PROFILE, '--remote-debugging-port=9223'],
            [EXE, '--user-data-dir=' + PROFILE, '-user-data-dir=/tmp/other', '--remote-debugging-port=9223'],
            [EXE, '--user-data-dir=' + PROFILE, ' --user-data-dir=/tmp/other', '--remote-debugging-port=9223'],
            [EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-port=9223', '-remote-debugging-port=9224'],
            [EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-port=9223', '\t--remote-debugging-port=9223 '],
            [EXE, '--user-data-dir', PROFILE, '--remote-debugging-port=9223'],
            [EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-port', '9223'],
            [EXE, ' \t-- ', '--user-data-dir=' + PROFILE, '--remote-debugging-port=9223'],
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                agent_edge.verify_profile(args, PROFILE, 9223)

    def test_linux_browser_process_is_accepted(self):
        agent_edge.verify_profile(
            [LINUX_EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-address=127.0.0.1',
             '--remote-debugging-port=9223'], PROFILE, 9223)
        with self.assertRaises(ValueError):
            agent_edge.verify_profile(
                ['/usr/bin/other', '--user-data-dir=' + PROFILE, '--remote-debugging-port=9223'],
                PROFILE, 9223)

    def test_linux_flattened_process_title_is_split_on_spaces(self):
        title = f'{LINUX_EXE} --user-data-dir={PROFILE.replace(" ", "")} --remote-debugging-port=9223'
        with patch.object(agent_edge.sys, 'platform', 'linux'), \
             patch.object(agent_edge.Path, 'read_bytes', return_value=title.encode() + b'\0'):
            args = agent_edge.process_argv(1)
        self.assertEqual(args, title.split())
        agent_edge.verify_profile(args, PROFILE.replace(' ', ''), 9223)
        with self.assertRaises(ValueError):
            agent_edge.verify_profile(args, PROFILE, 9223)

    @unittest.skipUnless(sys.platform in ('darwin',) or sys.platform.startswith('linux'),
                         'native argument readers exist for macOS and Linux')
    def test_native_argument_reader_preserves_a_spaced_argument(self):
        # Inspect only our own disposable process, never a user browser or its environment.
        script = ('import agent_edge,json,os,sys; '
                  'args=agent_edge.process_argv(os.getpid()); '
                  'print(json.dumps(args[-2:]))')
        result = subprocess.run([sys.executable, '-c', script, 'path with spaces', 'tail'],
                                cwd=Path(agent_edge.__file__).parent,
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), ['path with spaces', 'tail'])


class CliAndGateTests(unittest.TestCase):
    def test_cli_succeeds_when_listener_matches_port_and_profile(self):
        argv = [EXE, '--user-data-dir=' + PROFILE, '--remote-debugging-port=9299']
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(agent_edge, 'listener_pids', return_value={'4242'}), \
             patch.object(agent_edge, 'process_argv', return_value=argv), \
             patch('sys.stdout', stdout), patch('sys.stderr', stderr):
            code = agent_edge.main(['--port', '9299', '--profile', PROFILE])
        self.assertEqual(code, 0)
        self.assertIn('pid 4242', stdout.getvalue())
        self.assertEqual(stderr.getvalue(), '')

    def test_cli_fails_closed_on_missing_ambiguous_or_wrong_listener(self):
        cases = (
            ('missing', set(), []),
            ('ambiguous', {'10', '11'}, []),
            ('wrong_profile', {'4242'}, [EXE, '--user-data-dir=/tmp/Other', '--remote-debugging-port=9223']),
        )
        for label, pids, argv in cases:
            with self.subTest(case=label):
                stderr = io.StringIO()
                with patch.object(agent_edge, 'listener_pids', return_value=pids), \
                     patch.object(agent_edge, 'process_argv', return_value=argv), \
                     patch('sys.stderr', stderr):
                    code = agent_edge.main(['--port', '9223', '--profile', PROFILE])
                self.assertEqual(code, 1)
                self.assertIn('verification failed', stderr.getvalue())

    def test_gate_blocks_when_unverified_and_forwards_when_verified(self):
        fake_controller = (
            'import json, sys\n'
            'for line in sys.stdin:\n'
            '    msg = json.loads(line)\n'
            '    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": {"forwarded": msg["method"]}}), flush=True)\n'
        )
        requests = [
            json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'}),
            json.dumps({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': 'list_pages'}}),
            json.dumps({'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'list_pages'}}),
        ]
        stdin_bytes = ('\n'.join(requests) + '\n').encode()
        out_buf = io.BytesIO()
        fake_in = io.TextIOWrapper(io.BytesIO(stdin_bytes))
        fake_out = io.TextIOWrapper(out_buf)
        # First tools/call sees no Edge listener (blocked); second sees verified Edge (forwarded).
        with patch.object(edge_mcp_gate, 'binding_error', side_effect=['not running', None]), \
             patch.object(sys, 'argv', ['edge_mcp_gate.py', sys.executable, '-c', fake_controller]), \
             patch.object(sys, 'stdin', fake_in), \
             patch.object(sys, 'stdout', fake_out):
            code = edge_mcp_gate.main()
        self.assertEqual(code, 0)
        replies = {m['id']: m for m in (json.loads(line) for line in out_buf.getvalue().decode().splitlines())}
        self.assertEqual(replies[1]['result'], {'forwarded': 'tools/list'})
        self.assertTrue(replies[2]['result'].get('isError'))
        self.assertEqual(replies[2]['result']['content'][0]['text'], 'not running')
        self.assertEqual(replies[3]['result'], {'forwarded': 'tools/call'})

    def test_gate_escalates_to_kill_and_returns_nonzero_when_child_ignores_sigterm(self):
        stubborn = (
            'import signal, time\n'
            'signal.signal(signal.SIGTERM, signal.SIG_IGN)\n'
            'time.sleep(30)\n'
        )
        fake_in = io.TextIOWrapper(io.BytesIO(b''))
        fake_out = io.TextIOWrapper(io.BytesIO())
        orig_wait = subprocess.Popen.wait

        def fast_wait(proc, timeout=None):
            return orig_wait(proc, timeout=0.1 if timeout is not None else None)

        with patch.object(subprocess.Popen, 'wait', fast_wait), \
             patch.object(sys, 'argv', ['edge_mcp_gate.py', sys.executable, '-c', stubborn]), \
             patch.object(sys, 'stdin', fake_in), \
             patch.object(sys, 'stdout', fake_out):
            code = edge_mcp_gate.main()
        self.assertNotEqual(code, 0)

    def test_gate_drains_large_stdout_and_does_not_hang_on_grandchild_holding_stdout(self):
        # 1. High-volume stdout emitted before normal exit must not be truncated.
        burst = 'for i in range(20000): print(i)\n'
        out_buf = io.BytesIO()
        fake_in = io.TextIOWrapper(io.BytesIO(b''))
        fake_out = io.TextIOWrapper(out_buf)
        with patch.object(sys, 'argv', ['edge_mcp_gate.py', sys.executable, '-c', burst]), \
             patch.object(sys, 'stdin', fake_in), \
             patch.object(sys, 'stdout', fake_out):
            code = edge_mcp_gate.main()
        self.assertEqual(code, 0)
        self.assertEqual(len(out_buf.getvalue().splitlines()), 20000)

        # 2. Wrapper spawning a grandchild holding stdout open must not hang after exit.
        wrapper = (
            'import subprocess, sys\n'
            'subprocess.Popen([sys.executable, "-c", "import time; time.sleep(3)"])\n'
        )
        orig_wait = subprocess.Popen.wait

        def fast_wait(proc, timeout=None):
            return orig_wait(proc, timeout=0.2 if timeout is not None else None)

        import time as _time
        t0 = _time.monotonic()
        with patch.object(subprocess.Popen, 'wait', fast_wait), \
             patch.object(sys, 'argv', ['edge_mcp_gate.py', sys.executable, '-c', wrapper]), \
             patch.object(sys, 'stdin', io.TextIOWrapper(io.BytesIO(b''))), \
             patch.object(sys, 'stdout', io.TextIOWrapper(io.BytesIO())):
            edge_mcp_gate.main()
        self.assertLess(_time.monotonic() - t0, 4.0)


if __name__ == '__main__':
    unittest.main()
