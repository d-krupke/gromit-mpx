# SPDX-License-Identifier: GPL-3.0-or-later
# test_action.py — the keys end to end against a recording Gromit client (tests/harness.py).
#
# Why: pins what a press sends to Gromit, that the "active" ring follows the last pen
# chosen on the deck across keys, that a failure is visible on the key and then clears, and
# that command keys follow Gromit's reported state.

from com_dkrupke_GromitMPX._gromit import GromitError
from com_dkrupke_GromitMPX._logic import Pen, Status, pen_spec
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
    world.fail = GromitError("timeout")
    blue.on_key_down()
    assert world.plugin.active_pen is not None and ringed(red) is True
    assert blue.face["center"] == "timeout"

    world.advance(1)
    blue.on_tick()
    assert blue.face["center"] == "timeout"  # held, not repainted away by the tick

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


def test_power_starts_a_stopped_gromit_and_sends_nothing_else():
    # Start launches Gromit and waits until it answers, so the face shows Quit at once.
    world = World()
    world.state = Status(mode="stopped")
    key = world.command("Power")
    assert key.face["bottom"] == "Start"
    key.on_key_down()
    assert world.history == [("start", "/opt/gromit-mpx")]
    assert key.face["bottom"] == "Quit"  # the deck follows at once, not on the next tick


def test_power_quits_a_running_gromit():
    world = World()
    key = world.command("Power")
    assert key.face["bottom"] == "Quit"
    key.on_key_down()
    assert world.history == [("run", "--quit")]


def test_start_failure_shows_on_the_key():
    world = World()
    world.state = Status(mode="stopped")
    key = world.command("Power")
    world.start_fail = world.base.GromitError("not found")
    key.on_key_down()
    assert key.face["center"] == "not found"


def test_keys_follow_a_mode_change_made_elsewhere():
    # E.g. the hotkey turned drawing on: the toggle lights up without being pressed.
    world = World()
    toggle, power = world.command("ToggleDrawing"), world.command("Power")
    assert toggle.face["bottom"] == "Mouse"
    world.set_state(mode="draw")
    assert toggle.face["bottom"] == "Drawing"
    assert toggle.face["bg"][3] == 255  # lit
    world.set_state(mode="stopped")
    assert power.face["bottom"] == "Start"


def test_a_press_asks_for_the_new_state_at_once():
    world = World()
    toggle = world.command("ToggleDrawing")
    before = world.polls
    world.state = Status(mode="draw")  # what the press will have done
    toggle.on_key_down()
    assert world.polls == before + 1
    assert toggle.face["bottom"] == "Drawing"


def test_ticks_poll_gromit_about_once_a_second():
    world = World()
    keys = [world.command("Undo") for _ in range(5)]
    world.advance(1.0)
    before = world.polls
    for key in keys:
        key.on_tick()
    assert world.polls == before + 1


def test_an_error_face_is_not_painted_over_by_a_state_change():
    world = World()
    key = world.command("ToggleDrawing")
    world.fail = world.base.GromitError("timeout")
    key.on_key_down()
    world.set_state(mode="draw")
    assert key.face["center"] == "timeout"


def page_reload(world, key) -> None:
    """What StreamController does whenever the page is shown: wipe the face, then on_update()."""
    key.face.clear()
    key.on_update()


def test_a_page_reload_clears_a_pending_error_face():
    world = World()
    key = world.command("Undo")
    world.fail = world.base.GromitError("timeout")
    key.on_key_down()
    page_reload(world, key)
    assert key.face["bottom"] == "Undo"
    key.on_tick()
    assert key.face.get("center", "") == ""


def test_returning_to_the_page_repaints_with_the_current_state():
    # The state changed while another page was shown (no ticks there); the reload must show
    # the new state at once, not the face from before the page was left.
    world = World()
    toggle, pen = world.command("ToggleDrawing"), world.pen(**RED)
    world.state = Status(mode="draw")
    world.advance(30)  # time spent on another page
    page_reload(world, toggle)
    page_reload(world, pen)
    assert toggle.face["bottom"] == "Drawing"
    assert pen.face["bottom"] == "6 px"


def test_a_page_reload_asks_gromit_once_for_all_keys():
    world = World()
    keys = [world.command("Undo") for _ in range(10)]
    world.advance(30)
    before = world.polls
    for key in keys:
        page_reload(world, key)
    assert world.polls == before + 1


# --- a press while Gromit is not running starts it first ---------------------------------


