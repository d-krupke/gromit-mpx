# SPDX-License-Identifier: GPL-3.0-or-later
# PenPreset.py — a key that switches Gromit-MPX's main pen to a stored preset.
#
# What / why: each key holds one pen (colour, width, tool type, arrow) configured in the
# StreamController UI and draws a sample of it. A press runs `gromit-mpx --pen SPEC`, which
# changes the main tool (what the pen draws with no extra buttons) and, if "Start drawing" is
# on, switches Gromit to Draw mode. The pen last selected from the deck gets a white ring on
# every key that holds it; the plugin cannot see changes made in Gromit's own panel, so the
# ring means "last chosen here". Created 2026-12-18.
#
# When to change: to add a pen property (also extend _logic.Pen/pen_spec and Gromit's
# src/penspec.c) or restyle the config rows.

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

from ._base import GromitKey
from ._face import label_colour, pen_background, pen_face
from ._logic import MAX_WIDTH, MIN_WIDTH, PAINT_TYPES, pen_argv, pen_from_settings, pen_identity, to_hex

_TYPE_LABELS = [t.capitalize() for t in PAINT_TYPES]


class PenPreset(GromitKey):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._painted: tuple | None = None  # (pen, active) last drawn, so ticks repaint on change only

    def on_key_down(self) -> None:
        pen = pen_from_settings(self.get_settings())

        def selected() -> None:
            self.plugin_base.active_pen = pen_identity(pen)
            self._paint(force=False)  # sibling keys pick the change up on their next tick

        self._run(pen_argv(self._executable(), pen), on_success=selected)

    def _paint(self, force: bool) -> None:
        pen = pen_from_settings(self.get_settings())
        active = getattr(self.plugin_base, "active_pen", None) == pen_identity(pen)
        state = (pen, active)
        if not force and state == self._painted:
            return
        self._painted = state
        self.set_background_color(list(pen_background(pen)))
        self.set_media(image=pen_face(pen, active), size=1.0)
        text = label_colour(pen)
        self.set_top_label(pen.label, color=text)
        self.set_bottom_label(f"{pen.width} px", color=text, font_size=12)

    # --- config ------------------------------------------------------------

    def get_config_rows(self) -> list:
        pen = pen_from_settings(self.get_settings())

        label_row = Adw.EntryRow(title="Label (top of key)")
        label_row.set_text(pen.label)
        label_row.connect("notify::text", lambda row, _: self._save("label", row.get_text()))

        colour_button = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False))
        colour_button.set_valign(Gtk.Align.CENTER)
        rgba = Gdk.RGBA()
        rgba.parse(pen.color)
        colour_button.set_rgba(rgba)
        colour_button.connect("notify::rgba", lambda button, _: self._save("color", _rgba_hex(button.get_rgba())))
        colour_row = Adw.ActionRow(title="Colour")
        colour_row.add_suffix(colour_button)
        colour_row.set_activatable_widget(colour_button)

        width_row = Adw.SpinRow.new_with_range(MIN_WIDTH, MAX_WIDTH, 1)
        width_row.set_title("Width (px)")
        width_row.set_value(pen.width)
        width_row.connect("notify::value", lambda row, _: self._save("width", int(row.get_value())))

        type_row = Adw.ComboRow(title="Tool", model=Gtk.StringList.new(_TYPE_LABELS))
        type_row.set_selected(PAINT_TYPES.index(pen.type))
        type_row.connect("notify::selected", lambda row, _: self._save("type", PAINT_TYPES[row.get_selected()]))

        arrow_row = Adw.SwitchRow(title="Arrow at the stroke's end", active=pen.arrow)
        arrow_row.connect("notify::active", lambda row, _: self._save("arrow", row.get_active()))

        draw_row = Adw.SwitchRow(
            title="Start drawing", subtitle="Switch Gromit to Draw mode when pressed", active=pen.draw
        )
        draw_row.connect("notify::active", lambda row, _: self._save("draw", row.get_active()))

        return [label_row, colour_row, width_row, type_row, arrow_row, draw_row]

    def _save(self, key: str, value) -> None:
        settings = self.get_settings() or {}
        settings[key] = value
        self.set_settings(settings)
        self._paint(force=True)


def _rgba_hex(rgba) -> str:
    def byte(channel: float) -> int:
        return max(0, min(255, round(channel * 255)))

    return to_hex((byte(rgba.red), byte(rgba.green), byte(rgba.blue)))
