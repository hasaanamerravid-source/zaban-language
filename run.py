#!/usr/bin/env python3
"""Convenience launcher:  python3 run.py examples/01_hello.zb

This simply forwards to the Zabān CLI so you do not need to remember
``python3 -m zaban``.
"""

import sys

from zaban.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
