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
 * Runtime editing of configured tools (colour, size, type, arrow).
 *
 * Added 2026-12 for the control panel and the tray "Colour" menu. Tools are
 * addressed by their tool_config key (see toolslot.h), so editing the
 * "Main" tool leaves e.g. the Button3 eraser alone. Edits are recorded as
 * overrides and re-applied by tool_edit_reapply() whenever the config is
 * re-parsed (which happens on monitor changes and frees all tools).
 * Overrides live for the session only; nothing is written to the .cfg.
 */

#ifndef GROMIT_MPX_TOOLEDIT_H
#define GROMIT_MPX_TOOLEDIT_H

#include "main.h"

/* Key of the tool used without extra buttons/modifiers on any device. */
#define TOOL_EDIT_MAIN_KEY "default|@0"

typedef struct
{
  const gchar *name;   /* translatable label */
  const gchar *spec;   /* gdk_rgba_parse() spec */
} ToolSwatch;

/* Fixed colour palette shared by panel and tray menu. */
const ToolSwatch *tool_palette (guint *n_swatches);

/* The live context for a key, or NULL. TOOL_EDIT_MAIN_KEY falls back to the
   built-in default pen, which is what select_tool() uses when unmapped. */
GromitPaintContext *tool_edit_lookup (GromitData *data, const gchar *key);

void tool_edit_set_color (GromitData *data, const gchar *key, const GdkRGBA *color);
void tool_edit_set_width (GromitData *data, const gchar *key, guint width);
void tool_edit_set_type  (GromitData *data, const gchar *key, GromitPaintType type);
void tool_edit_set_arrow (GromitData *data, const gchar *key, gboolean arrow);

/* Re-apply all recorded edits to freshly parsed tools. */
void tool_edit_reapply (GromitData *data);

#endif
