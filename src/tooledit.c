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
 * Runtime editing of configured tools (see tooledit.h).
 * Added 2026-12 for the control panel.
 */

#include <string.h>
#include "tooledit.h"

typedef struct
{
  gboolean        has_color;
  GdkRGBA         color;
  gboolean        has_width;
  guint           width;
  gboolean        has_type;
  GromitPaintType type;
  gboolean        has_arrow;
  gboolean        arrow;
} ToolOverride;

static const ToolSwatch palette[] = {
  { N_("Red"),    "#e01b24" },
  { N_("Orange"), "#ff7800" },
  { N_("Yellow"), "#f6d32d" },
  { N_("Green"),  "#33d17a" },
  { N_("Blue"),   "#3584e4" },
  { N_("Purple"), "#9141ac" },
  { N_("Pink"),   "#ff4fc4" },
  { N_("White"),  "#ffffff" },
  { N_("Black"),  "#000000" },
};

const ToolSwatch *tool_palette (guint *n_swatches)
{
  *n_swatches = G_N_ELEMENTS (palette);
  return palette;
}


GromitPaintContext *tool_edit_lookup (GromitData *data, const gchar *key)
{
  GromitPaintContext *context = g_hash_table_lookup (data->tool_config, key);
  if (!context && strcmp (key, TOOL_EDIT_MAIN_KEY) == 0)
    context = data->default_pen;
  return context;
}


static ToolOverride *get_override (GromitData *data, const gchar *key)
{
  if (!data->tool_overrides)
    data->tool_overrides = g_hash_table_new_full (g_str_hash, g_str_equal,
                                                  g_free, g_free);
  ToolOverride *o = g_hash_table_lookup (data->tool_overrides, key);
  if (!o)
    {
      o = g_new0 (ToolOverride, 1);
      g_hash_table_insert (data->tool_overrides, g_strdup (key), o);
    }
  return o;
}


/* --- applying to a context ------------------------------------------- */

static void apply_color (GromitPaintContext *context, const GdkRGBA *color)
{
  /* paint_color may be shared (data->red, or a template tool's colour),
     so give the context its own copy before modifying it. */
  if (!context->paint_color_owned)
    {
      context->paint_color = g_new (GdkRGBA, 1);
      context->paint_color_owned = TRUE;
    }
  *context->paint_color = *color;
  gdk_cairo_set_source_rgba (context->paint_ctx, context->paint_color);
}

static void apply_width (GromitPaintContext *context, guint width)
{
  context->width = MAX (width, 1u);
  if (context->minwidth > context->width)
    context->minwidth = context->width;
  cairo_set_line_width (context->paint_ctx, context->width);
}

static void apply_type (GromitPaintContext *context, GromitPaintType type)
{
  context->type = type;
  if (type == GROMIT_ERASER)
    cairo_set_operator (context->paint_ctx, CAIRO_OPERATOR_CLEAR);
  else if (type == GROMIT_RECOLOR)
    cairo_set_operator (context->paint_ctx, CAIRO_OPERATOR_ATOP);
  else
    cairo_set_operator (context->paint_ctx, CAIRO_OPERATOR_OVER);
}

static void apply_arrow (GromitPaintContext *context, gboolean arrow)
{
  if (arrow && context->arrowsize <= 0)
    context->arrowsize = 1;
  else if (!arrow)
    context->arrowsize = 0;
}

static void apply_override (GromitPaintContext *context, const ToolOverride *o)
{
  if (o->has_color)
    apply_color (context, &o->color);
  if (o->has_width)
    apply_width (context, o->width);
  if (o->has_type)
    apply_type (context, o->type);
  if (o->has_arrow)
    apply_arrow (context, o->arrow);
}


/* --- public setters ---------------------------------------------------- */

void tool_edit_set_color (GromitData *data, const gchar *key, const GdkRGBA *color)
{
  ToolOverride *o = get_override (data, key);
  o->has_color = TRUE;
  o->color = *color;
  GromitPaintContext *context = tool_edit_lookup (data, key);
  if (context)
    apply_color (context, color);
}

void tool_edit_set_width (GromitData *data, const gchar *key, guint width)
{
  ToolOverride *o = get_override (data, key);
  o->has_width = TRUE;
  o->width = width;
  GromitPaintContext *context = tool_edit_lookup (data, key);
  if (context)
    apply_width (context, width);
}

void tool_edit_set_type (GromitData *data, const gchar *key, GromitPaintType type)
{
  ToolOverride *o = get_override (data, key);
  o->has_type = TRUE;
  o->type = type;
  GromitPaintContext *context = tool_edit_lookup (data, key);
  if (context)
    apply_type (context, type);
}

void tool_edit_set_arrow (GromitData *data, const gchar *key, gboolean arrow)
{
  ToolOverride *o = get_override (data, key);
  o->has_arrow = TRUE;
  o->arrow = arrow;
  GromitPaintContext *context = tool_edit_lookup (data, key);
  if (context)
    apply_arrow (context, arrow);
}

void tool_edit_reapply (GromitData *data)
{
  if (!data->tool_overrides)
    return;

  GHashTableIter it;
  gpointer key, value;
  guint applied = 0;
  g_hash_table_iter_init (&it, data->tool_overrides);
  while (g_hash_table_iter_next (&it, &key, &value))
    {
      GromitPaintContext *context = tool_edit_lookup (data, key);
      if (context)
        {
          apply_override (context, value);
          applied++;
        }
    }

  if (data->debug)
    g_printerr ("DEBUG: re-applied %u of %u tool edits\n", applied,
                g_hash_table_size (data->tool_overrides));
}
