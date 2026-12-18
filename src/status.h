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
 * State report for `gromit-mpx --status`.
 *
 * Added 2026-12 so external controllers (e.g. a Stream Deck) can show
 * whether Gromit-MPX runs and whether it draws, instead of offering blind
 * toggles. The running instance answers with one line of key=value pairs,
 * in the style of `--pen`:
 *
 *   mode=draw visible=yes     drawing (pointer grabbed)
 *   mode=edit visible=yes     control panel open, drawing off
 *   mode=off visible=no       drawing off, normal pointer; strokes hidden
 *   mode=stopped              no instance running (answered by the client)
 *
 * visible=no means there are strokes and they are hidden (`--visibility`); an empty
 * screen counts as visible.
 *
 * Readers should ignore keys they do not know, so more can be added.
 */

#ifndef GROMIT_MPX_STATUS_H
#define GROMIT_MPX_STATUS_H

#include <glib.h>

typedef enum
{
  GROMIT_STATUS_OFF,
  GROMIT_STATUS_DRAW,
  GROMIT_STATUS_EDIT,
} GromitStatusMode;

#define GROMIT_STATUS_STOPPED "mode=stopped"

/* The panel being open wins: drawing is off while it is shown. */
GromitStatusMode gromit_status_mode (gboolean editing, gboolean drawing);

/* The status line, without newline; free with g_free(). */
gchar *gromit_status_format (GromitStatusMode mode, gboolean visible);

#endif
