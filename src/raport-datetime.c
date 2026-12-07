/* SPDX-License-Identifier: MIT
 * Original RAPort implementation, not Desert Time source or an ABI shim.
 */
#include <libxfce4panel/libxfce4panel.h>
#include <gtk/gtk.h>

typedef struct { GtkWidget *button, *label, *popup; guint timer; } Clock;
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
static void popup(GtkButton *button, gpointer data) {
    Clock *c = data;
    if (c->popup) { gtk_widget_destroy(c->popup); return; }
    c->popup = gtk_popover_new(GTK_WIDGET(button));
    g_object_add_weak_pointer(G_OBJECT(c->popup), (gpointer *)&c->popup);
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 8);
    gtk_container_set_border_width(GTK_CONTAINER(box), 12);
    GtkWidget *label = gtk_label_new("RAPort Calendar — local timezone");
    gtk_box_pack_start(GTK_BOX(box), label, FALSE, FALSE, 0);
    GtkWidget *cal = gtk_calendar_new();
    gtk_calendar_set_display_options(GTK_CALENDAR(cal), GTK_CALENDAR_SHOW_HEADING |
        GTK_CALENDAR_SHOW_DAY_NAMES | GTK_CALENDAR_SHOW_WEEK_NUMBERS);
    gtk_box_pack_start(GTK_BOX(box), cal, FALSE, FALSE, 0);
    gtk_container_add(GTK_CONTAINER(c->popup), box);
    gtk_widget_show_all(c->popup);
    gtk_popover_popup(GTK_POPOVER(c->popup));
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
    Clock *c = g_new0(Clock, 1);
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
