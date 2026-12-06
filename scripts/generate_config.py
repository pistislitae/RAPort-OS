#!/usr/bin/env python3
"""Generate portable four-panel XFCE configuration while xfconfd is stopped."""
import argparse
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as E


def prop(parent, name, kind, value=None):
    a = {'name': name, 'type': kind}
    if value is not None:
        a['value'] = str(value).lower() if isinstance(value, bool) else str(value)
    return E.SubElement(parent, 'property', a)


def channel(name):
    return E.Element('channel', name=name, version='1.0')


def array(parent, name, kind, values):
    node = prop(parent, name, 'array')
    for value in values:
        E.SubElement(node, 'value', type=kind, value=str(value))
    return node


def save(root, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    E.indent(root)
    E.ElementTree(root).write(path, encoding='UTF-8', xml_declaration=True)


def generate(home, width, height, profile):
    home = Path(home)
    xml = home / '.config/xfce4/xfconf/xfce-perchannel-xml'
    data = home / '.local/share/raport-os'
    data.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parents[1] / 'src'
    for file in ('wallpaper.svg', 'panel.css', 'control_center.py'):
        shutil.copy2(source / file, data / file)
    # Render original placeholder wallpaper into PNG for consistent xfdesktop loading.
    import cairosvg
    cairosvg.svg2png(url=str(data / 'wallpaper.svg'), write_to=str(data / 'wallpaper.png'),
                    output_width=width, output_height=height)
    root = channel('xfce4-panel')
    panels = array(root, 'panels', 'int', [1, 2, 3, 4])
    # Built-in launchers provide stable fallbacks; no unbuilt DESERT plugins are named.
    layouts = [
        (1, 'p=6;x=0;y=0', 28, 100, [1, 2, 3, 4, 5]),
        (2, f'p=8;x=14;y={height-33}', 64, 1, [6, 7]),
        (3, f'p=10;x={width//2-2};y={height-28}', 64, 1, [8, 9, 10, 11, 12, 13]),
        (4, f'p=4;x={width-101};y={height-29}', 64, 1, [14, 15]),
    ]
    for ident, position, size, length, plugins in layouts:
        panel = prop(panels, f'panel-{ident}', 'empty')
        for name, typ, val in [
            ('position', 'string', position), ('size', 'uint', size),
            ('length', 'uint', length), ('length-adjust', 'bool', True),
            ('position-locked', 'bool', True), ('autohide-behavior', 'uint', 0),
            ('icon-size', 'uint', 20 if ident == 1 else 0),
            ('background-style', 'uint', 0),
        ]:
            prop(panel, name, typ, val)
        array(panel, 'plugin-ids', 'int', plugins)
    plugins = prop(root, 'plugins', 'empty')
    def plugin(ident, name):
        return prop(plugins, f'plugin-{ident}', 'string', name)
    def launcher(ident, title, command, icon):
        node = plugin(ident, 'launcher')
        array(node, 'items', 'string', [f'raport-{ident}.desktop'])
        prop(node, 'show-label', 'bool', False)
        directory = home / f'.config/xfce4/panel/launcher-{ident}'
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f'raport-{ident}.desktop').write_text(
            f'[Desktop Entry]\nType=Application\nName={title}\nExec={command}\nIcon={icon}\nTerminal=false\n')
    launcher(1, 'RAPort Applications', 'xfce4-appfinder', 'start-here')
    launcher(2, 'Files', 'thunar', 'system-file-manager')
    sep = plugin(3, 'separator'); prop(sep, 'expand', 'bool', True); prop(sep, 'style', 'uint', 0)
    plugin(4, 'systray')
    launcher(5, 'Control Center', f'python3 "{data}/control_center.py"', 'preferences-system')
    launcher(6, 'Applications', 'xfce4-appfinder', 'view-app-grid-symbolic')
    launcher(7, 'Desktop', 'wmctrl -k on', 'user-desktop')
    launcher(8, 'Files', 'thunar', 'system-file-manager')
    launcher(9, 'Web Browser', 'exo-open --launch WebBrowser', 'web-browser')
    launcher(10, 'Terminal', 'xfce4-terminal', 'utilities-terminal')
    launcher(11, 'Text Editor', 'mousepad', 'accessories-text-editor')
    launcher(12, 'Screenshot', 'xfce4-screenshooter', 'applets-screenshooter')
    launcher(13, 'Settings', 'xfce4-settings-manager', 'preferences-system')
    clock = plugin(14, 'clock')
    prop(clock, 'mode', 'uint', 2)
    prop(clock, 'digital-format', 'string', '%H:%M%n%d %B %Y')
    launcher(15, 'Control Center', f'python3 "{data}/control_center.py"', 'preferences-system')
    prop(root, 'configver', 'int', 2)
    save(root, xml / 'xfce4-panel.xml')

    root = channel('xsettings')
    net = prop(root, 'Net', 'empty')
    prop(net, 'ThemeName', 'string', 'DESERT-Dark')
    prop(net, 'IconThemeName', 'string', 'DESERT-Dark')
    gtk = prop(root, 'Gtk', 'empty')
    for key, value in [('FontName', 'DESERT 12'), ('MonospaceFontName', 'DejaVu Sans Mono 11'),
                       ('CursorThemeName', 'DESERT'), ('DecorationLayout', 'close,minimize,maximize:')]:
        prop(gtk, key, 'string', value)
    prop(gtk, 'CursorThemeSize', 'int', 16)
    save(root, xml / 'xsettings.xml')

    root = channel('xfwm4'); general = prop(root, 'general', 'empty')
    for key, kind, val in [('theme', 'string', 'DESERT-Dark'), ('button_layout', 'string', 'CHM|'),
                           ('use_compositing', 'bool', profile == 'native'),
                           ('title_font', 'string', 'DESERT Medium 12'),
                           ('workspace_count', 'int', 4)]:
        prop(general, key, kind, val)
    save(root, xml / 'xfwm4.xml')

    root = channel('xfce4-desktop'); backdrop = prop(root, 'backdrop', 'empty')
    screen = prop(backdrop, 'screen0', 'empty')
    # Xvfb uses monitor 'screen'; fallback names cover common single-monitor sessions.
    for monitor in ('monitorscreen', 'monitor0', 'monitorVirtual-1', 'monitorHDMI-1', 'monitoreDP-1'):
        mon = prop(screen, monitor, 'empty')
        for workspace in range(4):
            ws = prop(mon, f'workspace{workspace}', 'empty')
            prop(ws, 'last-image', 'string', data / 'wallpaper.png')
            prop(ws, 'image-style', 'int', 5)
    desktop = prop(root, 'desktop-icons', 'empty'); prop(desktop, 'style', 'int', 0)
    save(root, xml / 'xfce4-desktop.xml')

    root = channel('xfce4-keyboard-shortcuts'); commands = prop(root, 'commands', 'empty')
    custom = prop(commands, 'custom', 'empty')
    prop(custom, 'override', 'bool', True)
    prop(custom, '<Super>space', 'string', 'xfce4-appfinder')
    prop(custom, '<Super>e', 'string', 'thunar')
    prop(custom, '<Super>Return', 'string', 'xfce4-terminal')
    save(root, xml / 'xfce4-keyboard-shortcuts.xml')

    gtk_dir = home / '.config/gtk-3.0'; gtk_dir.mkdir(parents=True, exist_ok=True)
    # Imports precede existing CSS rules; installer backs up the original file.
    css = gtk_dir / 'gtk.css'
    line = f'@import url("{data}/panel.css");\n'
    previous = css.read_text() if css.exists() else ''
    if str(data / 'panel.css') not in previous:
        css.write_text(line + previous)
    picom_dir = home / '.config/picom'; picom_dir.mkdir(parents=True, exist_ok=True)
    backend = 'glx' if profile == 'glass' else 'xrender'
    picom = f'''backend = "{backend}";
vsync = false;
shadow = true;
shadow-radius = 18;
shadow-opacity = 0.30;
fading = false;
corner-radius = 18;
rounded-corners-exclude = ["window_type = 'desktop'", "class_g = 'Xfce4-panel'"];
'''
    if profile == 'glass':
        picom += 'blur: { method = "dual_kawase"; strength = 4; };\n'
    (picom_dir / 'raport.conf').write_text(picom)
    autostart = home / '.config/autostart/raport-picom.desktop'
    autostart.parent.mkdir(parents=True, exist_ok=True)
    autostart.write_text('[Desktop Entry]\nType=Application\nName=RAPort Compositor\n'
                         f'Exec=picom --config "{picom_dir}/raport.conf"\nOnlyShowIn=XFCE;\n'
                         f'Hidden={str(profile == "native").lower()}\n')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--home', default=os.environ['HOME'])
    parser.add_argument('--width', type=int, default=1920)
    parser.add_argument('--height', type=int, default=1080)
    parser.add_argument('--profile', choices=['native', 'xrender', 'glass'], default='native')
    args = parser.parse_args()
    generate(args.home, args.width, args.height, args.profile)
