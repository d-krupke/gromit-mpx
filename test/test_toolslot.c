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
 * Unit tests for src/toolslot.c (pure tool-slot key handling).
 *
 * Added together with the control panel (2026-12): the panel lists the
 * configured tool mappings ("slots") and must label and order them in a way
 * that matches how select_tool() resolves them. These tests pin down the key
 * format produced by config.c's parse_name() and the derived labels/order.
 *
 * Run via `ctest --test-dir build` or directly as `build/test_toolslot`.
 */

#include <glib.h>
#include "../src/toolslot.h"

/* Build a key exactly like config.c's parse_name() does. */
static gchar *make_key (const gchar *device, guint buttons, guint modifiers)
{
  return g_strdup_printf ("%s|%c%c", device, buttons + 64, modifiers + 48);
}

/* The key builder in toolslot must produce the same bytes as parse_name(). */
static void test_key_roundtrip (void)
{
  gchar *expected = make_key ("default", 4, 5);
  gchar *key = tool_slot_key ("default", 4, 5);
  g_assert_cmpstr (key, ==, expected);

  ToolSlot slot;
  g_assert_true (tool_slot_parse (key, &slot));
  g_assert_cmpstr (slot.device, ==, "default");
  g_assert_cmpuint (slot.buttons, ==, 4);
  g_assert_cmpuint (slot.modifiers, ==, 5);
  tool_slot_clear (&slot);

  g_free (key);
  g_free (expected);
}

/* Device names may themselves contain '|' -- only the last one separates. */
static void test_parse_device_with_pipe (void)
{
  ToolSlot slot;
  g_assert_true (tool_slot_parse ("odd|name|@0", &slot));
  g_assert_cmpstr (slot.device, ==, "odd|name");
  g_assert_cmpuint (slot.buttons, ==, 0);
  tool_slot_clear (&slot);
}

/* Malformed keys (e.g. from a future format) are rejected, not misread. */
static void test_parse_rejects_garbage (void)
{
  ToolSlot slot;
  g_assert_false (tool_slot_parse ("default", &slot));
  g_assert_false (tool_slot_parse ("default|@", &slot));
  g_assert_false (tool_slot_parse ("default|@0x", &slot));
  g_assert_false (tool_slot_parse (NULL, &slot));
}

/* Labels describe the trigger: no buttons/modifiers is the main tool,
   otherwise buttons and modifiers are listed like in the config file. */
static void test_labels (void)
{
  struct { guint b, m; const gchar *label; } cases[] = {
    { 0, 0, "Main" },
    { 1 << 1, 0, "Button 2" },
    { 1 << 2, 0, "Button 3" },
    { 0, 1, "Shift" },
    { 0, 2, "Ctrl" },
    { 0, 4, "Alt" },
    { 0, 1 | 4, "Shift + Alt" },
    { 1 << 2, 2, "Button 3 + Ctrl" },
  };
  for (guint i = 0; i < G_N_ELEMENTS (cases); i++)
    {
      gchar *key = make_key ("default", cases[i].b, cases[i].m);
      gchar *label = tool_slot_label (key);
      g_assert_cmpstr (label, ==, cases[i].label);
      g_free (label);
      g_free (key);
    }
}

/* Device-specific mappings are prefixed so they can be told apart. */
static void test_label_device_prefix (void)
{
  gchar *key = make_key ("Wacom Pen stylus", 0, 0);
  gchar *label = tool_slot_label (key);
  g_assert_cmpstr (label, ==, "Wacom Pen stylus: Main");
  g_free (label);
  g_free (key);
}

/* The panel lists the main slot first, then simpler before compound
   triggers, and the generic "default" device before specific devices. */
static void test_sort_order (void)
{
  GList *keys = NULL;
  keys = g_list_prepend (keys, make_key ("Wacom", 0, 0));
  keys = g_list_prepend (keys, make_key ("default", 0, 4));
  keys = g_list_prepend (keys, make_key ("default", 1 << 2, 0));
  keys = g_list_prepend (keys, make_key ("default", 0, 1 | 2));
  keys = g_list_prepend (keys, make_key ("default", 0, 0));
  keys = g_list_prepend (keys, make_key ("default", 1 << 1, 0));

  keys = g_list_sort (keys, tool_slot_compare);

  const gchar *expected[] = { "Main", "Button 2", "Button 3", "Alt",
                              "Shift + Ctrl", "Wacom: Main" };
  guint i = 0;
  for (GList *l = keys; l; l = l->next, i++)
    {
      gchar *label = tool_slot_label (l->data);
      g_assert_cmpstr (label, ==, expected[i]);
      g_free (label);
    }
  g_assert_cmpuint (i, ==, G_N_ELEMENTS (expected));
  g_list_free_full (keys, g_free);
}

int main (int argc, char **argv)
{
  g_test_init (&argc, &argv, NULL);
  g_test_add_func ("/toolslot/key-roundtrip", test_key_roundtrip);
  g_test_add_func ("/toolslot/parse-device-with-pipe", test_parse_device_with_pipe);
  g_test_add_func ("/toolslot/parse-rejects-garbage", test_parse_rejects_garbage);
  g_test_add_func ("/toolslot/labels", test_labels);
  g_test_add_func ("/toolslot/label-device-prefix", test_label_device_prefix);
  g_test_add_func ("/toolslot/sort-order", test_sort_order);
  return g_test_run ();
}
