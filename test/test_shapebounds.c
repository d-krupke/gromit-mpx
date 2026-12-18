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
 * Tests for shape_preview_bounds() (src/shapebounds.c). Added 2026-12.
 * The rectangle must contain everything a Line/Rect/Circle preview paints,
 * because only that area is restored before the next preview is drawn:
 * too small leaves stale pixels on screen.
 */

#include "../src/shapebounds.h"

static gboolean contains (GdkRectangle r, gdouble x, gdouble y)
{
  return x >= r.x && y >= r.y && x <= r.x + r.width && y <= r.y + r.height;
}

/* A line's box covers both end points plus half the line width. */
static void test_line_padded_by_half_width (void)
{
  GdkRectangle r = shape_preview_bounds (FALSE, 100, 200, 50, 260, 20, 0, 0);
  g_assert_true (contains (r, 50 - 10, 200 - 10));
  g_assert_true (contains (r, 100 + 10, 260 + 10));
  /* but not wildly larger: the point is to avoid full-screen repaints */
  g_assert_cmpint (r.width, <=, 50 + 20 + 8);
  g_assert_cmpint (r.height, <=, 60 + 20 + 8);
}

/* A circle is centred on the first point and passes through the second. */
static void test_circle_uses_radius (void)
{
  GdkRectangle r = shape_preview_bounds (TRUE, 500, 500, 530, 540, 4, 0, 0);
  /* radius 50 */
  g_assert_true (contains (r, 500 - 52, 500 - 52));
  g_assert_true (contains (r, 500 + 52, 500 + 52));
  g_assert_false (contains (r, 500 - 70, 500));
}

/* Arrow heads reach 2 * arrow_width around an end point (see draw_arrow). */
static void test_arrow_head_included (void)
{
  GdkRectangle r = shape_preview_bounds (FALSE, 100, 100, 300, 100, 2, 30, 0);
  g_assert_true (contains (r, 300 + 60, 100 + 60));
  g_assert_true (contains (r, 100 - 60, 100 - 60));
}

/* The length label is centred on the midpoint; a flat line still needs
   room above and below for it. */
static void test_length_label_included (void)
{
  GdkRectangle r = shape_preview_bounds (FALSE, 100, 100, 400, 100, 2, 0, 20);
  g_assert_true (contains (r, 250, 100 - 40));
  g_assert_true (contains (r, 250, 100 + 40));
}

/* A zero-length shape (the dot at pen-down) still has a non-empty box. */
static void test_degenerate_shape (void)
{
  GdkRectangle r = shape_preview_bounds (FALSE, 10, 10, 10, 10, 8, 0, 0);
  g_assert_true (contains (r, 6, 6));
  g_assert_true (contains (r, 14, 14));
}

int main (int argc, char **argv)
{
  g_test_init (&argc, &argv, NULL);
  g_test_add_func ("/shapebounds/line", test_line_padded_by_half_width);
  g_test_add_func ("/shapebounds/circle", test_circle_uses_radius);
  g_test_add_func ("/shapebounds/arrow", test_arrow_head_included);
  g_test_add_func ("/shapebounds/label", test_length_label_included);
  g_test_add_func ("/shapebounds/degenerate", test_degenerate_shape);
  return g_test_run ();
}
