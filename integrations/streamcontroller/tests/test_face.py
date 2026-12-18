# SPDX-License-Identifier: GPL-3.0-or-later
# test_face.py — key faces drawn by com_dkrupke_GromitMPX/_face.py.
#
# Why: the face is the only feedback a pen key gives, so it must show the pen's own colour
# for every tool type, stay visible for dark pens on the dark key, and mark the active pen.

import pytest

from com_dkrupke_GromitMPX._face import SIZE, background_for, command_face, label_colour, pen_background, pen_face
from com_dkrupke_GromitMPX._logic import COMMANDS, PAINT_TYPES, Pen


def colours(img) -> set:
    return {c for _, c in img.getcolors(maxcolors=SIZE * SIZE)}


@pytest.mark.parametrize("kind", [t for t in PAINT_TYPES if t != "eraser"])
def test_every_drawing_type_shows_the_pen_colour(kind):
    img = pen_face(Pen(color="#3584e4", type=kind), active=False)
    assert img.size == (SIZE, SIZE)
    assert (0x35, 0x84, 0xE4, 255) in colours(img)


def test_eraser_face_renders():
    img = pen_face(Pen(type="eraser"), active=False)
    assert len(colours(img)) > 1


def test_dark_pens_get_a_light_background():
    """A black pen on the near-black default key would be invisible."""
    assert sum(background_for((0, 0, 0))[:3]) > sum(background_for((255, 255, 0))[:3])
    assert background_for((0, 0, 128)) == background_for((0, 0, 0))  # navy


def test_labels_turn_dark_on_the_light_key():
    assert label_colour(Pen(color="#000000")) is not None
    assert label_colour(Pen(color="#ffffff")) is None


def test_eraser_key_ignores_the_pen_colour():
    assert pen_background(Pen(type="eraser", color="#000000")) == pen_background(Pen(color="#ffffff"))


def test_saturated_reds_and_blues_keep_the_dark_key():
    """They read well on dark; a light key for them looked like a selection highlight."""
    for rgb in ((0xE0, 0x1B, 0x24), (0x1C, 0x71, 0xD8), (0xC0, 0x1C, 0x28)):
        assert background_for(rgb) == background_for((255, 255, 255))


def test_active_pen_is_marked_at_the_border():
    pen = Pen(color="#ffffff")
    corner = (SIZE // 2, 2)  # top edge, centre: inside the ring, far from the stroke
    assert pen_face(pen, active=True).getpixel(corner) != pen_face(pen, active=False).getpixel(corner)


def test_wide_and_thin_pens_differ():
    """The stroke width is visible on the key (within the key-size clamp)."""
    thin = pen_face(Pen(width=1, type="line"), active=False)
    wide = pen_face(Pen(width=20, type="line"), active=False)
    stroke = (0xE0, 0x1B, 0x24, 255)

    def count(img):
        return sum(n for n, c in img.getcolors(maxcolors=SIZE * SIZE) if c == stroke)

    assert count(wide) > 3 * count(thin)


@pytest.mark.parametrize("command", list(COMMANDS))
def test_every_command_has_a_glyph(command):
    img = command_face(command)
    assert img.size == (SIZE, SIZE)
    assert len(colours(img)) > 1
