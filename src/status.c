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
 * State report for `gromit-mpx --status` (see status.h). Added 2026-12.
 */

#include "status.h"

GromitStatusMode gromit_status_mode (gboolean editing, gboolean drawing)
{
  if (editing)
    return GROMIT_STATUS_EDIT;
  return drawing ? GROMIT_STATUS_DRAW : GROMIT_STATUS_OFF;
}

gchar *gromit_status_format (GromitStatusMode mode, gboolean visible)
{
  static const gchar *names[] = {
    [GROMIT_STATUS_OFF] = "off",
    [GROMIT_STATUS_DRAW] = "draw",
    [GROMIT_STATUS_EDIT] = "edit",
  };
  return g_strdup_printf ("mode=%s visible=%s", names[mode], visible ? "yes" : "no");
}
