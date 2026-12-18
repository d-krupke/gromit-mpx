# SPDX-License-Identifier: GPL-3.0-or-later
# _face.py — PIL drawings for the Gromit-MPX key faces.
#
# What / why: a pen key draws a sample of its own pen (colour, roughly its width, and the
# tool's shape: squiggle, line, rectangle, circle, eraser), so the deck reads like a pen
# tray. The face is transparent; `pen_background` gives the key colour behind it. The pen
# currently selected through the deck gets a white ring. Command keys get a
# simple glyph, dimmed while Gromit is not running; `tone_background` colours lit toggles. Drawn at runtime from code, so there is no binary art to keep in step with
# the settings. Created 2026-12-18 with the plugin.
#
# When to change: to restyle the keys. Pure functions of their arguments (testable without
# StreamController); only Pillow is needed, which StreamController ships.

import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageOps

from ._logic import Pen, parse_hex

SIZE = 144  # rendered size; StreamController scales it to the key

_DARK_BG = (28, 29, 33, 255)
_LIGHT_BG = (205, 207, 212, 255)
_RING = (255, 255, 255, 255)
_GLYPH = (238, 240, 244, 255)
_ERASER_BODY = (225, 226, 230, 255)
_ERASER_TIP = (230, 110, 130, 255)

# Shapes live in the middle band so the top (label) and bottom (width) labels stay readable.
_LEFT, _RIGHT, _TOP, _BOTTOM = 28, SIZE - 28, 42, SIZE - 40
_MID_Y = (_TOP + _BOTTOM) // 2


def pen_background(pen: Pen) -> tuple[int, int, int, int]:
    """The key colour behind a pen face (set separately, so an error face can replace it)."""
    if pen.type == "eraser":  # ignores the pen colour
        return _DARK_BG
    return background_for(parse_hex(pen.color) or (255, 255, 255))


def label_colour(pen: Pen) -> list[int] | None:
    """Dark label text on the light key; None keeps StreamController's default (white)."""
    return [30, 30, 34, 255] if pen_background(pen) == _LIGHT_BG else None


def background_for(rgb: tuple[int, int, int]) -> tuple[int, int, int, int]:
    """Dark key, unless the pen itself is too dark to see on it."""
    r, g, b = rgb
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return _LIGHT_BG if luminance < 45 else _DARK_BG


def pen_face(pen: Pen, active: bool) -> Image.Image:
    rgb = parse_hex(pen.color) or (255, 255, 255)
    colour = (*rgb, 255)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    width = max(2, min(28, pen.width))  # true pixels, clamped to fit the key

    if pen.type == "eraser":
        _eraser(d)
    elif pen.type == "line":
        _stroke(d, [(_LEFT + 4, _BOTTOM), (_RIGHT - 4, _TOP)], colour, width, pen.arrow)
    elif pen.type == "rect":
        d.rectangle((_LEFT, _TOP, _RIGHT, _BOTTOM), outline=colour, width=width)
    elif pen.type == "circle":
        r = (_BOTTOM - _TOP) // 2 + 4
        cx = SIZE // 2
        d.ellipse((cx - r, _MID_Y - r, cx + r, _MID_Y + r), outline=colour, width=width)
    elif pen.type == "orthogonal":
        path = [(_LEFT, _BOTTOM - 6), (56, _BOTTOM - 6), (56, _TOP + 6), (88, _TOP + 6), (88, _BOTTOM - 6)]
        _stroke(d, [*path, (_RIGHT, _BOTTOM - 6)], colour, width, pen.arrow)
    else:  # pen, smooth, recolor: a free-hand squiggle
        _stroke(d, _squiggle(), colour, width, pen.arrow)

    if active:
        d.rounded_rectangle((0, 0, SIZE - 1, SIZE - 1), radius=16, outline=_RING, width=7)
    return img


_TONES = {
    "": [0, 0, 0, 0],
    "on": [28, 113, 216, 255],  # a mode that is on (drawing, panel open, drawing hidden)
    "running": [38, 132, 85, 255],  # Gromit runs: the power key quits it
}
_DIM_ALPHA = 0.35


