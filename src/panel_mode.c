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
 * Control panel: switching between the three modes. Added 2026-12.
 *
 *   Off   panel hidden, drawing off  - pen and mouse work as normal
 *   Edit  panel shown,  drawing off  - change tools in the panel
 *   Draw  panel hidden, drawing on
 *
 * The mode is not stored anywhere: "Edit" simply means the panel is
 * visible, and panel_set_active() hides it whenever drawing starts, so the
 * panel can never cover anything while drawing. Because of that, the
 * overlay's pointer grab never has to let clicks through to the panel.
 *
 * Entering Edit: tray menu, `gromit-mpx --edit` (EDITKEY registers that as
 * a GNOME shortcut, which works in every mode), or pressing PANELBUTTON
 * (e.g. a pen side button) while drawing. The panel opens at the pointer.
 *
 * Finding the pointer: while not drawing, X(Wayland) does not track the
 * pointer over native Wayland windows, so its position may be stale. Edit
 * mode therefore first lets the overlay take input and waits briefly for a
 * pointer event on it (begin_placing); PLACE_TIMEOUT_MS later it falls back
 * to the last position X knows.
 * Leaving Edit: "Draw" / close button or a click anywhere outside the panel
 * (to Draw), "Off" button (to Off), or anything else that starts drawing,
 * such as the toggle hotkey.
 *
 * Clicks outside the panel: in Edit mode the overlay's input shape covers
 * the whole screen (it is empty when not drawing otherwise), so such a click
 * lands on the overlay, where panel_filter_event() turns it into "back to
 * drawing". That click and its drag are swallowed so they leave no mark.
 */

#include "panel_private.h"
#include "input.h"

#define PLACE_TIMEOUT_MS 250

/* Centre the panel on a point, kept inside that monitor's work area. */
static void place_at (GromitPanel *p, gdouble x_root, gdouble y_root)
{
  GtkRequisition size;
  gtk_widget_get_preferred_size (p->win, NULL, &size);

  GdkRectangle area = { 0, 0, G_MAXINT / 2, G_MAXINT / 2 };
  GdkMonitor *monitor = gdk_display_get_monitor_at_point (
    gdk_display_get_default (), (gint) x_root, (gint) y_root);
  if (monitor)
    gdk_monitor_get_workarea (monitor, &area);

  gint x = CLAMP ((gint) x_root - size.width / 2, area.x,
                  MAX (area.x, area.x + area.width - size.width));
  gint y = CLAMP ((gint) y_root - size.height / 2, area.y,
                  MAX (area.y, area.y + area.height - size.height));
  gtk_window_move (GTK_WINDOW (p->win), x, y);
}

/* Make the overlay receive clicks everywhere (Edit) or nowhere (Off). Under
   Wayland, acquire_grab() sets the full shape itself for drawing. */
static void overlay_catch_clicks (GromitData *data, gboolean catch)
{
  cairo_region_t *r;
  if (catch)
    {
      cairo_rectangle_int_t rect = { 0, 0, data->width, data->height };
      r = cairo_region_create_rectangle (&rect);
    }
  else
    r = cairo_region_create ();
  gtk_widget_input_shape_combine_region (data->win, r);
  cairo_region_destroy (r);
  /* newer GNOME only applies the input shape after a redraw */
  gdk_window_invalidate_rect (gtk_widget_get_window (data->win), NULL, FALSE);
}

/* Stop drawing and let the overlay catch clicks outside the panel. */
static void prepare_edit (GromitData *data)
{
  release_grab (data, NULL); /* Edit means: drawing off */

  /* the overlay must be mapped to catch clicks outside the panel, but must
     not restore grabs from before it was hidden */
  GHashTableIter it;
  gpointer value;
  g_hash_table_iter_init (&it, data->devdatatable);
  while (g_hash_table_iter_next (&it, NULL, &value))
    ((GromitDeviceData *) value)->was_grabbed = 0;
  show_window (data);
  overlay_catch_clicks (data, TRUE);
}

static void show_panel (GromitPanel *p)
{
  gtk_widget_show (p->win);
  panel_raise (p->data);
  if (p->data->debug)
    g_printerr ("DEBUG: panel: edit mode\n");
}

static gboolean is_overlay_event (GromitData *data, GdkEvent *ev)
{
  GdkWindow *window = ((GdkEventAny *) ev)->window;
  return window
    && gdk_window_get_toplevel (window) == gtk_widget_get_window (data->win);
}

static gboolean drawing_device_grabbed (GromitData *data, GdkDevice *device)
{
  GromitDeviceData *devdata = g_hash_table_lookup (data->devdatatable, device);
  return devdata && devdata->is_grabbed;
}


