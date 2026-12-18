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
 * Floating control panel (see panel.h for the design notes).
 * Added 2026-12.
 */

#include <string.h>
#include "panel_private.h"
#include "config.h"
#include "input.h"
#include "toolslot.h"
#include "tooledit.h"

#define SAVE_DELAY_MS 600

static const gchar *panel_css =
  "#gromit-panel { border: 1px solid alpha(currentColor, 0.35); }"
  "#gromit-panel-header { background: alpha(currentColor, 0.08); }"
  ".gromit-swatch { padding: 2px; min-width: 0; min-height: 0; }";


/* --- helpers ------------------------------------------------------------ */

static gboolean save_now (gpointer user_data)
{
  GromitPanel *p = user_data;
  p->save_source = 0;
  write_keyfile (p->data);
  return G_SOURCE_REMOVE;
}

/* Debounced: sliders emit many changes while being dragged. */
static void schedule_save (GromitPanel *p)
{
  if (p->save_source)
    g_source_remove (p->save_source);
  p->save_source = g_timeout_add (SAVE_DELAY_MS, save_now, p);
}

static void on_slot_toggled (GtkToggleButton *button, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (!gtk_toggle_button_get_active (button))
    return;
  g_free (p->slot_key);
  p->slot_key = g_strdup (g_object_get_data (G_OBJECT (button), "key"));
  panel_tool_sync (p);
}


/* --- action handlers ---------------------------------------------------- */

static void on_draw_clicked (GtkButton *b, gpointer user_data) { panel_leave_edit (user_data, TRUE); }
static void on_off_clicked (GtkButton *b, gpointer user_data)  { panel_leave_edit (user_data, FALSE); }

static void on_undo_clicked (GtkButton *b, gpointer user_data)  { undo_drawing (user_data); }
static void on_redo_clicked (GtkButton *b, gpointer user_data)  { redo_drawing (user_data); }
static void on_clear_clicked (GtkButton *b, gpointer user_data) { clear_screen (user_data); }

static void on_opacity_changed (GtkRange *range, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (p->syncing)
    return;
  p->data->opacity = gtk_range_get_value (range);
  gtk_widget_set_opacity (p->data->win, p->data->opacity);
  schedule_save (p);
}

/* closing the panel means "done editing, back to drawing" */
static void on_close_clicked (GtkButton *b, gpointer user_data)
{
  panel_leave_edit (user_data, TRUE);
}


/* --- moving the window (popups have no title bar) ------------------------ */

static gboolean on_header_press (GtkWidget *w, GdkEventButton *ev, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (ev->button != 1)
    return FALSE;
  gint wx, wy;
  gtk_window_get_position (GTK_WINDOW (p->win), &wx, &wy);
  p->drag_dx = ev->x_root - wx;
  p->drag_dy = ev->y_root - wy;
  p->dragging = TRUE;
  return TRUE;
}

static gboolean on_header_motion (GtkWidget *w, GdkEventMotion *ev, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (!p->dragging)
    return FALSE;
  gtk_window_move (GTK_WINDOW (p->win),
                   (gint) (ev->x_root - p->drag_dx), (gint) (ev->y_root - p->drag_dy));
  return TRUE;
}

static gboolean on_header_release (GtkWidget *w, GdkEventButton *ev, gpointer user_data)
{
  GromitPanel *p = user_data;
  if (!p->dragging)
    return FALSE;
  p->dragging = FALSE;
  gtk_window_get_position (GTK_WINDOW (p->win), &p->data->panel_x, &p->data->panel_y);
  schedule_save (p);
  return TRUE;
}


/* --- construction ------------------------------------------------------- */

GtkWidget *panel_section_label (const gchar *text)
{
  GtkWidget *label = gtk_label_new (text);
  gtk_label_set_xalign (GTK_LABEL (label), 0);
  gtk_style_context_add_class (gtk_widget_get_style_context (label), "dim-label");
  return label;
}

