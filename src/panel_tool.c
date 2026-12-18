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
 * Control panel, tool-editor section: preview, colour, size, shape.
 *
 * Split off panel.c (2026-12) to keep files small. Edits always go to the
 * slot selected in the panel (p->slot_key) through tooledit.h;
 * panel_tool_sync() pulls the selected tool's state back into the widgets.
 */

#include "panel_private.h"
#include "tooledit.h"

#define SWATCH_SIZE 28
#define PREVIEW_HEIGHT 44
#define MAX_TOOL_WIDTH 100

static const struct
{
  GromitPaintType type;
  const gchar    *label;
} tool_types[] = {
  { GROMIT_PEN,        N_("Pen") },
  { GROMIT_LINE,       N_("Line") },
  { GROMIT_RECT,       N_("Rect") },
  { GROMIT_CIRCLE,     N_("Circle") },
  { GROMIT_SMOOTH,     N_("Smooth") },
  { GROMIT_ORTHOGONAL, N_("Ortho") },
  { GROMIT_ERASER,     N_("Eraser") },
  { GROMIT_RECOLOR,    N_("Recolor") },
};

G_STATIC_ASSERT (G_N_ELEMENTS (tool_types) == PANEL_N_TOOL_TYPES);

static GromitPaintContext *current_context (GromitPanel *p)
{
  return p->slot_key ? tool_edit_lookup (p->data, p->slot_key) : NULL;
}

void panel_tool_sync (GromitPanel *p)
{
  GromitPaintContext *context = current_context (p);
  gtk_widget_set_sensitive (p->width_scale, context != NULL);
  if (!context)
    return;

  p->syncing = TRUE;
  gtk_range_set_value (GTK_RANGE (p->width_scale), context->width);
  for (guint i = 0; i < G_N_ELEMENTS (tool_types); i++)
    if (tool_types[i].type == context->type)
      gtk_toggle_button_set_active (GTK_TOGGLE_BUTTON (p->type_buttons[i]), TRUE);
  gtk_toggle_button_set_active (GTK_TOGGLE_BUTTON (p->arrow_toggle),
                                context->arrowsize > 0);
  if (context->paint_color)
    gtk_color_chooser_set_rgba (GTK_COLOR_CHOOSER (p->chooser), context->paint_color);
  p->syncing = FALSE;

  gtk_widget_queue_draw (p->preview);
}


/* --- drawing ------------------------------------------------------------ */

static gboolean on_swatch_draw (GtkWidget *w, cairo_t *cr, gpointer user_data)
{
  const GdkRGBA *color = user_data;
  gint width = gtk_widget_get_allocated_width (w);
  gint height = gtk_widget_get_allocated_height (w);

  cairo_rectangle (cr, 0.5, 0.5, width - 1, height - 1);
  gdk_cairo_set_source_rgba (cr, color);
  cairo_fill_preserve (cr);
  cairo_set_source_rgba (cr, 0.5, 0.5, 0.5, 0.8);
  cairo_set_line_width (cr, 1);
  cairo_stroke (cr);
  return FALSE;
}

/* A stroke in the current colour/size, so the effect of edits is visible. */
static gboolean on_preview_draw (GtkWidget *w, cairo_t *cr, gpointer user_data)
{
  GromitPanel *p = user_data;
  GromitPaintContext *context = current_context (p);
  gint width = gtk_widget_get_allocated_width (w);
  gint height = gtk_widget_get_allocated_height (w);

  /* checkerboard, so white and translucent colours stay visible */
  for (gint y = 0; y < height; y += 8)
    for (gint x = 0; x < width; x += 8)
      {
        gdouble shade = (x / 8 + y / 8) % 2 ? 0.75 : 0.9;
        cairo_set_source_rgb (cr, shade, shade, shade);
        cairo_rectangle (cr, x, y, 8, 8);
        cairo_fill (cr);
      }

  if (!context)
    return FALSE;

  gdouble line = MIN ((gdouble) context->width, height - 6.0);
  cairo_set_line_width (cr, MAX (line, 1));
  cairo_set_line_cap (cr, CAIRO_LINE_CAP_ROUND);
  if (context->type == GROMIT_ERASER)
    cairo_set_source_rgba (cr, 1, 1, 1, 1);
  else if (context->paint_color)
    gdk_cairo_set_source_rgba (cr, context->paint_color);
  gdouble margin = line / 2 + 6;
  cairo_move_to (cr, margin, height / 2.0);
  cairo_curve_to (cr, width / 3.0, 0, 2 * width / 3.0, height,
                  width - margin, height / 2.0);
  cairo_stroke (cr);
  return FALSE;
}


