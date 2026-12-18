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

/* See shapebounds.h. Added 2026-12. */

#include <math.h>
#include "shapebounds.h"

GdkRectangle shape_preview_bounds (gboolean circle,
                                   gdouble x0, gdouble y0,
                                   gdouble x1, gdouble y1,
                                   gdouble line_width,
                                   gdouble arrow_width,
                                   gdouble label_size)
{
  gdouble left, top, right, bottom;
  if (circle)
    {
      gdouble radius = hypot (x1 - x0, y1 - y0);
      left = x0 - radius;   right = x0 + radius;
      top = y0 - radius;    bottom = y0 + radius;
    }
  else
    {
      left = MIN (x0, x1);  right = MAX (x0, x1);
      top = MIN (y0, y1);   bottom = MAX (y0, y1);
    }

  /* draw_arrow() paints within 2 * width (+1) of its tip; the length label
     is centred on the midpoint, "99999 px" in bold is under 6 em wide */
  gdouble decoration = MAX (2 * arrow_width + 1, label_size > 0 ? 4 * label_size + 8 : 0);
  gdouble pad = line_width / 2 + decoration + 2; /* +2: antialiasing */

  GdkRectangle r;
  r.x = (gint) floor (left - pad);
  r.y = (gint) floor (top - pad);
  r.width = (gint) ceil (right + pad) - r.x;
  r.height = (gint) ceil (bottom + pad) - r.y;
  return r;
}
