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
 * Tool slots: decoding of Gromit-MPX's internal tool-mapping keys.
 *
 * Added 2026-12 for the control panel. config.c stores each mapping such as
 * `"default"[Button3]` in data->tool_config under a key of the form
 *   <device>|<'@' + button bitmask><'0' + modifier bitmask>
 * (buttons: bit0 = Button1 ... bit4 = Button5; modifiers: bit0 = Shift,
 * bit1 = Ctrl, bit2 = Alt/Meta). This module turns such keys into labels
 * and a stable order for UI purposes. Pure GLib, no GTK: unit-tested in
 * test/test_toolslot.c. Change it together with parse_name() in config.c.
 */

#ifndef GROMIT_MPX_TOOLSLOT_H
#define GROMIT_MPX_TOOLSLOT_H

#include <glib.h>

#define TOOL_SLOT_MOD_SHIFT 1
#define TOOL_SLOT_MOD_CTRL  2
#define TOOL_SLOT_MOD_ALT   4

typedef struct
{
  gchar *device;      /* owned */
  guint  buttons;     /* bitmask, bit0 = Button1 */
  guint  modifiers;   /* bitmask of TOOL_SLOT_MOD_* */
} ToolSlot;

/* Build a key in the format config.c uses. Free with g_free(). */
gchar   *tool_slot_key (const gchar *device, guint buttons, guint modifiers);

/* Decode a key. On success fills *out (release with tool_slot_clear()). */
gboolean tool_slot_parse (const gchar *key, ToolSlot *out);
void     tool_slot_clear (ToolSlot *slot);

/* Human readable label, e.g. "Main", "Button 3 + Ctrl", "Wacom: Alt".
   Returns NULL for malformed keys. Free with g_free(). */
gchar   *tool_slot_label (const gchar *key);

/* GCompareFunc over keys (const gchar*): "default" device first, then
   simpler triggers before compound ones. */
gint     tool_slot_compare (gconstpointer a, gconstpointer b);

#endif
