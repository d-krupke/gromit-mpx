# SPDX-License-Identifier: GPL-3.0-or-later
# test_contract.py — the plugin and Gromit-MPX's `--pen` parser agree on the spec grammar.
#
# Why: the plugin builds `--pen` specs (_logic.pen_spec) that Gromit parses in C
# (src/penspec.c). Gromit rejects a whole spec on one item it does not know, so a tool type
# or width limit that drifts on one side breaks the key silently. Both live in this
# repository; these tests read the C source so the drift fails here instead.

import re
from pathlib import Path

from com_dkrupke_GromitMPX._logic import MAX_WIDTH, MIN_WIDTH, PAINT_TYPES, Pen, pen_spec

SRC = Path(__file__).resolve().parents[3] / "src"


def test_tool_types_match_the_c_parser():
    c_source = (SRC / "penspec.c").read_text()
    c_types = re.findall(r'\{ "(\w+)", GROMIT_\w+ \}', c_source)
    assert sorted(c_types) == sorted(PAINT_TYPES)


def test_width_limit_matches_the_c_parser():
    header = (SRC / "penspec.h").read_text()
    match = re.search(r"#define PEN_SPEC_MAX_WIDTH (\d+)", header)
    assert match is not None
    assert int(match.group(1)) == MAX_WIDTH
    assert MIN_WIDTH == 1


def test_spec_keys_are_documented_in_the_c_header():
    header = (SRC / "penspec.h").read_text()
    keys = [item.split("=")[0] for item in pen_spec(Pen()).split()]
    for key in keys:
        assert re.search(rf"^ \*\s+{key}=", header, re.MULTILINE), key
