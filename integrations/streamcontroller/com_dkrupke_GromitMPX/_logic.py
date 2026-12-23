# SPDX-License-Identifier: GPL-3.0-or-later
# _logic.py — pure decisions for the Gromit-MPX keys: settings → pen, pen → command line,
# a failed command → a short key label, and Gromit's reported state → what each command key
# shows. No I/O, no StreamController imports.
#
# Created 2026-12-18 with the plugin. Gromit-MPX is controlled by running its own binary as a
# client (`gromit-mpx --pen SPEC`, `--toggle`, ...), which forwards the request to the running
# instance. `--pen` and `--edit` are added by this repository's Gromit-MPX; src/penspec.h
# defines the spec grammar this module must stay in step with (tests/test_contract.py
# checks the two agree).
#
# `--status` (also this repository's) prints one line such as "mode=draw visible=yes"; see
# src/status.h for its keys.
#
# When to change: when Gromit's spec grammar or client options change, or to add a command.

import os
from dataclasses import dataclass

# Every tool type `--pen type=` accepts (src/penspec.c), in the order the config UI lists them.
PAINT_TYPES = ("pen", "line", "rect", "circle", "smooth", "orthogonal", "eraser", "recolor")
MIN_WIDTH, MAX_WIDTH = 1, 500  # PEN_SPEC_MAX_WIDTH in src/penspec.h
DEFAULT_EXECUTABLE = "gromit-mpx"

# Command keys: our name → Gromit client option. Only these are ever executed.
COMMANDS = {
    "toggle": "--toggle",
    "edit": "--edit",
    "undo": "--undo",
    "redo": "--redo",
    "clear": "--clear",
    "visibility": "--visibility",
    "quit": "--quit",
}


# What a press does while Gromit is not running (a pen key always starts, then sends).
START_THEN_SEND, START_ONLY, NOTHING = "start, then send", "start", "nothing"
_IF_STOPPED = {
    "toggle": START_THEN_SEND,
    "edit": START_THEN_SEND,
    # On a fresh, empty, visible Gromit these would do nothing, or hide it again at once.
    "undo": START_ONLY,
    "redo": START_ONLY,
    "clear": START_ONLY,
    "visibility": START_ONLY,
    "quit": NOTHING,  # already done
}


def if_stopped(command: str) -> str:
    """What pressing `command` does while Gromit is not running: START_THEN_SEND, ...ONLY, NOTHING."""
    if command not in _IF_STOPPED:
        raise ValueError(f"unknown Gromit command: {command!r}")
    return _IF_STOPPED[command]


@dataclass(frozen=True)
class Pen:
    """One preset as it is sent to Gromit. `draw`: enter Draw mode after switching."""

    color: str = "#e01b24"  # always normalised "#rrggbb"
    width: int = 6
    type: str = "pen"
    arrow: bool = False
    draw: bool = True
    label: str = ""


