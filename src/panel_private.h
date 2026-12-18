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
 * Internal state shared by panel.c (window, slots, actions),
 * panel_mode.c (Off/Edit/Draw) and panel_tool.c (tool editor). Not for use outside the panel. Added 2026-12.
 */

#ifndef GROMIT_MPX_PANEL_PRIVATE_H
#define GROMIT_MPX_PANEL_PRIVATE_H

#include "panel.h"

#define PANEL_N_TOOL_TYPES 8

struct _GromitPanel
{
  GromitData *data;
  GtkWidget  *win;
  GtkWidget  *slot_grid;
  GtkWidget  *preview;
  GtkWidget  *width_scale;
  GtkWidget  *type_buttons[PANEL_N_TOOL_TYPES];
  GtkWidget  *arrow_toggle;
  GtkWidget  *custom_toggle;
  GtkWidget  *custom_revealer;
  GtkWidget  *chooser;
  GtkWidget  *opacity_scale;

  gchar      *slot_key;     /* tool currently edited (tool_config key) */
  gboolean    syncing;      /* suppress handlers while updating widgets */
  gboolean    dragging;
  gdouble     drag_dx, drag_dy;
  guint       save_source;
  GdkDevice  *dismiss_device; /* click that closed the panel, swallowed */
  gboolean    placing;        /* Edit mode, waiting for the pointer position */
  guint       place_timeout;
  GdkEventMask overlay_events; /* overlay event mask to restore after placing */
};

/* panel.c */
GtkWidget *panel_section_label (const gchar *text);

/* panel_mode.c */
void       panel_hide (GromitPanel *p);

/* panel_tool.c */
GtkWidget *panel_tool_editor_new (GromitPanel *p);
void       panel_tool_sync (GromitPanel *p);

#endif
