#!/usr/bin/env python3
"""Original per-user optional helpers; no personal input and no greeter changes."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys


def target():
    release = dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    if release.get('ID', '').strip('"') != 'fedora' or release.get('VERSION_ID', '').strip('"') != '45':
        raise SystemExit('Requires Fedora 45')
    if os.getuid() == 0:
        raise SystemExit('Run as the desktop user, never root')
    if os.environ.get('XDG_SESSION_TYPE', 'x11') != 'x11':
        raise SystemExit('XFCE/X11 only')


def video_command(video, geometry=None, ipc=None):
    p = Path(video).expanduser().resolve(strict=True)
    if not p.is_file():
        raise ValueError('Video must be a local regular file')
    args = ['/usr/bin/raport-xwinwrap', '-ov', '-ni', '-b', '-s', '-st', '-sp', '-nf']
    if geometry:
        import re
        if not re.fullmatch(r'[1-9][0-9]*x[1-9][0-9]*[+]0[+]0', geometry):
            raise ValueError('Geometry must be WIDTHxHEIGHT+0+0')
        args += ['-g', geometry]
    else:
        args += ['-fs']
    args += ['--', '/usr/bin/mpv', '--no-config', '--no-terminal', '--really-quiet',
             '--no-audio', '--loop-file=inf', '--hwdec=no', '--vo=x11', '--input-default-bindings=no',
             '--osc=no', '--osd-level=0', '--panscan=1', '--wid', 'WID']
    if ipc:
        args += ['--input-ipc-server=' + str(ipc), '--log-file=' + str(ipc) + '.log']
    return args + ['--', str(p)]


def desktop_entry(command):
    # Desktop Entry quoting is not shell quoting. Use only controlled command strings.
    return '[Desktop Entry]\nType=Application\nName=RAPort optional addon\nOnlyShowIn=XFCE;\nExec=' + command + '\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest='mode', required=True)
    v = s.add_parser('video'); v.add_argument('file'); v.add_argument('--geometry'); v.add_argument('--ipc')
    s.add_parser('enable-video-autostart')
    s.add_parser('disable-video-autostart')
    s.add_parser('enable-globalmenu-session')
    s.add_parser('disable-globalmenu-session')
    s.add_parser('check')
    a = p.parse_args(); target()
    home = Path.home()
    if a.mode == 'video':
        # Foreground supervisor; terminate its own process group only, never pkill mpv.
        proc = subprocess.Popen(video_command(a.file, a.geometry, a.ipc), start_new_session=True)
        def stop(_sig, _frame):
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
        signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGINT, stop)
        raise SystemExit(proc.wait())
    cfg = home / '.config/raport-addons'
    auto = home / '.config/autostart/raport-video.desktop'
    menu = home / '.config/xfce4/xinitrc'
    menu_text = '#!/bin/sh\n# RAPort owned globalmenu wrapper v1\nexport GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}appmenu-gtk-module"\nexport UBUNTU_MENUPROXY=1\nexec /etc/xdg/xfce4/xinitrc "$@"\n'
    for path in [cfg, auto, menu]:
        for parent in [path, *path.parents]:
            if parent == home.parent:
                break
            if parent.is_symlink():
                raise SystemExit('Refusing symlinked config path')
    if a.mode == 'enable-video-autostart':
        # User chooses a path in JSON; no shell command from the file is executed.
        source = cfg / 'video.json'
        if not source.is_file():
            raise SystemExit('Create ~/.config/raport-addons/video.json with {"file":"/absolute/path/to/video.webm"} first')
        data = json.loads(source.read_text()); video_command(data['file'])
        auto.parent.mkdir(parents=True, exist_ok=True)
        if auto.exists():
            raise SystemExit('Autostart already exists; disable it first')
        auto.write_text(desktop_entry('/usr/bin/raport-video-autostart'))
    elif a.mode == 'disable-video-autostart':
        auto.unlink(missing_ok=True)
    elif a.mode == 'enable-globalmenu-session':
        menu.parent.mkdir(parents=True, exist_ok=True)
        if menu.exists():
            raise SystemExit('Owned session fragment exists; disable first')
        if not Path('/etc/xdg/xfce4/xinitrc').is_file():
            raise SystemExit('Standard Fedora XFCE startup script missing; refusing override')
        menu.write_text(menu_text)
        menu.chmod(0o755)
        print('Add AppMenu Plugin to the panel, then log out and log in. GTK4/Electron support is not universal.')
    elif a.mode == 'disable-globalmenu-session':
        if menu.exists() and menu.read_text() != menu_text:
            raise SystemExit('Startup file is not the unmodified RAPort wrapper; refusing deletion')
        menu.unlink(missing_ok=True)
    else:
        print(json.dumps({'target': 'Fedora45-XFCE-X11', 'commands': {x: bool(shutil.which(x)) for x in ['mpv', 'raport-xwinwrap', 'xfce4-panel']}, 'video_login_implemented': False, 'complete_desertos_parity': False}))


if __name__ == '__main__':
    main()
