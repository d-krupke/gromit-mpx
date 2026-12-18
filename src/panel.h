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
 * Floating control panel for changing tools interactively.
 *
 * Added 2026-12 so colours, sizes and tool types can be changed with a pen
 * or mouse instead of predefining every variant in gromit-mpx.cfg. The
 * panel edits one configured tool ("slot", e.g. Main or Button3) at a time
 * via tooledit.h and also offers undo/redo/clear and overlay opacity.
 *
 * The panel is only shown in its own "Edit" mode, with drawing off; it is
 * hidden as soon as drawing starts (see panel_mode.c for the three modes).
 *
 * Window model: the panel is an override-redirect popup like the drawing
 * overlay itself, so it can be stacked above the overlay (panel_raise()).
 * Avoid widgets that open separate windows or menus (combo boxes, dialogs):
 * those can end up below the overlay.
 */

#ifndef GROMIT_MPX_PANEL_H
#define GROMIT_MPX_PANEL_H

#include "main.h"

typedef struct _GromitPanel GromitPanel;

/* Build the panel, hidden (mode Off or Draw). */
void panel_init (GromitData *data);

/* Edit mode: stop drawing and show the panel. */
void     panel_edit (GromitData *data);
/* Hide the panel; start drawing if draw is TRUE. */
void     panel_leave_edit (GromitData *data, gboolean draw);
/* Edit <-> Draw, for the tray menu and `gromit-mpx --edit`. */
void     panel_toggle_edit (GromitData *data);
gboolean panel_is_editing (GromitData *data);

/* Keep the panel above the overlay; call after raising the overlay. */
void panel_raise (GromitData *data);

/* Drawing was switched on/off; the panel hides when drawing starts. */
void panel_set_active (GromitData *data, gboolean active);

/* PANELBUTTON pressed while drawing opens Edit mode at the pointer.
   Call for every event before GTK sees it; TRUE means consumed. */
gboolean panel_filter_event (GromitData *data, GdkEvent *event);

/* Re-read tool slots and the edited tool, e.g. after a config reload or
   when a tool was changed elsewhere (tray menu). */
void panel_refresh (GromitData *data);

#endif
