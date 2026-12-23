# SPDX-License-Identifier: GPL-3.0-or-later
# Commands.py — Gromit-MPX command keys: start/quit Gromit, toggle drawing, open the control
# panel, undo, redo, clear the screen, show/hide the drawing.
#
# What / why: each key runs one client option (`gromit-mpx --toggle`, `--edit`, ...; the
# mapping is _logic.COMMANDS). Its face follows Gromit's reported state
# (_logic.key_face): toggles show the current mode and light up while it is on, Power is
# Start while Gromit is stopped and Quit while it runs, and the rest dim while Gromit is not
# running. Created 2026-12-18. Since 2026-12-23 a press while Gromit is stopped starts it
# first and then does what the key says (_base.GromitKey._run; which keys send their option
# after starting is _logic.if_stopped): dim means "not running yet", not "will fail".
#
# When to change: to add a command, add it to _logic.COMMANDS and _logic.key_face, give it a
# glyph in _face.command_face, subclass GromitCommand here and list it in COMMAND_ACTIONS.

from ._base import GromitKey
from ._face import command_face, tone_background
from ._logic import KeyFace, command_argv, if_stopped, key_face


class GromitCommand(GromitKey):
    COMMAND = ""  # key of _logic.COMMANDS (and of _logic.key_face)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._painted: KeyFace | None = None  # last face drawn, so ticks repaint on change only

    def on_key_down(self) -> None:
        self._run(command_argv(self._executable(), self.COMMAND), if_stopped=if_stopped(self.COMMAND))

    def _paint(self, force: bool) -> None:
        face = key_face(self.COMMAND, self.plugin_base.status.current)
        if face == self._painted and not force:
            return
        self._painted = face
        self.set_background_color(tone_background(face.tone))
        self.set_media(image=command_face(face.glyph, dim=face.dim), size=0.8)
        self.set_bottom_label(face.caption, font_size=12)


class Power(GromitCommand):
    """Start while Gromit is stopped (or its state is unknown), Quit while it runs."""

    COMMAND = "power"

    def on_key_down(self) -> None:
        if self.plugin_base.status.current.running:
            self._run(command_argv(self._executable(), "quit"), if_stopped=if_stopped("quit"))
        else:
            self._start()  # harmless if an instance runs after all: start_gromit asks first


class ToggleDrawing(GromitCommand):
    COMMAND = "toggle"


class EditPanel(GromitCommand):
    COMMAND = "edit"


class Undo(GromitCommand):
    COMMAND = "undo"


class Redo(GromitCommand):
    COMMAND = "redo"


class Clear(GromitCommand):
    COMMAND = "clear"


class ToggleVisibility(GromitCommand):
    COMMAND = "visibility"


# (action id suffix, display name, class) in the order StreamController lists them.
COMMAND_ACTIONS = [
    ("Power", "Start/Quit Gromit-MPX", Power),
    ("ToggleDrawing", "Draw/Mouse", ToggleDrawing),
    ("EditPanel", "Edit Pen (Control Panel)", EditPanel),
    ("Undo", "Undo", Undo),
    ("Redo", "Redo", Redo),
    ("Clear", "Clear Screen", Clear),
    ("ToggleVisibility", "Show/Hide Drawing", ToggleVisibility),
]