static GtkWidget *build_header (GromitPanel *p)
{
  GtkWidget *events = gtk_event_box_new ();
  gtk_widget_set_name (events, "gromit-panel-header");
  gtk_widget_add_events (events, GDK_BUTTON_PRESS_MASK | GDK_BUTTON_RELEASE_MASK
                                 | GDK_BUTTON_MOTION_MASK);
  g_signal_connect (events, "button-press-event", G_CALLBACK (on_header_press), p);
  g_signal_connect (events, "motion-notify-event", G_CALLBACK (on_header_motion), p);
  g_signal_connect (events, "button-release-event", G_CALLBACK (on_header_release), p);

  GtkWidget *box = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
  gtk_container_set_border_width (GTK_CONTAINER (box), 4);
  GtkWidget *title = gtk_label_new (NULL);
  gtk_label_set_markup (GTK_LABEL (title), "<b>Gromit-MPX</b>");
  gtk_widget_set_tooltip_text (events, _("Drag here to move the panel"));
  GtkWidget *close = gtk_button_new_from_icon_name ("window-close-symbolic",
                                                    GTK_ICON_SIZE_BUTTON);
  gtk_button_set_relief (GTK_BUTTON (close), GTK_RELIEF_NONE);
  g_signal_connect (close, "clicked", G_CALLBACK (on_close_clicked), p->data);

  gtk_box_pack_start (GTK_BOX (box), title, FALSE, FALSE, 0);
  gtk_box_pack_end (GTK_BOX (box), close, FALSE, FALSE, 0);
  gtk_container_add (GTK_CONTAINER (events), box);
  return events;
}


static GtkWidget *build_actions (GromitPanel *p)
{
  GtkWidget *box = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 4);
  gtk_box_set_homogeneous (GTK_BOX (box), TRUE);

  GtkWidget *draw = gtk_button_new_with_label (_("Draw"));
  gtk_style_context_add_class (gtk_widget_get_style_context (draw), "suggested-action");
  gtk_widget_set_tooltip_text (draw, _("Close the panel and draw"));
  g_signal_connect (draw, "clicked", G_CALLBACK (on_draw_clicked), p->data);
  GtkWidget *off = gtk_button_new_with_label (_("Off"));
  gtk_widget_set_tooltip_text (off, _("Close the panel without drawing: "
                                      "pen and mouse work normally"));
  g_signal_connect (off, "clicked", G_CALLBACK (on_off_clicked), p->data);

  GtkWidget *undo = gtk_button_new_from_icon_name ("edit-undo-symbolic", GTK_ICON_SIZE_BUTTON);
  GtkWidget *redo = gtk_button_new_from_icon_name ("edit-redo-symbolic", GTK_ICON_SIZE_BUTTON);
  GtkWidget *clear = gtk_button_new_from_icon_name ("edit-clear-all-symbolic", GTK_ICON_SIZE_BUTTON);
  gtk_widget_set_tooltip_text (undo, _("Undo"));
  gtk_widget_set_tooltip_text (redo, _("Redo"));
  gtk_widget_set_tooltip_text (clear, _("Clear Screen"));
  g_signal_connect (undo, "clicked", G_CALLBACK (on_undo_clicked), p->data);
  g_signal_connect (redo, "clicked", G_CALLBACK (on_redo_clicked), p->data);
  g_signal_connect (clear, "clicked", G_CALLBACK (on_clear_clicked), p->data);

  gtk_box_pack_start (GTK_BOX (box), draw, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (box), off, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (box), undo, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (box), redo, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (box), clear, TRUE, TRUE, 0);
  return box;
}

