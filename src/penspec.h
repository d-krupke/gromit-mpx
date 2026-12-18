/*
 * Gromit-MPX -- a program for painting on the screen
 *
 * Copyright (C) 2026 Dominik Krupke
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the Free Software
 * Foundation, Inc., 59 Temple Place - Suite 330, Boston, MA 02111-1307, USA.
 *
 */

/*
 * Parsing of pen specs sent by `gromit-mpx --pen SPEC` to a running instance.
 *
 * Added 2026-12 so external controllers (a Stream Deck via StreamController)
 * can switch the main tool between predefined pens. A spec is a
 * whitespace-separated list of key=value pairs, every key optional but at
 * least one required:
 *
 *   color=#e01b24   anything gdk_rgba_parse() accepts (no spaces)
 *   width=8         stroke width in pixels, 1..500
 *   type=pen        pen|line|rect|circle|smooth|orthogonal|eraser|recolor
 *   arrow=on        on|off (also 1/0, true/false, yes/no): arrow at line end
 *   draw=on         after applying, enter Draw mode (hide panel, grab input)
 *
 * Pure parsing; applying the spec lives in callbacks.c. Unit-tested in
 * test/test_penspec.c.
 */

#ifndef GROMIT_MPX_PENSPEC_H
#define GROMIT_MPX_PENSPEC_H

#include "main.h"

#define PEN_SPEC_MAX_WIDTH 500

typedef struct
{
  gboolean        has_color;
  GdkRGBA         color;
  gboolean        has_width;
  guint           width;
  gboolean        has_type;
  GromitPaintType type;
  gboolean        has_arrow;
  gboolean        arrow;
  gboolean        draw;
} PenSpec;

/* Parse text into *spec. On failure returns FALSE and, if error is not
   NULL, sets *error to a newly allocated message naming the bad token. */
gboolean pen_spec_parse (const gchar *text, PenSpec *spec, gchar **error);

#endif
