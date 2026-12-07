/* SPDX-License-Identifier: MIT
 * Original RAPort implementation, not Desert Time source or an ABI shim.
 */
#include <libxfce4panel/libxfce4panel.h>
#include <gtk/gtk.h>

typedef struct {
    XfcePanelPlugin *plugin;
    GtkWidget *button, *label, *popup;
    guint timer;
} Clock;
static gboolean tick(gpointer data) {
    Clock *c = data;
    GDateTime *now = g_date_time_new_now_local();
    gchar *text = g_date_time_format(now, "%H:%M  ·  %a %d %b");
    gchar *tip = g_date_time_format(now, "%A, %d %B %Y — %Z %z");
    gtk_label_set_text(GTK_LABEL(c->label), text);
    gtk_widget_set_tooltip_text(c->button, tip);
    g_free(text); g_free(tip); g_date_time_unref(now);
    return G_SOURCE_CONTINUE;
}
static gboolean focus_out(GtkWidget *widget, GdkEventFocus *event, gpointer data) {
    (void)event; (void)data;
    gtk_widget_destroy(widget); return FALSE;
}
static gboolean key_press(GtkWidget *widget, GdkEventKey *event, gpointer data) {
    (void)data;
    if (event->keyval == GDK_KEY_Escape) {
        gtk_widget_destroy(widget); return TRUE;
    }
    return FALSE;
}
static void popup(GtkButton *button, gpointer data) {
    Clock *c = data;
    if (c->popup) { gtk_widget_destroy(c->popup); return; }
    /* A GtkPopover is clipped by an external panel plugin's small GtkPlug.
     * Use a separately positioned window, as required by XFCE external plugins.
     */
    c->popup = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_title(GTK_WINDOW(c->popup), "RAPort Calendar");
    gtk_window_set_decorated(GTK_WINDOW(c->popup), FALSE);
    gtk_window_set_resizable(GTK_WINDOW(c->popup), FALSE);
    gtk_window_set_skip_taskbar_hint(GTK_WINDOW(c->popup), TRUE);
    gtk_window_set_skip_pager_hint(GTK_WINDOW(c->popup), TRUE);
    gtk_window_set_keep_above(GTK_WINDOW(c->popup), TRUE);
    gtk_window_set_type_hint(GTK_WINDOW(c->popup), GDK_WINDOW_TYPE_HINT_POPUP_MENU);
    g_object_add_weak_pointer(G_OBJECT(c->popup), (gpointer *)&c->popup);
    g_signal_connect(c->popup, "focus-out-event", G_CALLBACK(focus_out), NULL);
    g_signal_connect(c->popup, "key-press-event", G_CALLBACK(key_press), NULL);
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 8);
    gtk_container_set_border_width(GTK_CONTAINER(box), 12);
    gtk_box_pack_start(GTK_BOX(box), gtk_label_new("RAPort Calendar — local timezone"), FALSE, FALSE, 0);
    GtkWidget *cal = gtk_calendar_new();
    gtk_calendar_set_display_options(GTK_CALENDAR(cal), GTK_CALENDAR_SHOW_HEADING |
        GTK_CALENDAR_SHOW_DAY_NAMES | GTK_CALENDAR_SHOW_WEEK_NUMBERS);
    gtk_box_pack_start(GTK_BOX(box), cal, FALSE, FALSE, 0);
    gtk_container_add(GTK_CONTAINER(c->popup), box);
    gtk_widget_show_all(c->popup);
    gint x = 0, y = 0;
    xfce_panel_plugin_position_widget(c->plugin, c->popup, GTK_WIDGET(button), &x, &y);
    gtk_window_move(GTK_WINDOW(c->popup), x, y);
    gtk_window_present(GTK_WINDOW(c->popup));
}
static void cleanup(XfcePanelPlugin *plugin, gpointer data) {
    (void)plugin; Clock *c = data;
    g_source_remove(c->timer);
    if (c->popup) {
        GtkWidget *widget = c->popup;
        g_object_remove_weak_pointer(G_OBJECT(widget), (gpointer *)&c->popup);
        c->popup = NULL;
        gtk_widget_destroy(widget);
    }
    g_free(c);
}
static void construct(XfcePanelPlugin *plugin) {
    Clock *c = g_new0(Clock, 1); c->plugin = plugin;
    c->button = xfce_panel_create_button();
    c->label = gtk_label_new("");
    gtk_container_add(GTK_CONTAINER(c->button), c->label);
    gtk_container_add(GTK_CONTAINER(plugin), c->button);
    xfce_panel_plugin_add_action_widget(plugin, c->button);
    g_signal_connect(c->button, "clicked", G_CALLBACK(popup), c);
    g_signal_connect(plugin, "free-data", G_CALLBACK(cleanup), c);
    tick(c); c->timer = g_timeout_add_seconds(1, tick, c);
    gtk_widget_show_all(GTK_WIDGET(plugin));
}
XFCE_PANEL_PLUGIN_REGISTER(construct)
