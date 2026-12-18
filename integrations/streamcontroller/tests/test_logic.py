# SPDX-License-Identifier: GPL-3.0-or-later
# test_logic.py — the pure decisions behind the Gromit-MPX keys (com_dkrupke_GromitMPX/_logic.py).
#
# Why: a pen preset is stored by StreamController as loose JSON a user edits by hand in the
# UI; whatever is in there, a press must send Gromit a spec it accepts (Gromit rejects the
# whole spec on one bad item), and a failure must show a short reason on the key.

from com_dkrupke_GromitMPX._logic import (
    DEFAULT_EXECUTABLE,
    Pen,
    command_argv,
    failure_label,
    parse_hex,
    pen_argv,
    pen_from_settings,
    pen_identity,
    pen_spec,
    resolve_executable,
)


def test_parse_hex_accepts_short_and_long_forms():
    assert parse_hex("#e01b24") == (0xE0, 0x1B, 0x24)
    assert parse_hex("E01B24") == (0xE0, 0x1B, 0x24)
    assert parse_hex(" #fff ") == (255, 255, 255)


def test_parse_hex_rejects_anything_else():
    for text in ("", "#", "#ff", "#fffff", "red", "#gg0000", None):
        assert parse_hex(text) is None


def test_settings_become_a_pen_with_normalised_values():
    pen = pen_from_settings({"color": "E01B24", "width": "8", "type": "LINE", "arrow": True, "draw": False})
    assert pen == Pen(color="#e01b24", width=8, type="line", arrow=True, draw=False)


def test_bad_settings_fall_back_to_defaults_instead_of_failing():
    """A press must never send Gromit a spec it would reject as a whole."""
    pen = pen_from_settings({"color": "blurple", "width": "fat", "type": "spray", "arrow": "x"})
    assert pen == Pen()


def test_width_is_clamped_to_what_gromit_accepts():
    assert pen_from_settings({"width": 0}).width == 1
    assert pen_from_settings({"width": 9999}).width == 500


def test_empty_settings_give_the_default_pen():
    assert pen_from_settings({}) == Pen()
    assert pen_from_settings(None) == Pen()


def test_pen_spec_lists_every_property():
    pen = Pen(color="#3584e4", width=12, type="rect", arrow=False, draw=True)
    assert pen_spec(pen) == "color=#3584e4 width=12 type=rect arrow=off draw=on"


def test_pen_argv_passes_the_spec_as_one_argument():
    assert pen_argv("/opt/gromit-mpx", Pen()) == ["/opt/gromit-mpx", "--pen", pen_spec(Pen())]


def test_command_argv_maps_known_commands_only():
    assert command_argv("g", "toggle") == ["g", "--toggle"]
    assert command_argv("g", "edit") == ["g", "--edit"]
    try:
        command_argv("g", "rm -rf")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown command must raise")


def test_identity_ignores_label_and_draw():
    """Two keys with the same pen but different labels both light up as active."""
    a = Pen(color="#ffffff", width=4, label="A", draw=True)
    b = Pen(color="#ffffff", width=4, label="B", draw=False)
    assert pen_identity(a) == pen_identity(b)
    assert pen_identity(a) != pen_identity(Pen(color="#ffffff", width=5))


def test_resolve_executable():
    assert resolve_executable(None) == DEFAULT_EXECUTABLE
    assert resolve_executable("   ") == DEFAULT_EXECUTABLE
    assert resolve_executable("~/bin/gromit-mpx").endswith("/bin/gromit-mpx")
    assert not resolve_executable("~/bin/gromit-mpx").startswith("~")


def test_failure_labels_say_what_to_fix():
    # No instance running: the binary started as a new instance and rejected the option.
    assert failure_label(1, 'Unknown Option for Gromit-MPX startup: "--pen"') == "not running"
    # A running instance, but the client binary predates --pen/--edit (e.g. the distro build).
    assert failure_label(1, 'Unknown Option to control a running Gromit-MPX process: "--pen"') == "too old"
    assert failure_label(1, "--pen: invalid pen spec item") == "bad pen"
    assert failure_label(1, "") == "error"
