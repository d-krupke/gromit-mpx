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
 * Bounding box of a Line/Rect/Circle preview. Added 2026-12 so the live
 * preview of these tools restores and repaints only the area the previous
 * preview covered, instead of copying and repainting the whole screen on
 * every pen motion (which lagged badly on large multi-monitor setups).
 * Pure geometry, unit-tested in test/test_shapebounds.c.
 */

#ifndef GROMIT_MPX_SHAPEBOUNDS_H
#define GROMIT_MPX_SHAPEBOUNDS_H

#include <gdk/gdk.h>

/*
 * Line and Rect span (x0,y0)-(x1,y1); a circle is centred on (x0,y0) and
 * passes through (x1,y1). line_width is the stroke width, arrow_width the
 * width passed to draw_arrow() (0: no arrows), label_size the font size of
 * the length label (0: no label).
 */
GdkRectangle shape_preview_bounds (gboolean circle,
                                   gdouble x0, gdouble y0,
                                   gdouble x1, gdouble y1,
                                   gdouble line_width,
                                   gdouble arrow_width,
                                   gdouble label_size);

#endif