def test_a_press_while_stopped_starts_gromit_then_does_what_the_key_says():
    # Forgetting to press Start first must not make the key look dead: the press starts
    # Gromit, waits for it, and then switches to drawing as if Gromit had been running.
    world = World()
    world.state = Status(mode="stopped")
    toggle = world.command("ToggleDrawing")
    toggle.on_key_down()
    assert world.history == [("start", "/opt/gromit-mpx"), ("run", "--toggle")]
    assert toggle.face.get("center", "") == ""  # no error face


def test_a_pen_pressed_while_stopped_starts_gromit_and_takes_the_ring():
    world = World()
    world.state = Status(mode="stopped")
    red = world.pen(**RED)
    red.on_key_down()
    assert [step for step, _ in world.history] == ["start", "run"]
    assert world.runs == [["/opt/gromit-mpx", "--pen", pen_spec(Pen(color="#e01b24", width=6, type="pen"))]]
    assert ringed(red)


def test_gromit_gone_since_the_last_poll_is_started_and_the_press_sent_again():
    # The deck still believes Gromit runs (it quit less than a second ago), so the press goes
    # out, comes back "not running", and is sent once more after starting Gromit.
    world = World()
    toggle = world.command("ToggleDrawing")
    world.fail = GromitError("not running")
    toggle.on_key_down()
    assert world.history == [("run", "--toggle"), ("start", "/opt/gromit-mpx"), ("run", "--toggle")]
    assert toggle.face.get("center", "") == ""


def test_keys_pointless_on_a_fresh_gromit_only_start_it():
    # Show/Hide would hide the Gromit it just started; Clear/Undo/Redo have nothing to act on.
    world = World()
    world.state = Status(mode="stopped")
    for name in ("ToggleVisibility", "Clear", "Undo", "Redo"):
        world.state = Status(mode="stopped")
        world.plugin.status.poll(force=True)
        key = world.command(name)
        world.history.clear()
        key.on_key_down()
        assert world.history == [("start", "/opt/gromit-mpx")], name
        assert key.face.get("center", "") == ""


def test_quit_after_gromit_already_stopped_does_not_start_it():
    # Quit from the tray, then Quit on the deck before it noticed: nothing to do, no error,
    # and above all no Gromit popping up only to be quit again.
    world = World()
    power = world.command("Power")
    world.fail = GromitError("not running")
    power.on_key_down()
    assert world.history == [("run", "--quit")]
    assert power.face.get("center", "") == ""


def test_a_started_gromit_that_still_says_not_running_shows_it():
    # Started and answering --status, yet the option is refused: say so instead of looping.
    world = World()
    world.state = Status(mode="stopped")
    toggle = world.command("ToggleDrawing")
    world.while_starting = lambda: setattr(world, "fail", GromitError("not running"))
    toggle.on_key_down()
    assert world.history == [("start", "/opt/gromit-mpx"), ("run", "--toggle")]
    assert toggle.face["center"] == "not running"


def test_other_failures_do_not_start_gromit():
    world = World()
    pen = world.pen(**RED)
    world.fail = GromitError("bad pen")
    pen.on_key_down()
    assert [step for step, _ in world.history] == ["run"]  # Gromit answered: it is running
    assert pen.face["center"] == "bad pen"


def test_the_key_says_starting_while_gromit_comes_up_then_clears():
    world = World()
    world.state = Status(mode="stopped")
    toggle = world.command("ToggleDrawing")
    seen = []
    world.while_starting = lambda: seen.append(toggle.face.get("center"))
    toggle.on_key_down()
    assert seen == ["starting"]
    assert toggle.face["center"] == ""


def test_a_start_that_fails_shows_why_and_sends_nothing():
    world = World()
    world.state = Status(mode="stopped")
    clear = world.command("Clear")
    world.start_fail = GromitError("timeout")
    clear.on_key_down()
    assert world.runs == []
    assert clear.face["center"] == "timeout"


def test_starting_clears_an_error_face_still_on_the_key():
    world = World()
    world.state = Status(mode="stopped")
    pen = world.pen(**RED)
    world.fail = GromitError("timeout")
    world.state = Status(mode="off")
    pen.on_key_down()  # fails: red error face
    world.state = Status(mode="stopped")
    world.plugin.status.poll(force=True)
    pen.on_key_down()  # starts Gromit; the stale red face must not stay behind "starting"
    assert pen.face["bg"] != [120, 30, 30, 255]
    assert pen.face["center"] == ""