static void build_window (GromitPanel *p)
{
  GtkCssProvider *css = gtk_css_provider_new ();
  gtk_css_provider_load_from_data (css, panel_css, -1, NULL);
  gtk_style_context_add_provider_for_screen (gdk_screen_get_default (),
                                             GTK_STYLE_PROVIDER (css),
                                             GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
  g_object_unref (css);

  p->win = gtk_window_new (GTK_WINDOW_POPUP);
  gtk_widget_set_name (p->win, "gromit-panel");
  gtk_window_set_resizable (GTK_WINDOW (p->win), FALSE);
  gtk_window_set_skip_taskbar_hint (GTK_WINDOW (p->win), TRUE);

  GtkWidget *outer = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  GtkWidget *box = gtk_box_new (GTK_ORIENTATION_VERTICAL, 6);
  gtk_container_set_border_width (GTK_CONTAINER (box), 8);
  gtk_box_pack_start (GTK_BOX (outer), build_header (p), FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (outer), box, TRUE, TRUE, 0);

  gtk_box_pack_start (GTK_BOX (box), panel_section_label (_("Tool")), FALSE, FALSE, 0);
  p->slot_grid = gtk_grid_new ();
  gtk_grid_set_column_spacing (GTK_GRID (p->slot_grid), 2);
  gtk_grid_set_row_spacing (GTK_GRID (p->slot_grid), 2);
  gtk_grid_set_column_homogeneous (GTK_GRID (p->slot_grid), TRUE);
  gtk_widget_set_tooltip_text (p->slot_grid,
    _("Which configured tool to edit: Main is the pen tip / left button, "
      "the others are your side-button and modifier mappings."));
  gtk_box_pack_start (GTK_BOX (box), p->slot_grid, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (box), panel_tool_editor_new (p), FALSE, FALSE, 0);


  gtk_box_pack_start (GTK_BOX (box), gtk_separator_new (GTK_ORIENTATION_HORIZONTAL),
                      FALSE, FALSE, 2);
  gtk_box_pack_start (GTK_BOX (box), build_actions (p), FALSE, FALSE, 0);

  gtk_box_pack_start (GTK_BOX (box), panel_section_label (_("Drawing opacity")), FALSE, FALSE, 0);
  p->opacity_scale = gtk_scale_new_with_range (GTK_ORIENTATION_HORIZONTAL, 0.1, 1.0, 0.05);
  gtk_scale_set_draw_value (GTK_SCALE (p->opacity_scale), FALSE);
  gtk_range_set_value (GTK_RANGE (p->opacity_scale), p->data->opacity);
  g_signal_connect (p->opacity_scale, "value-changed", G_CALLBACK (on_opacity_changed), p);
  gtk_box_pack_start (GTK_BOX (box), p->opacity_scale, FALSE, FALSE, 0);

  gtk_container_add (GTK_CONTAINER (p->win), outer);
  gtk_widget_show_all (outer);
}

/* Names a mapping can refer to: "default" and every current input device.
   tool_config also holds the tool *definitions* ("red Pen" = PEN ...)
   under the same key format; those are not slots and are filtered out. */
static GHashTable *mapping_device_names (void)
{
  GHashTable *names = g_hash_table_new_full (g_str_hash, g_str_equal, g_free, NULL);
  g_hash_table_add (names, g_strdup ("default"));

  GList *seats = gdk_display_list_seats (gdk_display_get_default ());
  for (GList *s = seats; s; s = s->next)
    {
      GdkDevice *pointer = gdk_seat_get_pointer (s->data);
      if (pointer)
        g_hash_table_add (names, g_strdup (gdk_device_get_name (pointer)));
      GList *slaves = gdk_seat_get_slaves (s->data, GDK_SEAT_CAPABILITY_ALL);
      for (GList *d = slaves; d; d = d->next)
        g_hash_table_add (names, g_strdup (gdk_device_get_name (d->data)));
      g_list_free (slaves);
    }
  g_list_free (seats);
  return names;
}

/* A tool mapping that can actually be drawn with: a known device, and not
   triggered by PANELBUTTON, which opens the panel instead of drawing. */
static gboolean is_mapping_key (GromitData *data, GHashTable *device_names,
                                const gchar *key)
{
  ToolSlot slot;
  if (!tool_slot_parse (key, &slot))
    return FALSE;
  guint panel_bit = data->panel_button ? 1u << (data->panel_button - 1) : 0;
  gboolean result = g_hash_table_contains (device_names, slot.device)
                    && !(slot.buttons & panel_bit);
  tool_slot_clear (&slot);
  return result;
}

static void rebuild_slots (GromitPanel *p)
{
  GList *children = gtk_container_get_children (GTK_CONTAINER (p->slot_grid));
  for (GList *l = children; l; l = l->next)
    gtk_widget_destroy (l->data);
  g_list_free (children);

  GHashTable *device_names = mapping_device_names ();
  GList *all_keys = g_hash_table_get_keys (p->data->tool_config);
  GList *keys = NULL;
  for (GList *l = all_keys; l; l = l->next)
    if (is_mapping_key (p->data, device_names, l->data))
      keys = g_list_prepend (keys, g_strdup (l->data));
  g_list_free (all_keys);
  g_hash_table_unref (device_names);
  if (!g_hash_table_contains (p->data->tool_config, TOOL_EDIT_MAIN_KEY))
    keys = g_list_prepend (keys, g_strdup (TOOL_EDIT_MAIN_KEY));
  keys = g_list_sort (keys, tool_slot_compare);

  /* keep editing the same slot if it still exists, else the main one */
  if (!p->slot_key || !g_list_find_custom (keys, p->slot_key, (GCompareFunc) g_strcmp0))
    {
      g_free (p->slot_key);
      p->slot_key = g_strdup (TOOL_EDIT_MAIN_KEY);
    }

  GtkWidget *group = NULL;
  guint i = 0;
  for (GList *l = keys; l; l = l->next)
    {
      gchar *label = tool_slot_label (l->data);
      if (!label)
        continue;
      GtkWidget *b = gtk_radio_button_new_with_label_from_widget (
        group ? GTK_RADIO_BUTTON (group) : NULL, label);
      gtk_toggle_button_set_mode (GTK_TOGGLE_BUTTON (b), FALSE);
      gtk_label_set_ellipsize (GTK_LABEL (gtk_bin_get_child (GTK_BIN (b))), PANGO_ELLIPSIZE_END);
      g_object_set_data_full (G_OBJECT (b), "key", g_strdup (l->data), g_free);
      if (strcmp (l->data, p->slot_key) == 0)
        gtk_toggle_button_set_active (GTK_TOGGLE_BUTTON (b), TRUE);
      g_signal_connect (b, "toggled", G_CALLBACK (on_slot_toggled), p);
      gtk_grid_attach (GTK_GRID (p->slot_grid), b, i % 3, i / 3, 1, 1);
      gtk_widget_show (b);
      group = b;
      i++;
      g_free (label);
    }
  g_list_free_full (keys, g_free);

  if (p->data->debug)
    g_printerr ("DEBUG: panel lists %u tool slots, editing '%s'\n", i, p->slot_key);
}

/* --- public API ---------------------------------------------------------- */

void panel_init (GromitData *data)
{
  GromitPanel *p = g_new0 (GromitPanel, 1);
  p->data = data;
  data->panel = p;
  build_window (p);
  rebuild_slots (p);
  panel_tool_sync (p);
}

void panel_raise (GromitData *data)
{
  GromitPanel *p = data->panel;
  if (p && gtk_widget_get_visible (p->win))
    gdk_window_raise (gtk_widget_get_window (p->win));
}

void panel_set_active (GromitData *data, gboolean active)
{
  GromitPanel *p = data->panel;
  if (!p)
    return;
  /* the panel is never shown while drawing, see panel_mode.c */
  if (active)
    panel_hide (p);
}

void panel_refresh (GromitData *data)
{
  GromitPanel *p = data->panel;
  if (!p)
    return;
  rebuild_slots (p);
  panel_tool_sync (p);
}