def tone_background(tone: str) -> list[int]:
    return list(_TONES[tone])


def command_face(glyph: str, dim: bool = False) -> Image.Image:
    img = _command_face(glyph).copy()
    if dim:
        img.putalpha(img.getchannel("A").point(lambda a: int(a * _DIM_ALPHA)))
    return img


@lru_cache(maxsize=16)
def _command_face(command: str) -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = SIZE // 2
    if command == "toggle":  # a pencil: "drawing"
        d.line((48, 96, 96, 48), fill=_GLYPH, width=22)
        d.polygon([(40, 104), (34, 110), (50, 106), (38, 92)], fill=_GLYPH)
    elif command == "edit":  # three sliders: "open the control panel"
        for y, knob in ((48, 92), (72, 56), (96, 80)):
            d.line((36, y, SIZE - 36, y), fill=_GLYPH, width=6)
            d.ellipse((knob - 9, y - 9, knob + 9, y + 9), fill=_GLYPH)
    elif command in ("undo", "redo"):
        d.arc((44, 44, 104, 104), start=180, end=90, fill=_GLYPH, width=10)
        d.polygon([(28, 74), (60, 74), (44, 52)], fill=_GLYPH)
        if command == "redo":
            img = ImageOps.mirror(img)
    elif command == "clear":  # trash can
        d.rectangle((48, 56, 96, 108), outline=_GLYPH, width=8)
        d.line((38, 48, 106, 48), fill=_GLYPH, width=8)
        d.rectangle((62, 36, 82, 48), fill=_GLYPH)
    elif command == "start":  # play triangle: "start Gromit"
        d.polygon([(52, 38), (52, 106), (108, 72)], fill=_GLYPH)
    elif command == "quit":  # power symbol: "quit Gromit"
        d.arc((36, 40, 108, 112), start=-50, end=230, fill=_GLYPH, width=10)
        d.line((c, 28, c, 74), fill=_GLYPH, width=10)
    elif command == "mouse":  # a mouse pointer: "the pen clicks, it does not draw"
        d.polygon([(48, 30), (48, 110), (68, 92), (82, 120), (96, 113), (83, 86), (108, 86)], fill=_GLYPH)
    elif command in ("visibility", "hidden"):  # eye; struck through while the drawing is hidden
        d.ellipse((30, 50, SIZE - 30, SIZE - 50), outline=_GLYPH, width=8)
        d.ellipse((c - 14, c - 14, c + 14, c + 14), fill=_GLYPH)
        if command == "hidden":
            d.line((36, 108, 108, 36), fill=_GLYPH, width=10)
    return img


def _squiggle() -> list[tuple[float, float]]:
    n = 40
    amp = (_BOTTOM - _TOP) / 2 - 4
    return [
        (_LEFT + (_RIGHT - _LEFT) * i / n, _MID_Y - amp * math.sin(2 * math.pi * i / n * 1.25)) for i in range(n + 1)
    ]


def _stroke(d: ImageDraw.ImageDraw, points, colour, width: int, arrow: bool) -> None:
    """A polyline with round caps, plus an arrowhead at its end if asked."""
    d.line(points, fill=colour, width=width, joint="curve")
    r = width / 2
    for x, y in (points[0], points[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=colour)
    if arrow:
        (x0, y0), (x1, y1) = points[-2], points[-1]
        angle = math.atan2(y1 - y0, x1 - x0)
        size = max(16.0, 2.5 * width)
        tip = (x1 + math.cos(angle) * size * 0.4, y1 + math.sin(angle) * size * 0.4)
        left = (tip[0] - size * math.cos(angle - 0.5), tip[1] - size * math.sin(angle - 0.5))
        right = (tip[0] - size * math.cos(angle + 0.5), tip[1] - size * math.sin(angle + 0.5))
        d.polygon([tip, left, right], fill=colour)


def _eraser(d: ImageDraw.ImageDraw) -> None:
    body = [(40, 84), (84, 40), (112, 68), (68, 112)]
    d.polygon(body, fill=_ERASER_BODY)
    d.polygon([(40, 84), (58, 66), (86, 94), (68, 112)], fill=_ERASER_TIP)