/* --- edit handlers ------------------------------------------------------ */

static void apply_color (GromitPanel *p, const GdkRGBA *color)
{
  if (!p->slot_key)
    return;
  tool_edit_set_color (p->data, p->slot_key, color);
  panel_tool_sync (p);
}

static void on_swatch_clicked (GtkButton *button, gpointer user_data)
{
  GromitPanel *p = user_data;
  apply_color (p, g_object_get_data (G_OBJECT (button), "rgba"));
}

static void on_chooser_rgba (GObject *chooser, GParamSpec *pspec, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (p->syncing)
    return;
  GdkRGBA color;
  gtk_color_chooser_get_rgba (GTK_COLOR_CHOOSER (chooser), &color);
  apply_color (p, &color);
}

static void on_custom_toggled (GtkToggleButton *toggle, gpointer user_data)
{
  GromitPanel *p = user_data;
  gboolean open = gtk_toggle_button_get_active (toggle);
  gtk_revealer_set_reveal_child (GTK_REVEALER (p->custom_revealer), open);
  if (!open) /* popups do not shrink by themselves */
    gtk_window_resize (GTK_WINDOW (p->win), 1, 1);
}

static void on_width_changed (GtkRange *range, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (p->syncing || !p->slot_key)
    return;
  tool_edit_set_width (p->data, p->slot_key, (guint) gtk_range_get_value (range));
  gtk_widget_queue_draw (p->preview);
}

static void on_type_toggled (GtkToggleButton *button, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (p->syncing || !p->slot_key || !gtk_toggle_button_get_active (button))
    return;
  guint i = GPOINTER_TO_UINT (g_object_get_data (G_OBJECT (button), "index"));
  tool_edit_set_type (p->data, p->slot_key, tool_types[i].type);
  gtk_widget_queue_draw (p->preview);
}

static void on_arrow_toggled (GtkToggleButton *button, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (p->syncing || !p->slot_key)
    return;
  tool_edit_set_arrow (p->data, p->slot_key, gtk_toggle_button_get_active (button));
}


/* --- construction ------------------------------------------------------- */

static GtkWidget *build_swatches (GromitPanel *p)
{
  guint n;
  const ToolSwatch *swatches = tool_palette (&n);
  GtkWidget *grid = gtk_grid_new ();
  gtk_grid_set_column_spacing (GTK_GRID (grid), 4);
  gtk_grid_set_row_spacing (GTK_GRID (grid), 4);

  for (guint i = 0; i < n; i++)
    {
      GdkRGBA *color = g_new (GdkRGBA, 1);
      gdk_rgba_parse (color, swatches[i].spec);

      GtkWidget *button = gtk_button_new ();
      gtk_style_context_add_class (gtk_widget_get_style_context (button), "gromit-swatch");
      gtk_widget_set_tooltip_text (button, _(swatches[i].name));
      g_object_set_data_full (G_OBJECT (button), "rgba", color, g_free);

      GtkWidget *area = gtk_drawing_area_new ();
      gtk_widget_set_size_request (area, SWATCH_SIZE, SWATCH_SIZE);
      g_signal_connect (area, "draw", G_CALLBACK (on_swatch_draw), color);
      gtk_container_add (GTK_CONTAINER (button), area);
      g_signal_connect (button, "clicked", G_CALLBACK (on_swatch_clicked), p);

      gtk_grid_attach (GTK_GRID (grid), button, i % 5, i / 5, 1, 1);
    }

  p->custom_toggle = gtk_toggle_button_new_with_label ("…");
  gtk_widget_set_tooltip_text (p->custom_toggle, _("Custom colour (with transparency)"));
  g_signal_connect (p->custom_toggle, "toggled", G_CALLBACK (on_custom_toggled), p);
  gtk_grid_attach (GTK_GRID (grid), p->custom_toggle, n % 5, n / 5, 1, 1);
  return grid;
}

