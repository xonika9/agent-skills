#!/usr/bin/env python3
"""Verify the Microsoft Edge automation profile behind a CDP port on macOS or Linux.

CLI usage:
    python3 agent_edge.py [--port 9223] [--profile PATH]

edge_mcp_gate.py also imports the verifier functions.

Regression checks: python3 -m unittest discover -s this-directory -p 'test_*.py'
"""

import argparse
import ctypes
import os
from pathlib import Path
import struct
import subprocess
import sys


PORT = 9223
BROWSER_NAMES = {'Microsoft Edge', 'msedge'}


def profile_path():
    if sys.platform == 'darwin':
        return Path.home() / 'Library/Application Support/Microsoft Edge Automation'
    if sys.platform.startswith('linux'):
        return Path.home() / '.config/microsoft-edge-agent'
    raise ValueError('this Edge adapter requires macOS or Linux')


def process_argv(pid):
    """Read the exact argument vector without flattening argument boundaries or logging them."""
    if sys.platform.startswith('linux'):
        data = Path(f'/proc/{pid}/cmdline').read_bytes()
        if not data.endswith(b'\0'):
            raise ValueError('truncated process arguments')
        args = [os.fsdecode(arg) for arg in data[:-1].split(b'\0')]
        if len(args) == 1:
            # Chromium rewrites its process title, so the vector arrives space-joined.
            # Splitting can only add or break switches; verify_profile rejects both.
            args = args[0].split()
        return args
    if sys.platform != 'darwin':
        raise ValueError('this Edge adapter requires macOS or Linux')
    libc = ctypes.CDLL(None, use_errno=True)
    sysctl = libc.sysctl
    sysctl.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_uint, ctypes.c_void_p,
                       ctypes.POINTER(ctypes.c_size_t), ctypes.c_void_p, ctypes.c_size_t]
    sysctl.restype = ctypes.c_int
    mib = (ctypes.c_int * 3)(1, 49, pid)  # CTL_KERN, KERN_PROCARGS2
    size = ctypes.c_size_t()
    if sysctl(mib, 3, None, ctypes.byref(size), None, 0) != 0:
        raise OSError(ctypes.get_errno(), 'cannot size browser arguments')
    if not 4 < size.value <= 64 * 1024 * 1024:
        raise ValueError('invalid process argument size')
    buffer = ctypes.create_string_buffer(size.value)
    if sysctl(mib, 3, buffer, ctypes.byref(size), None, 0) != 0:
        raise OSError(ctypes.get_errno(), 'cannot read browser arguments')
    data = buffer.raw[:size.value]
    argc = struct.unpack_from('i', data)[0]
    position = data.find(b'\0', 4)
    if argc < 1 or argc > len(data) or position == -1:
        raise ValueError('invalid process argument header')
    while position < len(data) and data[position] == 0:
        position += 1
    args = []
    for _ in range(argc):
        end = data.find(b'\0', position)
        if end == -1:
            raise ValueError('truncated process arguments')
        args.append(os.fsdecode(data[position:end]))
        position = end + 1
    return args


def verify_profile(args, profile, port):
    """Reject missing, duplicate or prefix-matching browser switches."""
    if not args or Path(args[0]).name not in BROWSER_NAMES:
        raise ValueError('listener is not the Microsoft Edge browser process')
    expected = {'user-data-dir': str(profile), 'remote-debugging-port': str(port)}
    found = {name: [] for name in expected}
    # Chromium's POSIX CommandLine trims each argument, accepts '-' and '--',
    # and takes switch values only from '=' (base/command_line.cc).
    for raw_arg in args[1:]:
        arg = raw_arg.strip(' \t\r\n\v\f')
        if arg == '--':
            break
        if not arg.startswith('-'):
            continue
        switch = arg[2:] if arg.startswith('--') else arg[1:]
        name, equals, value = switch.partition('=')
        if name in expected:
            if not equals:
                raise ValueError('browser switch values require equals')
            found[name].append(value)
    if any(found[name] != [value] for name, value in expected.items()):
        raise ValueError('listener does not match the expected Edge profile and port')


def listener_pids(port):
    """Return listening TCP PIDs for port via lsof."""
    result = subprocess.run(
        ['lsof', '-nP', f'-tiTCP:{port}', '-sTCP:LISTEN'],
        capture_output=True, text=True, timeout=3,
    )
    return set(result.stdout.split())


def verify_port(port, profile):
    """Verify the single listener on port matches profile; return its PID or raise ValueError."""
    pids = listener_pids(port)
    if not pids:
        raise ValueError(f'no process is listening on TCP port {port}')
    if len(pids) != 1 or not all(pid.isdecimal() and int(pid) > 0 for pid in pids):
        raise ValueError(f'ambiguous listeners on TCP port {port}')
    pid = int(pids.pop())
    verify_profile(process_argv(pid), profile, port)
    return pid


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Verify the Microsoft Edge automation profile listening on a local CDP port.'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=int(os.environ.get('EDGE_AGENT_PORT', PORT)),
        help=f'Local CDP port (default: EDGE_AGENT_PORT or {PORT})',
    )
    parser.add_argument(
        '--profile',
        default=os.environ.get('EDGE_AGENT_PROFILE') or None,
        help='Expected Edge --user-data-dir path (default: EDGE_AGENT_PROFILE or platform default)',
    )
    args = parser.parse_args(argv)
    try:
        profile = args.profile if args.profile is not None else str(profile_path())
        pid = verify_port(args.port, profile)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f'Edge profile verification failed on port {args.port}: {exc}', file=sys.stderr)
        return 1
    print(f'Verified Edge automation profile on port {args.port} (pid {pid}).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
