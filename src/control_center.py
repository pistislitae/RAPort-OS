#!/usr/bin/env python3
"""RAPort replacement, not an upstream DESERT application. No shell execution."""
import shutil
import subprocess
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk

class Center(Gtk.Window):
    def __init__(self):
        super().__init__(title='RAPort · Control Center')
        self.set_default_size(440, 510)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_border_width(24)
        self.connect('destroy', Gtk.main_quit)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.add(box)
        head = Gtk.Label(xalign=0)
        head.set_markup('<span size="20000" weight="bold">Control Center</span>')
        box.pack_start(head, False, False, 0)
        subtitle = Gtk.Label(label='RAPort OS  ·  Fedora XFCE', xalign=0)
        box.pack_start(subtitle, False, False, 0)
        grid = Gtk.Grid(column_spacing=12, row_spacing=12, column_homogeneous=True)
        box.pack_start(grid, True, True, 0)
        entries = [
            ('Network', 'network-wireless-symbolic', ['nm-connection-editor']),
            ('Sound', 'audio-volume-high-symbolic', ['pavucontrol']),
            ('Display', 'video-display-symbolic', ['xfce4-display-settings']),
            ('Appearance', 'preferences-desktop-theme-symbolic', ['xfce4-appearance-settings']),
            ('Power', 'battery-symbolic', ['xfce4-power-manager-settings']),
            ('Settings', 'preferences-system-symbolic', ['xfce4-settings-manager']),
        ]
        for i, (label, icon, command) in enumerate(entries):
            button = Gtk.Button()
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            content.set_border_width(16)
            content.pack_start(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.DIALOG), True, True, 0)
            content.pack_start(Gtk.Label(label=label), False, False, 0)
            button.add(content)
            available = shutil.which(command[0]) is not None
            button.set_sensitive(available)
            button.set_tooltip_text('Open ' + label if available else 'Package not installed on this system')
            button.connect('clicked', lambda _button, cmd=command: subprocess.Popen(cmd))
            grid.attach(button, i % 2, i // 2, 1, 1)
        footer = Gtk.Label(label='Native Fedora tools · unavailable controls are disabled')
        footer.set_line_wrap(True)
        box.pack_start(footer, False, False, 0)
        provider = Gtk.CssProvider()
        provider.load_from_data(b'button { border-radius: 16px; } window { border-radius: 22px; }')
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, 610)

if __name__ == '__main__':
    Center().show_all()
    Gtk.main()