static GtkWidget *build_types (GromitPanel *p)
{
  GtkWidget *grid = gtk_grid_new ();
  gtk_grid_set_column_homogeneous (GTK_GRID (grid), TRUE);
  gtk_grid_set_column_spacing (GTK_GRID (grid), 2);
  gtk_grid_set_row_spacing (GTK_GRID (grid), 2);

  GtkWidget *group = NULL;
  for (guint i = 0; i < G_N_ELEMENTS (tool_types); i++)
    {
      GtkWidget *b = gtk_radio_button_new_with_label_from_widget (
        group ? GTK_RADIO_BUTTON (group) : NULL, _(tool_types[i].label));
      gtk_toggle_button_set_mode (GTK_TOGGLE_BUTTON (b), FALSE);
      g_object_set_data (G_OBJECT (b), "index", GUINT_TO_POINTER (i));
      g_signal_connect (b, "toggled", G_CALLBACK (on_type_toggled), p);
      gtk_grid_attach (GTK_GRID (grid), b, i % 4, i / 4, 1, 1);
      p->type_buttons[i] = b;
      group = b;
    }
  return grid;
}

GtkWidget *panel_tool_editor_new (GromitPanel *p)
{
  GtkWidget *box = gtk_box_new (GTK_ORIENTATION_VERTICAL, 6);

  p->preview = gtk_drawing_area_new ();
  gtk_widget_set_size_request (p->preview, -1, PREVIEW_HEIGHT);
  g_signal_connect (p->preview, "draw", G_CALLBACK (on_preview_draw), p);
  gtk_box_pack_start (GTK_BOX (box), p->preview, FALSE, FALSE, 0);

  gtk_box_pack_start (GTK_BOX (box), panel_section_label (_("Colour")), FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (box), build_swatches (p), FALSE, FALSE, 0);

  p->chooser = gtk_color_chooser_widget_new ();
  g_object_set (p->chooser, "show-editor", TRUE, "use-alpha", TRUE, NULL);
  g_signal_connect (p->chooser, "notify::rgba", G_CALLBACK (on_chooser_rgba), p);
  p->custom_revealer = gtk_revealer_new ();
  gtk_container_add (GTK_CONTAINER (p->custom_revealer), p->chooser);
  gtk_box_pack_start (GTK_BOX (box), p->custom_revealer, FALSE, FALSE, 0);

  gtk_box_pack_start (GTK_BOX (box), panel_section_label (_("Size")), FALSE, FALSE, 0);
  p->width_scale = gtk_scale_new_with_range (GTK_ORIENTATION_HORIZONTAL, 1, MAX_TOOL_WIDTH, 1);
  gtk_scale_set_digits (GTK_SCALE (p->width_scale), 0);
  gtk_scale_set_value_pos (GTK_SCALE (p->width_scale), GTK_POS_RIGHT);
  g_signal_connect (p->width_scale, "value-changed", G_CALLBACK (on_width_changed), p);
  gtk_box_pack_start (GTK_BOX (box), p->width_scale, FALSE, FALSE, 0);

  gtk_box_pack_start (GTK_BOX (box), panel_section_label (_("Shape")), FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (box), build_types (p), FALSE, FALSE, 0);
  p->arrow_toggle = gtk_check_button_new_with_label (_("Arrow head"));
  g_signal_connect (p->arrow_toggle, "toggled", G_CALLBACK (on_arrow_toggled), p);
  gtk_box_pack_start (GTK_BOX (box), p->arrow_toggle, FALSE, FALSE, 0);

  return box;
}
