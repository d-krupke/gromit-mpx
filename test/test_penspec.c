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
 * Unit tests for src/penspec.c (parsing `gromit-mpx --pen SPEC`).
 *
 * Added 2026-12 with the --pen remote command used by the StreamController
 * plugin. A malformed spec must be rejected as a whole (so a typo on a
 * Stream Deck key never half-applies a pen), and keys left out must stay
 * unset so a preset can change e.g. only the colour.
 */

#include <glib.h>
#include "../src/penspec.h"

/* A full spec sets every field. */
static void test_full_spec (void)
{
  PenSpec s;
  g_assert_true (pen_spec_parse ("color=#ff0000 width=8 type=line arrow=on draw=on", &s, NULL));
  g_assert_true (s.has_color);
  g_assert_cmpfloat (s.color.red, ==, 1.0);
  g_assert_cmpfloat (s.color.green, ==, 0.0);
  g_assert_true (s.has_width);
  g_assert_cmpuint (s.width, ==, 8);
  g_assert_true (s.has_type);
  g_assert_cmpint (s.type, ==, GROMIT_LINE);
  g_assert_true (s.has_arrow);
  g_assert_true (s.arrow);
  g_assert_true (s.draw);
}

/* Keys left out stay unset: only the colour changes. */
static void test_partial_spec (void)
{
  PenSpec s;
  g_assert_true (pen_spec_parse ("  color=blue  ", &s, NULL));
  g_assert_true (s.has_color);
  g_assert_false (s.has_width);
  g_assert_false (s.has_type);
  g_assert_false (s.has_arrow);
  g_assert_false (s.draw);
}

/* Type names and booleans are case-insensitive; every config type parses. */
static void test_type_names (void)
{
  static const struct { const gchar *name; GromitPaintType type; } cases[] = {
    { "pen", GROMIT_PEN }, { "LINE", GROMIT_LINE }, { "Rect", GROMIT_RECT },
    { "circle", GROMIT_CIRCLE }, { "smooth", GROMIT_SMOOTH },
    { "orthogonal", GROMIT_ORTHOGONAL }, { "eraser", GROMIT_ERASER },
    { "recolor", GROMIT_RECOLOR },
  };
  for (guint i = 0; i < G_N_ELEMENTS (cases); i++)
    {
      gchar *text = g_strdup_printf ("type=%s arrow=OFF", cases[i].name);
      PenSpec s;
      g_assert_true (pen_spec_parse (text, &s, NULL));
      g_assert_cmpint (s.type, ==, cases[i].type);
      g_assert_false (s.arrow);
      g_free (text);
    }
}

/* Anything malformed fails with a message naming the offending token. */
static void test_rejects (void)
{
  static const gchar *bad[] = {
    "", "   ", "color", "color=", "color=notacolour", "width=0", "width=501",
    "width=8px", "width=-3", "type=spray", "arrow=maybe", "size=3", "=3",
  };
  for (guint i = 0; i < G_N_ELEMENTS (bad); i++)
    {
      PenSpec s;
      gchar *error = NULL;
      g_assert_false (pen_spec_parse (bad[i], &s, &error));
      g_assert_nonnull (error);
      g_free (error);
    }
}

/* A NULL error pointer is allowed on failure. */
static void test_null_error (void)
{
  PenSpec s;
  g_assert_false (pen_spec_parse ("width=x", &s, NULL));
}

int main (int argc, char **argv)
{
  g_test_init (&argc, &argv, NULL);
  g_test_add_func ("/penspec/full", test_full_spec);
  g_test_add_func ("/penspec/partial", test_partial_spec);
  g_test_add_func ("/penspec/types", test_type_names);
  g_test_add_func ("/penspec/rejects", test_rejects);
  g_test_add_func ("/penspec/null-error", test_null_error);
  return g_test_run ();
}
