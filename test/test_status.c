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
 * Unit tests for src/status.c (the `gromit-mpx --status` line).
 *
 * Added 2026-12 with --status. The line is parsed by other programs (the
 * StreamController plugin), so its exact wording is part of the interface.
 */

#include "../src/status.h"

/* An open panel means Edit even if a device is still grabbed. */
static void test_mode_precedence (void)
{
  g_assert_cmpint (gromit_status_mode (FALSE, FALSE), ==, GROMIT_STATUS_OFF);
  g_assert_cmpint (gromit_status_mode (FALSE, TRUE), ==, GROMIT_STATUS_DRAW);
  g_assert_cmpint (gromit_status_mode (TRUE, FALSE), ==, GROMIT_STATUS_EDIT);
  g_assert_cmpint (gromit_status_mode (TRUE, TRUE), ==, GROMIT_STATUS_EDIT);
}

static void test_format (void)
{
  gchar *line = gromit_status_format (GROMIT_STATUS_DRAW, TRUE);
  g_assert_cmpstr (line, ==, "mode=draw visible=yes");
  g_free (line);
  line = gromit_status_format (GROMIT_STATUS_OFF, FALSE);
  g_assert_cmpstr (line, ==, "mode=off visible=no");
  g_free (line);
  line = gromit_status_format (GROMIT_STATUS_EDIT, TRUE);
  g_assert_cmpstr (line, ==, "mode=edit visible=yes");
  g_free (line);
  g_assert_cmpstr (GROMIT_STATUS_STOPPED, ==, "mode=stopped");
}

int main (int argc, char **argv)
{
  g_test_init (&argc, &argv, NULL);
  g_test_add_func ("/status/mode-precedence", test_mode_precedence);
  g_test_add_func ("/status/format", test_format);
  return g_test_run ();
}
