#!/usr/bin/env python3
"""Adapter for 100x (MIT, github.com/DeadInternetStudios/100x-engineer-skill): runs its `100x` CLI if you installed it.
Nothing is vendored or downloaded here; its own installer verifies a pinned release checksum. Usage: tz oss run 100x [ARGS]"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import shutil, subprocess, sys

DOCS = 'https://github.com/DeadInternetStudios/100x-engineer-skill/blob/main/docs/install.md#install-a-pinned-release'
exe = shutil.which('100x')
if not exe:
    print('100x is not installed. Install the pinned release (checksum checked) from:\n  ' + DOCS +
          '\nThen run `100x install` to link its skills into Claude Code, then /100x-setup.', file=sys.stderr)
    sys.exit(3)
sys.exit(subprocess.call([exe] + sys.argv[1:]))
