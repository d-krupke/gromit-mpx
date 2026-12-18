# SPDX-License-Identifier: GPL-3.0-or-later
# conftest.py — makes this directory importable so tests can `from com_dkrupke_GromitMPX import _logic`.
#
# The plugin folder has no __init__.py (StreamController loads it as a namespace package),
# so we rely on Python's implicit namespace packages: having this directory on sys.path lets
# `com_dkrupke_GromitMPX._logic` import cleanly under pytest without packaging the plugin.

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
