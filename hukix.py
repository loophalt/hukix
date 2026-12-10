#!/usr/bin/env python3
"""Hukix — a terminal coding agent with a security scanner built in.

This is the Hukix entry point (issue #97): ``hukix`` on the command
line and ``import hukix`` in Python. The implementation still lives in
the ``nexvora`` module, which is kept importable so existing scripts,
the legacy ``nexvora`` command, and pre-rename state (.nexvora.json,
.nexvora/ sessions, NEXVORA.md) keep working during the rename.
"""

import sys

from nexvora import *  # noqa: F401,F403 - re-export the public surface
from nexvora import main

if __name__ == "__main__":
    sys.exit(main())
