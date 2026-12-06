#!/usr/bin/env python3
"""Offline per-user installer with exact-path snapshots and typed-XML rollback."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import uuid
from generate_config import generate

CHANNELS = ['xfce4-panel', 'xsettings', 'xfwm4', 'xfce4-desktop', 'xfce4-keyboard-shortcuts']
PATHS = [
    '.config/xfce4/panel',
    *[f'.config/xfce4/xfconf/xfce-perchannel-xml/{c}.xml' for c in CHANNELS],
    '.themes/DESERT', '.themes/DESERT-Dark',
    '.local/share/icons/DESERT', '.local/share/icons/DESERT-Dark',
    '.local/share/icons/DESERT-Dark-Glass', '.local/share/fonts/DESERT',
    '.local/share/raport-os', '.config/gtk-3.0/gtk.css',
    '.config/picom/raport.conf', '.config/autostart/raport-picom.desktop',
]

def validate_home(home):
    for rel in PATHS:
        current = home
        # Existing parent symlinks could otherwise redirect install outside HOME.
        for part in Path(rel).parts:
            current /= part
            if current.is_symlink():
                raise RuntimeError(f'Symlinked config parent requires manual review: {current}')

def remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)

def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_symlink():
        target.symlink_to(os.readlink(source))
    elif source.is_dir():
        shutil.copytree(source, target, symlinks=True)
    else:
        shutil.copy2(source, target)

def restore(home, snapshot):
    manifest = json.loads((snapshot / 'manifest.json').read_text())
    if set(manifest) != set(PATHS) or any(type(v) is not bool for v in manifest.values()):
        raise RuntimeError('Invalid backup manifest')
    for rel in reversed(PATHS):
        target = home / rel
        if manifest[rel] and not ((snapshot / 'files' / rel).exists() or (snapshot / 'files' / rel).is_symlink()):
            raise RuntimeError('Incomplete backup; refusing destructive restore')
    for rel in reversed(PATHS):
        target = home / rel
        remove(target)
        if manifest[rel]:
            copy(snapshot / 'files' / rel, target)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['install', 'rollback', 'check'])
    p.add_argument('--assets', type=Path, default=Path('payload'))
    p.add_argument('--profile', choices=['native', 'xrender', 'glass'], default='native')
    p.add_argument('--width', type=int, default=1920); p.add_argument('--height', type=int, default=1080)
    a = p.parse_args()
    if os.getuid() == 0:
        raise SystemExit('Run as the desktop user, not root')
    release = Path('/etc/os-release').read_text()
    if 'ID=fedora\n' not in release or 'VERSION_ID=45\n' not in release:
        raise SystemExit('Target is Fedora 45 only; refusing other distributions/versions')
    home = Path.home()
    if a.width < 1024 or a.height < 600:
        raise SystemExit('Minimum supported layout size: 1024x600')
    if a.mode == 'check':
        print('Target: Fedora 45; user:', os.getuid(), '; profile:', a.profile)
        print('Use after logout, from a text console. No DNF/system changes by this installer.')
        return
    for process in ['xfconfd', 'xfce4-panel', 'xfdesktop', 'xfwm4']:
        if subprocess.run(['pgrep', '-u', str(os.getuid()), '-x', process], stdout=subprocess.DEVNULL).returncode == 0:
            raise SystemExit('Log out of XFCE first. Active component: ' + process)
    validate_home(home)
    base = home / '.local/state/raport-os'
    if any(path.is_symlink() for path in [home / '.local', home / '.local/state', base, base / 'backups']):
        raise SystemExit('Backup directory or parent must not be a symlink')
    base.mkdir(parents=True, exist_ok=True)
    if a.mode == 'rollback':
        snapshot = (base / 'backups' / (base / 'latest').read_text().strip()).resolve()
        if snapshot.parent != (base / 'backups').resolve():
            raise SystemExit('Unsafe snapshot pointer')
        restore(home, snapshot)
        print('Rollback complete. Packages are deliberately retained. Log in again.')
        return
    import re
    for desktop in (home / '.config/autostart').glob('*.desktop'):
        if desktop.name == 'raport-picom.desktop':
            continue
        text = desktop.read_text(errors='replace')
        if re.search(r'^Exec=.*\bpicom\b', text, re.M) and not re.search(r'^Hidden=true\s*$', text, re.M | re.I):
            raise SystemExit('Disable/rollback an existing compositor autostart first: ' + str(desktop))
    required = a.assets / '.themes/DESERT-Dark/gtk-3.0/gtk.css'
    if not required.is_file():
        raise SystemExit('Missing sanitized asset payload; obtain from successful private Actions run')
    snapshot = base / 'backups' / (time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8])
    snapshot.mkdir(parents=True)
    manifest = {}
    for rel in PATHS:
        original = home / rel
        manifest[rel] = original.exists() or original.is_symlink()
        if manifest[rel]:
            copy(original, snapshot / 'files' / rel)
    (snapshot / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    pending = base / 'latest.tmp'; pending.write_text(snapshot.name + '\n'); pending.replace(base / 'latest')
    try:
        for rel in PATHS:
            source = a.assets / rel
            if source.exists():
                remove(home / rel); copy(source, home / rel)
        # These managed directories are replaced, not merged with potentially stale launchers.
        remove(home / '.config/xfce4/panel')
        remove(home / '.local/share/raport-os')
        generate(home, a.width, a.height, a.profile)
        subprocess.run(['fc-cache', '-f'], check=True, stdout=subprocess.DEVNULL)
        (snapshot / 'completed').touch()
    except Exception:
        restore(home, snapshot)
        raise
    print('Installed per-user configuration. Backup:', snapshot)
    print('No lock screen, SELinux, network, /etc, or distribution identity settings were changed.')

if __name__ == '__main__':
    main()