/* --- waiting for the pointer position (see top of file) ------------------ */

static void stop_placing (GromitPanel *p)
{
  if (!p->placing)
    return;
  p->placing = FALSE;
  if (p->place_timeout)
    g_source_remove (p->place_timeout);
  p->place_timeout = 0;
  gdk_window_set_events (gtk_widget_get_window (p->data->win), p->overlay_events);
}

static void finish_placing (GromitPanel *p, gdouble x_root, gdouble y_root)
{
  stop_placing (p);
  place_at (p, x_root, y_root);
  show_panel (p);
}

static gboolean on_place_timeout (gpointer user_data)
{
  GromitPanel *p = user_data;
  p->place_timeout = 0;
  gint x, y;
  GdkSeat *seat = gdk_display_get_default_seat (gdk_display_get_default ());
  gdk_device_get_position (gdk_seat_get_pointer (seat), NULL, &x, &y);
  if (p->data->debug)
    g_printerr ("DEBUG: panel: no pointer event, placing at last known position\n");
  finish_placing (p, x, y);
  return G_SOURCE_REMOVE;
}

static void begin_placing (GromitPanel *p)
{
  GdkWindow *overlay = gtk_widget_get_window (p->data->win);
  p->placing = TRUE;
  p->overlay_events = gdk_window_get_events (overlay);
  /* normally the overlay only wants motion with a button down */
  gdk_window_set_events (overlay, p->overlay_events
                         | GDK_POINTER_MOTION_MASK | GDK_ENTER_NOTIFY_MASK);
  p->place_timeout = g_timeout_add (PLACE_TIMEOUT_MS, on_place_timeout, p);
}


/* --- public API ---------------------------------------------------------- */

gboolean panel_is_editing (GromitData *data)
{
  return data->panel
    && (data->panel->placing || gtk_widget_get_visible (data->panel->win));
}

void panel_edit (GromitData *data)
{
  GromitPanel *p = data->panel;
  if (!p || panel_is_editing (data))
    return;
  prepare_edit (data);
  begin_placing (p);
}

void panel_hide (GromitPanel *p)
{
  stop_placing (p);
  gtk_widget_hide (p->win);
}

void panel_leave_edit (GromitData *data, gboolean draw)
{
  GromitPanel *p = data->panel;
  if (!p)
    return;
  panel_hide (p);
  overlay_catch_clicks (data, FALSE);
  if (draw)
    acquire_grab (data, NULL);
  else if (!data->painted)
    hide_window (data); /* as release_grab() does */
  if (data->debug)
    g_printerr ("DEBUG: panel: leaving edit mode to %s\n", draw ? "draw" : "off");
}

void panel_toggle_edit (GromitData *data)
{
  if (panel_is_editing (data))
    panel_leave_edit (data, TRUE);
  else
    panel_edit (data);
}

gboolean panel_filter_event (GromitData *data, GdkEvent *ev)
{
  GromitPanel *p = data->panel;
  if (!p || !is_overlay_event (data, ev))
    return FALSE;

  if (p->placing
      && (ev->type == GDK_MOTION_NOTIFY || ev->type == GDK_ENTER_NOTIFY))
    {
      gdouble x, y;
      gdk_event_get_root_coords (ev, &x, &y);
      finish_placing (p, x, y);
      return TRUE;
    }

  /* swallow the rest of a click that dismissed the panel */
  if (p->dismiss_device)
    {
      if (ev->type == GDK_MOTION_NOTIFY && ev->motion.device == p->dismiss_device)
        return TRUE;
      if (ev->type == GDK_BUTTON_RELEASE && ev->button.device == p->dismiss_device)
        {
          p->dismiss_device = NULL;
          return TRUE;
        }
    }

  switch (ev->type)
    {
    case GDK_BUTTON_PRESS:
      if (panel_is_editing (data))
        {
          /* Edit mode, click outside the panel: back to drawing */
          p->dismiss_device = ev->button.device;
          panel_leave_edit (data, TRUE);
          return TRUE;
        }
      if (!data->panel_button || ev->button.button != data->panel_button
          || !drawing_device_grabbed (data, ev->button.device))
        return FALSE;
      prepare_edit (data);
      place_at (p, ev->button.x_root, ev->button.y_root);
      show_panel (p);
      return TRUE;

    case GDK_2BUTTON_PRESS:
    case GDK_3BUTTON_PRESS:
      return panel_is_editing (data)
        || (data->panel_button && ev->button.button == data->panel_button);

    case GDK_BUTTON_RELEASE:
      /* never draw with the panel button */
      return data->panel_button && ev->button.button == data->panel_button;

    default:
      return FALSE;
    }
}
