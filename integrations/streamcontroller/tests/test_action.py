# SPDX-License-Identifier: GPL-3.0-or-later
# test_action.py — the keys end to end against a recording Gromit client (tests/harness.py).
#
# Why: pins what a press sends to Gromit, that the "active" ring follows the last pen
# chosen on the deck across keys, and that a failure is visible on the key and then clears.

from com_dkrupke_GromitMPX._gromit import GromitError
from com_dkrupke_GromitMPX._logic import Pen, pen_spec
from tests.harness import World

RED = {"color": "#e01b24", "width": 6, "type": "pen"}
BLUE = {"color": "#1c71d8", "width": 12, "type": "line", "arrow": True}


def ringed(key) -> bool:
    """Whether the key face shows the white 'active' ring (top-edge centre pixel)."""
    return key.face["media"].getpixel((72, 2)) == (255, 255, 255, 255)


def test_press_sends_the_preset_to_the_configured_binary():
    world = World(executable="/opt/gromit-mpx")
    world.pen(**BLUE).on_key_down()
    assert world.runs == [
        ["/opt/gromit-mpx", "--pen", pen_spec(Pen(color="#1c71d8", width=12, type="line", arrow=True))]
    ]


def test_unset_executable_falls_back_to_path():
    world = World(executable="")
    world.pen(**RED).on_key_down()
    assert world.runs[0][0] == "gromit-mpx"


def test_active_ring_follows_the_last_pen_chosen_on_the_deck():
    world = World()
    red, blue, red_twin = world.pen(**RED), world.pen(**BLUE), world.pen(**RED, label="Red too")
    assert not any(ringed(k) for k in (red, blue, red_twin))

    red.on_key_down()
    for key in (blue, red_twin):
        key.on_tick()
    assert ringed(red) and ringed(red_twin) and not ringed(blue)

    blue.on_key_down()
    for key in (red, red_twin):
        key.on_tick()
    assert ringed(blue) and not ringed(red) and not ringed(red_twin)


def test_failed_press_does_not_move_the_ring_and_shows_why_for_a_while():
    world = World()
    red, blue = world.pen(**RED), world.pen(**BLUE)
    red.on_key_down()
    world.fail = GromitError("not running")
    blue.on_key_down()
    assert world.plugin.active_pen is not None and ringed(red) is True
    assert blue.face["center"] == "not running"

    world.advance(1)
    blue.on_tick()
    assert blue.face["center"] == "not running"  # held, not repainted away by the tick

    world.advance(world.base.ERROR_HOLD)
    blue.on_tick()
    assert blue.face["center"] == ""
    assert blue.face["bg"] != [120, 30, 30, 255]


def test_command_keys_run_their_option():
    world = World()
    for name, option in [
        ("ToggleDrawing", "--toggle"),
        ("EditPanel", "--edit"),
        ("Undo", "--undo"),
        ("Redo", "--redo"),
        ("Clear", "--clear"),
        ("ToggleVisibility", "--visibility"),
    ]:
        world.command(name).on_key_down()
        assert world.runs[-1] == ["/opt/gromit-mpx", option]


def test_editing_the_settings_repaints_the_key():
    world = World()
    key = world.pen(**RED)
    key._save("width", 20)
    assert key.face["bottom"] == "20 px"
