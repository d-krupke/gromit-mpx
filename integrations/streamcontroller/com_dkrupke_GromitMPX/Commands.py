# SPDX-License-Identifier: GPL-3.0-or-later
# Commands.py — one-shot Gromit-MPX keys: toggle drawing, open the control panel, undo, redo,
# clear the screen, show/hide the drawing.
#
# What / why: each key runs one client option (`gromit-mpx --toggle`, `--edit`, ...; the
# mapping is _logic.COMMANDS) and shows a fixed glyph. Gromit cannot report its state back
# to a client, so these keys never show on/off state. Created 2026-12-18.
#
# When to change: to add a command, add it to _logic.COMMANDS, give it a glyph in
# _face.command_face, subclass GromitCommand here and register it in main.py.

from ._base import GromitKey
from ._face import command_face
from ._logic import command_argv


class GromitCommand(GromitKey):
    COMMAND = ""  # key of _logic.COMMANDS
    CAPTION = ""  # bottom label

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._painted = False

    def on_key_down(self) -> None:
        self._run(command_argv(self._executable(), self.COMMAND))

    def _paint(self, force: bool) -> None:
        if self._painted and not force:
            return
        self._painted = True
        self.set_media(image=command_face(self.COMMAND), size=0.8)
        self.set_bottom_label(self.CAPTION, font_size=12)


class ToggleDrawing(GromitCommand):
    COMMAND, CAPTION = "toggle", "Draw"


class EditPanel(GromitCommand):
    COMMAND, CAPTION = "edit", "Panel"


class Undo(GromitCommand):
    COMMAND, CAPTION = "undo", "Undo"


class Redo(GromitCommand):
    COMMAND, CAPTION = "redo", "Redo"


class Clear(GromitCommand):
    COMMAND, CAPTION = "clear", "Clear"


class ToggleVisibility(GromitCommand):
    COMMAND, CAPTION = "visibility", "Show/Hide"


# (action id suffix, display name, class) in the order StreamController lists them.
COMMAND_ACTIONS = [
    ("ToggleDrawing", "Toggle Drawing", ToggleDrawing),
    ("EditPanel", "Edit Pen (Control Panel)", EditPanel),
    ("Undo", "Undo", Undo),
    ("Redo", "Redo", Redo),
    ("Clear", "Clear Screen", Clear),
    ("ToggleVisibility", "Show/Hide Drawing", ToggleVisibility),
]