def parse_hex(text: str | None) -> tuple[int, int, int] | None:
    """'#rgb' / '#rrggbb' (the '#' optional, any case) → (r, g, b); anything else → None."""
    digits = (text or "").strip().lstrip("#")
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    if len(digits) != 6:
        return None
    try:
        value = int(digits, 16)
    except ValueError:
        return None
    return (value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF


def to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def pen_from_settings(settings: dict | None) -> Pen:
    """Build a Pen from an action's stored settings; an invalid value falls back to the default.

    Falling back (rather than failing) keeps a half-configured key usable: Gromit rejects a
    whole spec on one bad item, so we must never send one.
    """
    s = settings or {}
    default = Pen()
    rgb = parse_hex(s.get("color"))
    kind = str(s.get("type") or "").strip().lower()
    return Pen(
        color=to_hex(rgb) if rgb else default.color,
        width=_width(s.get("width"), default.width),
        type=kind if kind in PAINT_TYPES else default.type,
        arrow=_flag(s.get("arrow"), default.arrow),
        draw=_flag(s.get("draw"), default.draw),
        label=str(s.get("label") or "").strip(),
    )


def pen_spec(pen: Pen) -> str:
    """The `--pen` argument for this pen (grammar: src/penspec.h in the Gromit fork)."""
    on_off = {True: "on", False: "off"}
    return f"color={pen.color} width={pen.width} type={pen.type} arrow={on_off[pen.arrow]} draw={on_off[pen.draw]}"


def pen_identity(pen: Pen) -> tuple:
    """What makes two keys 'the same pen' for the active highlight (label and draw excluded)."""
    return (pen.color, pen.width, pen.type, pen.arrow)


def pen_argv(executable: str, pen: Pen) -> list[str]:
    return [executable, "--pen", pen_spec(pen)]


def status_argv(executable: str) -> list[str]:
    return [executable, "--status"]


def start_argv(executable: str) -> list[str]:
    """Gromit without options: starts the main instance, or exits if one is running."""
    return [executable]


def command_argv(executable: str, command: str) -> list[str]:
    if command not in COMMANDS:
        raise ValueError(f"unknown Gromit command: {command!r}")
    return [executable, COMMANDS[command]]


def resolve_executable(setting: str | None) -> str:
    """The configured Gromit binary (`~` expanded), or `gromit-mpx` from PATH when unset."""
    text = (setting or "").strip()
    return os.path.expanduser(text) if text else DEFAULT_EXECUTABLE


def failure_label(returncode: int | None, stderr: str) -> str:
    """A key-sized reason for a failed client run; the full stderr is logged separately."""
    if "Gromit-MPX startup" in stderr:
        # No instance owned the control selection, so the binary tried to start one and
        # rejected the client option: Gromit is not running.
        return "not running"
    if "Unknown Option to control" in stderr:
        return "too old"  # this binary predates --pen/--edit: point the plugin at the fork
    if "--pen:" in stderr:
        return "bad pen"
    return "error"


# --- state -------------------------------------------------------------------

_MODES = ("draw", "edit", "off", "stopped")


@dataclass(frozen=True)
class Status:
    """Gromit's state as `--status` reported it.

    mode: "draw" (drawing), "edit" (control panel open), "off" (normal mouse), "stopped"
    (not running), or "unknown" (not asked yet, or the binary cannot answer).
    """

    mode: str = "unknown"
    visible: bool = True

    @property
    def running(self) -> bool:
        return self.mode in ("draw", "edit", "off")


def parse_status(text: str | None) -> Status:
    """The `--status` line → Status; unknown keys are ignored, a bad line gives "unknown"."""
    fields = dict(item.split("=", 1) for item in (text or "").split() if "=" in item)
    mode = fields.get("mode")
    if mode not in _MODES:
        return Status()
    return Status(mode=mode, visible=fields.get("visible") != "no")


@dataclass(frozen=True)
class KeyFace:
    """What a command key shows. tone: "" plain, "on" (an active mode), "running" (power)."""

    glyph: str
    caption: str
    tone: str = ""
    dim: bool = False  # Gromit is not running; a press starts it before doing its job


# The command keys whose face does not depend on the state, with their captions.
CAPTIONS = {"undo": "Undo", "redo": "Redo", "clear": "Clear"}


def key_face(command: str, status: Status) -> KeyFace:
    """What the key for `command` shows while Gromit is in `status`.

    Toggles show the current state (lit while on), so a glance at the deck says whether a
    stroke on the tablet will draw or click. "power" is Start while stopped, Quit while
    running. An unknown state looks like the plain, undimmed key.
    """
    dim = status.mode == "stopped"
    if command == "power":
        if status.running:
            return KeyFace("quit", "Quit", tone="running")
        return KeyFace("start", "Start")
    if command == "toggle":
        if status.mode == "draw":
            return KeyFace("toggle", "Drawing", tone="on")
        return KeyFace("mouse", "Mouse", dim=dim)
    if command == "edit":
        return KeyFace("edit", "Panel", tone="on" if status.mode == "edit" else "", dim=dim)
    if command == "visibility":
        if status.running and not status.visible:
            return KeyFace("hidden", "Hidden", tone="on")
        return KeyFace("visibility", "Visible", dim=dim)
    if command in CAPTIONS:
        return KeyFace(command, CAPTIONS[command], dim=dim)
    raise ValueError(f"unknown Gromit command: {command!r}")


def _width(value, default: int) -> int:
    try:
        width = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    return max(MIN_WIDTH, min(MAX_WIDTH, width))


def _flag(value, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    return default
