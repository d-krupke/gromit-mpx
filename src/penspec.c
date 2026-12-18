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
 * Pen spec parsing for `gromit-mpx --pen SPEC` (see penspec.h).
 * Added 2026-12 for the StreamController plugin.
 */

#include <string.h>
#include "penspec.h"

static const struct
{
  const gchar     *name;
  GromitPaintType  type;
} type_names[] = {
  { "pen", GROMIT_PEN },       { "line", GROMIT_LINE },
  { "rect", GROMIT_RECT },     { "circle", GROMIT_CIRCLE },
  { "smooth", GROMIT_SMOOTH }, { "orthogonal", GROMIT_ORTHOGONAL },
  { "eraser", GROMIT_ERASER }, { "recolor", GROMIT_RECOLOR },
};

static gboolean parse_bool (const gchar *value, gboolean *out)
{
  static const gchar *yes[] = { "on", "1", "true", "yes" };
  static const gchar *no[] = { "off", "0", "false", "no" };
  for (guint i = 0; i < G_N_ELEMENTS (yes); i++)
    {
      if (g_ascii_strcasecmp (value, yes[i]) == 0)
        return (*out = TRUE), TRUE;
      if (g_ascii_strcasecmp (value, no[i]) == 0)
        return (*out = FALSE), TRUE;
    }
  return FALSE;
}

static gboolean parse_width (const gchar *value, guint *out)
{
  guint64 width;
  if (!g_ascii_string_to_unsigned (value, 10, 1, PEN_SPEC_MAX_WIDTH, &width, NULL))
    return FALSE;
  *out = (guint) width;
  return TRUE;
}

static gboolean parse_type (const gchar *value, GromitPaintType *out)
{
  for (guint i = 0; i < G_N_ELEMENTS (type_names); i++)
    if (g_ascii_strcasecmp (value, type_names[i].name) == 0)
      return (*out = type_names[i].type), TRUE;
  return FALSE;
}

/* Apply one key=value token; FALSE if the key is unknown or the value bad. */
static gboolean parse_pair (const gchar *key, const gchar *value, PenSpec *spec)
{
  if (strcmp (key, "color") == 0)
    return spec->has_color = gdk_rgba_parse (&spec->color, value);
  if (strcmp (key, "width") == 0)
    return spec->has_width = parse_width (value, &spec->width);
  if (strcmp (key, "type") == 0)
    return spec->has_type = parse_type (value, &spec->type);
  if (strcmp (key, "arrow") == 0)
    return spec->has_arrow = parse_bool (value, &spec->arrow);
  if (strcmp (key, "draw") == 0)
    return parse_bool (value, &spec->draw);
  return FALSE;
}

gboolean pen_spec_parse (const gchar *text, PenSpec *spec, gchar **error)
{
  memset (spec, 0, sizeof *spec);
  gchar **tokens = g_strsplit_set (text ? text : "", " \t\n", -1);
  guint n_pairs = 0;
  gboolean ok = TRUE;

  for (gchar **t = tokens; ok && *t; t++)
    {
      if (**t == '\0')
        continue;
      gchar *eq = strchr (*t, '=');
      if (eq && eq != *t && eq[1] != '\0')
        {
          *eq = '\0';
          ok = parse_pair (*t, eq + 1, spec);
          *eq = '=';
        }
      else
        ok = FALSE;
      if (!ok && error)
        *error = g_strdup_printf ("invalid pen spec item \"%s\"", *t);
      n_pairs++;
    }

  if (ok && n_pairs == 0)
    {
      ok = FALSE;
      if (error)
        *error = g_strdup ("empty pen spec");
    }
  g_strfreev (tokens);
  return ok;
}
