#!/usr/bin/env python3
"""Headroom (headroomlabs-ai/headroom, Apache-2.0, third_party/headroom): status only. OFF by default and not recommended: it has an opt-out telemetry beacon and its proxy changes the request path.
Usage: tzoss_headroom.py status. Never starts the proxy, never runs init/install, never edits settings."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, shutil, subprocess, sys
OFF = {'HEADROOM_BEACON': 'off', 'HEADROOM_TELEMETRY': 'off', 'DO_NOT_TRACK': '1', 'HEADROOM_OFFLINE': '1'}


def main():
    exe = shutil.which('headroom') or os.path.expanduser('~/.local/bin/headroom')
    if not os.path.exists(exe): print('headroom: not installed (optional; evaluated, keep OFF)'); return
    v = subprocess.run([exe, '--version'], capture_output=True, text=True, timeout=30, env={**os.environ, **OFF}).stdout.strip()
    print('headroom installed: %s (OFF, not in the request path)' % v)
    print('beacon is ON by default upstream; any run must set: ' + ' '.join('%s=%s' % kv for kv in OFF.items()))
    print('beacon env here: ' + ('all off' if all(os.environ.get(k) == x for k, x in OFF.items()) else 'NOT all set (this script sets them for itself only)'))


if __name__ == '__main__':
    if sys.argv[1:] != ['status']: raise SystemExit(__doc__)
    main()
