#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# generate_icons.py — regenerate assets/thumbnail.png (the plugin's store/list thumbnail).
#
# Key faces are drawn at runtime by _face.py; only the thumbnail is a file, because the
# manifest needs a path. It reuses the pen face so the two never drift apart.
#
# Usage (from integrations/streamcontroller): uv run python com_dkrupke_GromitMPX/assets/generate_icons.py

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from PIL import Image

from com_dkrupke_GromitMPX._face import SIZE, pen_background, pen_face
from com_dkrupke_GromitMPX._logic import Pen


def main() -> None:
    pen = Pen(color="#e01b24", width=10, arrow=True)
    img = Image.new("RGBA", (SIZE, SIZE), pen_background(pen))
    img.alpha_composite(pen_face(pen, active=False))
    img.save(os.path.join(HERE, "thumbnail.png"))
    print(f"Wrote {HERE}/thumbnail.png")


if __name__ == "__main__":
    main()
