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
 * Tool slots: decoding of internal tool-mapping keys (see toolslot.h).
 * Added 2026-12 for the control panel.
 */

#include <string.h>
#include "toolslot.h"

#define TOOL_SLOT_DEFAULT_DEVICE "default"

gchar *tool_slot_key (const gchar *device, guint buttons, guint modifiers)
{
  return g_strdup_printf ("%s|%c%c", device,
                          (gchar) (buttons + 64), (gchar) (modifiers + 48));
}

gboolean tool_slot_parse (const gchar *key, ToolSlot *out)
{
  if (!key)
    return FALSE;

  const gchar *sep = strrchr (key, '|');
  if (!sep || strlen (sep) != 3)
    return FALSE;

  gint buttons = sep[1] - 64;
  gint modifiers = sep[2] - 48;
  if (buttons < 0 || buttons > 31 || modifiers < 0 || modifiers > 7)
    return FALSE;

  out->device = g_strndup (key, sep - key);
  out->buttons = (guint) buttons;
  out->modifiers = (guint) modifiers;
  return TRUE;
}

void tool_slot_clear (ToolSlot *slot)
{
  g_clear_pointer (&slot->device, g_free);
}

gchar *tool_slot_label (const gchar *key)
{
  ToolSlot slot;
  if (!tool_slot_parse (key, &slot))
    return NULL;

  GPtrArray *parts = g_ptr_array_new_with_free_func (g_free);
  for (guint i = 0; i < 5; i++)
    if (slot.buttons & (1u << i))
      g_ptr_array_add (parts, g_strdup_printf ("Button %u", i + 1));
  if (slot.modifiers & TOOL_SLOT_MOD_SHIFT)
    g_ptr_array_add (parts, g_strdup ("Shift"));
  if (slot.modifiers & TOOL_SLOT_MOD_CTRL)
    g_ptr_array_add (parts, g_strdup ("Ctrl"));
  if (slot.modifiers & TOOL_SLOT_MOD_ALT)
    g_ptr_array_add (parts, g_strdup ("Alt"));
  if (parts->len == 0)
    g_ptr_array_add (parts, g_strdup ("Main"));
  g_ptr_array_add (parts, NULL);

  gchar *trigger = g_strjoinv (" + ", (gchar **) parts->pdata);
  gchar *label;
  if (strcmp (slot.device, TOOL_SLOT_DEFAULT_DEVICE) == 0)
    label = trigger;
  else
    {
      label = g_strdup_printf ("%s: %s", slot.device, trigger);
      g_free (trigger);
    }

  g_ptr_array_free (parts, TRUE);
  tool_slot_clear (&slot);
  return label;
}

static gint slot_rank (const ToolSlot *s, gboolean valid)
{
  if (!valid)
    return G_MAXINT;
  gint rank = strcmp (s->device, TOOL_SLOT_DEFAULT_DEVICE) == 0 ? 0 : 1000;
  /* number of required buttons/modifiers: simpler triggers come first */
  return rank + __builtin_popcount (s->buttons) + __builtin_popcount (s->modifiers);
}

gint tool_slot_compare (gconstpointer a, gconstpointer b)
{
  ToolSlot sa = { 0 }, sb = { 0 };
  gboolean va = tool_slot_parse (a, &sa);
  gboolean vb = tool_slot_parse (b, &sb);

  gint result = slot_rank (&sa, va) - slot_rank (&sb, vb);
  if (result == 0 && va && vb)
    {
      /* same complexity: buttons before modifiers, then by value */
      result = (sa.buttons == 0) - (sb.buttons == 0);
      if (result == 0)
        result = (gint) sa.buttons - (gint) sb.buttons;
      if (result == 0)
        result = (gint) sa.modifiers - (gint) sb.modifiers;
      if (result == 0)
        result = strcmp (sa.device, sb.device);
    }
  if (result == 0 && !(va && vb))
    result = g_strcmp0 (a, b);

  tool_slot_clear (&sa);
  tool_slot_clear (&sb);
  return result;
}
