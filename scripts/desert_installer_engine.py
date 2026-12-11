#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Universal XFCE/DNF5 GUI installer engine (1.0.1) for RAPort OS on Fedora XFCE X11 laptops.
Applies mandatory RAPort OS desktop profile (3-panel unified Docklike + App Grid, top-right
Control Center + DateTime, RAPort-Dark GTK/XFWM4/Icon theme, picom rounded-glass compositor,
and XInput2 Super-key launcher) + optional native DNF5 applications in one reviewed stored
transaction with normal PolicyKit authentication.
"""
import base64
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import time
import uuid
import xml.etree.ElementTree as ET
import laptop_installer as core

VERSION = '1.0.1'
BASE_RPM_PACKAGE = 'raport-os-desktop'
LEGACY_BASE_RPM_PACKAGE = 'desert-original-evaluation'

# Exclude only competing desktop sessions & display managers so legitimate shared
# libraries already installed on Fedora XFCE (e.g. mate-desktop-libs for atril,
# gnome-icon-theme, kf6-* for kdenlive/kde-connect) never conflict in @System.
EXCLUDES = [
    'gnome-shell', 'gnome-shell-*', 'gnome-session', 'gnome-session-*',
    'plasma-desktop', 'plasma-desktop-*', 'plasma-workspace', 'kwin', 'kwin-*',
    'gdm', 'sddm', 'sddm-*', 'cinnamon-session*', 'mate-session-manager*', 'cosmic-session*',
]

# Curated XFCE-compatible native DNF5 choices (unchecked by default in GUI).
APPS = [
    ('xfce-tools', 'Peralatan XFCE (Catfish, Task Manager, Screenshooter)', ['catfish', 'xfce4-taskmanager', 'xfce4-screenshooter'], 'XFCE'),
    ('archive', 'Arsip XFCE: Xarchiver + 7-Zip + Plugin Thunar', ['xarchiver', '7zip', 'thunar-archive-plugin'], 'XFCE'),
    ('media', 'Pemutar Media: VLC + Parole', ['vlc', 'parole'], 'Multimedia'),
    ('office', 'LibreOffice Lengkap (Writer, Calc, Impress, GTK3)', ['libreoffice-writer', 'libreoffice-calc', 'libreoffice-impress', 'libreoffice-gtk3'], 'Produktivitas'),
    ('firefox', 'Firefox Browser', ['firefox'], 'Internet'),
    ('chromium', 'Chromium Browser', ['chromium'], 'Internet'),
    ('wine', 'Kompatibilitas Aplikasi Windows: Wine + Winetricks', ['wine', 'winetricks', 'cabextract'], 'Kompatibilitas'),
    ('steam', 'Steam (jika repositori aktif menyediakan)', ['steam'], 'Gaming'),
    ('gaming', 'Optimasi Gaming: MangoHud + GameMode', ['mangohud', 'gamemode'], 'Gaming'),
    ('obs', 'OBS Studio (Rekam Layar & Streaming)', ['obs-studio'], 'Kreatif'),
    ('video-edit', 'Kdenlive (Editor Video)', ['kdenlive'], 'Kreatif'),
    ('gimp', 'GIMP (Editor Gambar)', ['gimp'], 'Kreatif'),
    ('inkscape', 'Inkscape (Desain Vektor)', ['inkscape'], 'Kreatif'),
    ('blender', 'Blender (3D & Animasi)', ['blender'], 'Kreatif'),
    ('audio', 'Ardour 8 (Studio Audio / DAW)', ['ardour8'], 'Kreatif'),
    ('notes', 'Xournal++ (Catatan & Anotasi PDF)', ['xournalpp'], 'Produktivitas'),
    ('deskflow', 'Deskflow (Berbagi Keyboard/Mouse Antar PC)', ['deskflow'], 'Produktivitas'),
    ('kdeconnect', 'KDE Connect (Integrasi Ponsel Android)', ['kde-connect'], 'Utilitas'),
    ('backup', 'Cadangan Sistem: Timeshift + Restic + Borg', ['timeshift', 'restic', 'borgbackup'], 'Backup'),
    ('partition', 'Manajemen Disk: GParted', ['gparted'], 'Utilitas'),
    ('cloud', 'Sinkronisasi Cloud: Rclone', ['rclone'], 'Internet'),
    ('downloader', 'Pengunduh Media: yt-dlp', ['yt-dlp'], 'Internet'),
]

REQUIRED_HASHES = core.ROOT / 'docs/desert-theme-required-hashes.json'
PROFILE_ROOT = Path('/opt/desert-compat/profile')
CISCO_REPO_PATHS = (
    Path('/usr/share/dnf5/repos.d/fedora-cisco-openh264.repo'),
    Path('/etc/yum.repos.d/fedora-cisco-openh264.repo'),
)

BASE_SETTINGS = [
    ('xsettings', '/Net/ThemeName', 'RAPort-Dark'),
    ('xsettings', '/Net/IconThemeName', 'RAPort-Dark'),
    ('xfwm4', '/general/theme', 'RAPort-Dark'),
]

RAPORT_XFCONF_SETTINGS = [
    ('xsettings', '/Net/ThemeName', 'string', 'RAPort-Dark'),
    ('xsettings', '/Net/IconThemeName', 'string', 'RAPort-Dark'),
    ('xsettings', '/Net/FallbackIconTheme', 'string', 'Adwaita'),
    ('xsettings', '/Net/SoundThemeName', 'string', 'desert'),
    ('xsettings', '/Gtk/CursorThemeName', 'string', 'RAPort-White'),
    ('xsettings', '/Gtk/CursorThemeSize', 'int', '24'),
    ('xsettings', '/Gtk/DecorationLayout', 'string', 'close,minimize,maximize:'),
    ('xsettings', '/Gtk/FontName', 'string', 'DESERT 11'),
    ('xsettings', '/Gtk/MonospaceFontName', 'string', 'Monospace 11'),
    ('xsettings', '/Gtk/DialogsUseHeader', 'bool', 'false'),
    ('xsettings', '/Gtk/MenuImages', 'bool', 'true'),
    ('xsettings', '/Gtk/ButtonImages', 'bool', 'true'),
    ('xsettings', '/Xfce/SyncThemes', 'bool', 'true'),
    ('xfwm4', '/general/theme', 'string', 'RAPort-Dark'),
    ('xfwm4', '/general/button_layout', 'string', 'CHM|'),
    ('xfwm4', '/general/title_font', 'string', 'DESERT Medium 11'),
    ('xfwm4', '/general/title_alignment', 'string', 'center'),
    ('xfwm4', '/general/borderless_maximize', 'bool', 'true'),
    ('xfwm4', '/general/titleless_maximize', 'bool', 'true'),
    ('xfwm4', '/general/placement_mode', 'string', 'center'),
    ('xfwm4', '/general/tile_on_move', 'bool', 'true'),
    ('xfwm4', '/general/snap_to_border', 'bool', 'true'),
    ('xfwm4', '/general/use_compositing', 'bool', 'true'),
    ('xfce4-notifyd', '/theme', 'string', 'RAPort'),
    ('xfce4-notifyd', '/notify-location', 'uint', '2'),
]
DESERT_XFCONF_SETTINGS = RAPORT_XFCONF_SETTINGS

STATIC_PROFILE_RELPATHS = [
    '.config/skippy-xd/skippy-xd.rc',
    '.config/xfce4/helpers.rc',
    '.config/xfce4/panel/default.xml',
    '.config/xfce4/panel/docklike-19.rc',
    '.config/xfce4/panel/launcher-16/xfdashboard.desktop',
    '.config/xfce4/panel/wckbuttons-3.rc',
]

GENERATED_USER_FILES = {
    '.config/gtk-3.0/settings.ini': (
        0o644,
        '[Settings]\n'
        'gtk-theme-name=RAPort-Dark\n'
        'gtk-icon-theme-name=RAPort-Dark\n'
        'gtk-fallback-icon-theme=Adwaita\n'
        'gtk-cursor-theme-name=RAPort-White\n'
        'gtk-cursor-theme-size=24\n'
        'gtk-font-name=DESERT 11\n'
        'gtk-application-prefer-dark-theme=1\n'
        'gtk-menu-images=1\n'
        'gtk-button-images=1\n'
        'gtk-decoration-layout=close,minimize,maximize:\n',
    ),
    '.config/desert-menu/config.ini': (
        0o644,
        '[Icons]\n'
        'plugin=raport-logo\n\n'
        '[Commands]\n'
        'settings=desert-settings\n'
        'suspend=desert-session-comand suspend\n'
        'restart=desert-session-comand restart\n'
        'shutdown=desert-session-comand shutdown\n'
        'logout=desert-session-comand logout\n'
        'lockscreen=xflock4\n',
    ),
    '.config/desert-control-center/config.ini': (
        0o644,
        '[ControlCenter]\n'
        'sound_settings_cmd=pavucontrol\n'
        'network_settings_cmd=nm-connection-editor\n'
        'bluetooth_settings_cmd=blueman-manager\n'
        'display_settings_cmd=xfce4-display-settings\n'
        'user_settings_cmd=desert-user-admin\n'
        'settings_cmd=desert-settings\n'
        'lock_cmd=xflock4\n',
    ),
    '.config/autostart/raport-super-key.desktop': (
        0o644,
        '[Desktop Entry]\n'
        'Type=Application\n'
        'Name=RAPort Super Key App Launcher\n'
        'Comment=Open RAPort App Grid on bare Super key press\n'
        'Exec=/usr/local/bin/raport-super-key\n'
        'Icon=raport-logo\n'
        'Terminal=false\n'
        'OnlyShowIn=XFCE;\n'
        'X-GNOME-Autostart-enabled=true\n',
    ),
    '.config/autostart/raport-picom.desktop': (
        0o644,
        '[Desktop Entry]\n'
        'Type=Application\n'
        'Name=RAPort Rounded Glass Compositor\n'
        'Comment=Rounded corners and dock/panel shadows for RAPort OS\n'
        'Exec=/usr/local/bin/desert-picom\n'
        'Icon=raport-logo\n'
        'Terminal=false\n'
        'OnlyShowIn=XFCE;\n'
        'X-GNOME-Autostart-enabled=true\n',
    ),
}

ALLOWED_RESTORE_CHANNELS = {'xsettings', 'xfwm4', 'xfce4-notifyd', 'xfce4-desktop', 'xfce4-panel'}

# Tolerate benign `rpm -V` output for %config /etc/lsb-release or legacy 0600 desert.conf in tests.
NONROOT_RPM_VERIFY_ALLOW = re.compile(
    r'(?:\.[.M][.?]\.{5,7}\s+(?:[cdglrsu]\s+)?/usr/local/bin/desert\.conf|[.SM5DLUGTP?]{8,9}\s+c\s+/etc/lsb-release)\Z'
)

LEGACY_GLOBALMENU_XINITRC = (
    '#!/bin/sh\n'
    '# DESERT GUI Installer globalmenu session wrapper v1\n'
    'if [ -f /usr/lib64/gtk-3.0/modules/libunity-gtk-module.so ]; then\n'
    '  export GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}unity-gtk-module"\n'
    '  export UBUNTU_MENUPROXY=1\n'
    'elif [ -f /usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so ]; then\n'
    '  export GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}appmenu-gtk-module"\n'
    '  export UBUNTU_MENUPROXY=1\n'
    'fi\n'
    'exec /etc/xdg/xfce4/xinitrc "$@"\n'
)

GLOBALMENU_XINITRC = (
    '#!/bin/sh\n'
    '# RAPort OS globalmenu & branding session wrapper v2\n'
    'export RAPORT_BRAND_UI=1\n'
    'if [ -f /usr/lib64/gtk-3.0/modules/libunity-gtk-module.so ]; then\n'
    '  export GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}unity-gtk-module"\n'
    '  export UBUNTU_MENUPROXY=1\n'
    'elif [ -f /usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so ]; then\n'
    '  export GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}appmenu-gtk-module"\n'
    '  export UBUNTU_MENUPROXY=1\n'
    'fi\n'
    'exec /etc/xdg/xfce4/xinitrc "$@"\n'
)

DNF5_REPAIR_SCRIPT = (
    'import os, pathlib\n'
    'for base in ("/usr/lib/sysimage/libdnf5", "/var/cache/libdnf5"):\n'
    '    root = pathlib.Path(base)\n'
    '    if not root.exists() or root.is_symlink():\n'
    '        continue\n'
    '    os.chmod(root, 0o755)\n'
    '    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):\n'
    '        dp = pathlib.Path(dirpath)\n'
    '        if not dp.is_symlink():\n'
    '            os.chmod(dp, 0o755)\n'
    '        for fn in filenames:\n'
    '            fp = dp / fn\n'
    '            if not fp.is_symlink() and (base.startswith("/usr/lib/sysimage") or fp.suffix in {".toml", ".solv", ".solvx", ".xml", ".gz", ".zst", ".yaml"}):\n'
    '                if fp.name != "tempfiles.json" and not fp.name.endswith(".lock"):\n'
    '                    os.chmod(fp, 0o644)\n'
)

SAFE_ICON_STEM_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._+-]{0,127}\Z')


def forbidden(name):
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in EXCLUDES)


def options(extra_repos=None):
    opts = [
        '--setopt=install_weak_deps=False',
        '--setopt=allow_vendor_change=False',
        '--setopt=localpkg_gpgcheck=0',
        '--exclude=' + ','.join(EXCLUDES),
    ]
    for repo in (extra_repos or []):
        opts.append('--enable-repo=' + repo)
    return opts


def app_selection(ids):
    known = {a[0] for a in APPS}
    if len(ids) != len(set(ids)) or any(i not in known for i in ids):
        raise ValueError('Unknown/duplicate application selection')
    return sorted({p for ident, _, packages, _ in APPS if ident in ids for p in packages})


def dnf5_state_unreadable(sysimage=Path('/usr/lib/sysimage/libdnf5')):
    """Detect upstream dnf5#1908 0600 system-state files before running unprivileged dnf5."""
    sysimage = Path(sysimage)
    if not sysimage.exists():
        return False
    if not os.access(sysimage, os.R_OK | os.X_OK):
        return True
    try:
        entries = list(sysimage.iterdir())
    except PermissionError:
        return True
    for entry in entries:
        if entry.is_symlink():
            continue
        try:
            is_dir = entry.is_dir()
            is_file = entry.is_file()
        except PermissionError:
            return True
        if is_dir:
            if not os.access(entry, os.R_OK | os.X_OK):
                return True
            try:
                subentries = list(entry.iterdir())
            except PermissionError:
                return True
            for sub in subentries:
                if not sub.is_symlink() and not os.access(sub, os.R_OK):
                    return True
        elif is_file and entry.suffix in {'.toml', '.json', '.xml'}:
            if not os.access(entry, os.R_OK):
                return True
    return False


def rpm_directory_type_conflicts(installed_pkg, rpm_path, runner=subprocess.run):
    """Return paths that switch between directory and non-directory between an installed
    package and a local RPM. RPM refuses such upgrades with
    "file ... conflicts with file from package ..." even when the old package is replaced."""
    qf = '[%{FILEMODES:octal} %{FILENAMES}\n]'

    def dir_map(args):
        try:
            r = runner(
                ['/usr/bin/rpm', *args[:-1], '--qf', qf, args[-1]],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=300,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if r.returncode != 0:
            return None
        out = {}
        for line in r.stdout.splitlines():
            mode, _, path = line.strip().partition(' ')
            if not path:
                continue
            try:
                out[path] = (int(mode, 8) & 0o170000) == 0o040000
            except ValueError:
                continue
        return out

    old = dir_map(['-q', installed_pkg])
    new = dir_map(['-qp', str(rpm_path)])
    if not old or not new:
        return []
    return sorted(path for path in old.keys() & new.keys() if old[path] != new[path])


def verify_desert_rpm_integrity(run_fn, pkg_name=BASE_RPM_PACKAGE):
    """Verify installed RAPort OS base RPM files as an unprivileged user."""
    res = run_fn(['/usr/bin/rpm', '-V', pkg_name])
    if res['returncode'] == 0:
        return True
    lines = [ln.strip() for ln in res.get('stdout', '').splitlines() if ln.strip()]
    if not lines:
        return False
    return all(NONROOT_RPM_VERIFY_ALLOW.fullmatch(ln) is not None for ln in lines)


def sanitize_user_desktop_icons(home):
    """Rewrite stale 0.5.0 absolute Icon=/usr/share/icons/.../<stem>.svg lines in
    ~/.local/share/applications/*.desktop into themed stems so libdesertapp.so
    (`gtk_image_new_from_icon_name`) renders every icon cleanly in the App Grid.
    Returns backup records so rollback remains lossless.
    """
    apps_dir = Path(home) / '.local/share/applications'
    if not apps_dir.is_dir() or apps_dir.is_symlink():
        return []
    modified = []
    for entry in sorted(apps_dir.glob('*.desktop')):
        if entry.is_symlink() or not entry.is_file():
            continue
        if entry.name == 'desert-power-tools.desktop':
            continue
        raw = entry.read_bytes()
        text = raw.decode('utf-8', 'replace')
        changed = False
        new_lines = []
        for line in text.splitlines(keepends=True):
            stripped = line.rstrip('\r\n')
            eol = line[len(stripped):] or '\n'
            if stripped.startswith('Icon=/') and (
                '/share/icons/' in stripped or '/share/pixmaps/' in stripped
            ):
                val = stripped.split('=', 1)[1].strip()
                p = Path(val)
                if p.suffix.lower() in {'.svg', '.png', '.xpm'} and SAFE_ICON_STEM_RE.fullmatch(p.stem):
                    new_lines.append(f'Icon={p.stem}{eol}')
                    changed = True
                    continue
            new_lines.append(line)
        if changed:
            new_bytes = ''.join(new_lines).encode('utf-8')
            rel = entry.relative_to(Path(home)).as_posix()
            old_mode = stat.S_IMODE(entry.stat().st_mode)
            core.atomic(entry, new_bytes, mode=old_mode or 0o644)
            modified.append({
                'relpath': rel,
                'existed': True,
                'before_b64': base64.b64encode(raw).decode('ascii'),
                'mode': old_mode or 0o644,
                'applied_sha256': hashlib.sha256(new_bytes).hexdigest(),
            })
    return modified


def normalize_stored_permissions(stored_root):
    """Ensure stored transaction dirs (0755) and RPM/JSON files (0644) are world-readable
    for pkexec dnf5 replay across all filesystems while rejecting any symlink.
    """
    root = Path(stored_root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Stored transaction root must be a real directory')
    os.chmod(root, 0o755)
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dp = Path(dirpath)
        if dp.is_symlink():
            raise ValueError('Stored transaction must not contain symlinks')
        os.chmod(dp, 0o755)
        for dname in dirnames:
            if (dp / dname).is_symlink():
                raise ValueError('Stored transaction must not contain symlinks')
        for fname in filenames:
            fp = dp / fname
            if fp.is_symlink() or not fp.is_file():
                raise ValueError('Stored transaction must contain only regular files')
            os.chmod(fp, 0o644)


def stage_commandline_rpms(stored_root, local_rpm_paths=(), run_fn=None):
    """Work around upstream dnf5 `install --store` bug: DNF5 writes
    `"repo_id": "@stored_transaction(@commandline)"` and `"package_path": "./packages/<pkg>.rpm"`
    into transaction.json WITHOUT copying @commandline local RPM files into `<stored>/packages/`.
    Stages every missing @commandline RPM into `<stored>/packages/` and normalizes permissions.
    """
    stored_root = Path(stored_root)
    tx_file = stored_root / 'transaction.json'
    if not tx_file.is_file() or tx_file.is_symlink():
        raise ValueError('Missing transaction.json in stored transaction')
    doc = json.loads(tx_file.read_text())
    if not isinstance(doc, dict) or not isinstance(doc.get('rpms'), list):
        raise ValueError('Unknown DNF5 transaction schema')

    by_filename = {}
    by_nevra = {}
    resolved_locals = []
    for raw_path in (local_rpm_paths or ()):
        lp = Path(raw_path).resolve()
        if lp.is_symlink() or not lp.is_file():
            raise ValueError('Missing local RPM file: ' + str(raw_path))
        resolved_locals.append(lp)
        by_filename[lp.name] = lp
        if run_fn is not None:
            q = run_fn(['/usr/bin/rpm', '-qp', '--qf', '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}.rpm|%{NEVRA}', str(lp)])
            if q.get('returncode') == 0 and '|' in q.get('stdout', ''):
                canon_file, canon_nevra = q['stdout'].strip().split('|', 1)
                by_filename.setdefault(canon_file, lp)
                by_nevra.setdefault(canon_nevra, lp)

    staged = []
    root_resolved = stored_root.resolve()
    for row in doc['rpms']:
        if not isinstance(row, dict):
            continue
        pkg_rel = row.get('package_path')
        if not isinstance(pkg_rel, str) or not pkg_rel.strip():
            continue
        rel = Path(pkg_rel)
        if rel.is_absolute() or '..' in rel.parts:
            raise ValueError('Unsafe package_path in stored transaction: ' + pkg_rel)
        dest = (stored_root / rel).resolve()
        if not dest.is_relative_to(root_resolved):
            raise ValueError('Escaping package_path in stored transaction: ' + pkg_rel)
        if dest.is_symlink():
            raise ValueError('Symlinked package_path in stored transaction: ' + pkg_rel)
        if dest.is_file() and dest.stat().st_size > 0:
            continue

        src = by_filename.get(dest.name) or by_nevra.get(row.get('nevra', ''))
        if src is None and len(resolved_locals) == 1 and '@commandline' in str(row.get('repo_id', '')):
            src = resolved_locals[0]
        if src is None or not src.is_file():
            raise ValueError('Stored transaction missing RPM file and no matching local RPM found: ' + pkg_rel)

        dest.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
        shutil.copyfile(src, dest)
        os.chmod(dest, 0o644)
        staged.append(dest.relative_to(root_resolved).as_posix())

    normalize_stored_permissions(stored_root)
    return staged


def tree_digest(root):
    result = {}
    for p in sorted(Path(root).rglob('*')):
        if p.is_symlink():
            raise ValueError('Stored transaction must not contain symlinks')
        if p.is_file():
            result[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    if not result:
        raise ValueError('DNF did not create a stored transaction')
    return result


def inspect_transaction(root, require_package_files=False):
    """Read and validate the actual DNF5 transaction JSON; unknown schema or missing RPM fails closed."""
    stored_root = Path(root)
    root_resolved = stored_root.resolve()
    p = stored_root / 'transaction.json'
    value = json.loads(p.read_text())
    if not isinstance(value, dict) or not isinstance(value.get('rpms'), list):
        raise ValueError('Unknown DNF5 transaction schema; inspect logs, do not auto-approve')
    parsed = []
    for row in value['rpms']:
        if not isinstance(row, dict) or not isinstance(row.get('nevra'), str) or not isinstance(row.get('action'), str):
            raise ValueError('Unknown DNF5 package entry')
        nevra = row['nevra']
        name = nevra.rsplit('-', 2)[0]
        if not core.NAME.fullmatch(name):
            raise ValueError('Malformed stored NEVRA')
        action_lower = row['action'].lower()
        pkg_path = row.get('package_path')
        if action_lower in {'install', 'upgrade', 'reinstall'}:
            if require_package_files and (not isinstance(pkg_path, str) or not pkg_path.strip()):
                raise ValueError('Stored transaction entry missing package_path for ' + nevra)
            if pkg_path is not None:
                if not isinstance(pkg_path, str) or not pkg_path.strip():
                    raise ValueError('Malformed package_path for ' + nevra)
                rel = Path(pkg_path)
                if rel.is_absolute() or '..' in rel.parts:
                    raise ValueError('Unsafe package_path in stored transaction: ' + pkg_path)
                full_pkg = (stored_root / rel).resolve()
                if (
                    not full_pkg.is_relative_to(root_resolved)
                    or full_pkg.is_symlink()
                    or not full_pkg.is_file()
                    or full_pkg.stat().st_size <= 0
                    or not os.access(full_pkg, os.R_OK)
                ):
                    raise ValueError('Stored transaction missing or unreadable RPM file: ' + pkg_path)
        entry = {'name': name, 'nevra': nevra, 'action': row['action']}
        if isinstance(pkg_path, str):
            entry['package_path'] = pkg_path
        parsed.append(entry)

    installing_openh264 = any(
        r['name'] == 'openh264' and r['action'].lower() in {'install', 'upgrade', 'reinstall'}
        for r in parsed
    )
    installing_raport_base = any(
        r['name'] == BASE_RPM_PACKAGE and r['action'].lower() in {'install', 'upgrade', 'reinstall'}
        for r in parsed
    )
    for row in parsed:
        name = row['name']
        action = row['action'].lower()
        if action in {'install', 'upgrade', 'reinstall'} and forbidden(name):
            raise ValueError('Non-XFCE desktop session dependency blocked: ' + name)
        if action in {'install', 'upgrade', 'reinstall', 'replaced', 'reason change'}:
            continue
        # Allow Fedora's stub noopenh264 placeholder to be replaced by real Cisco openh264.
        if name == 'noopenh264' and action in {'remove', 'obsoleted'} and installing_openh264:
            continue
        # Allow 0.5.0 legacy desert-original-evaluation package to be cleanly obsoleted by raport-os-desktop 1.0.1.
        if name == LEGACY_BASE_RPM_PACKAGE and action in {'remove', 'obsoleted', 'replaced'} and installing_raport_base:
            continue
        raise ValueError('Unapproved package action: ' + row['action'] + ' (' + name + ')')
    return parsed


def detect_screen_geometry(run_fn):
    """Return primary connected monitor logical (width, height) via xrandr + Gdk scaling, defaulting to (1920, 1080)."""
    scale = 1
    try:
        sr = run_fn(['/usr/bin/xfconf-query', '-c', 'xsettings', '-p', '/Gdk/WindowScalingFactor'])
        if sr.get('returncode') == 0:
            parsed_scale = int(sr.get('stdout', '').strip())
            if 1 <= parsed_scale <= 4:
                scale = parsed_scale
    except Exception:
        scale = 1

    try:
        r = run_fn(['/usr/bin/xrandr', '--query'])
        if r.get('returncode') == 0:
            text = r.get('stdout', '')
            m = re.search(r'\bconnected\s+primary\s+(\d+)x(\d+)\+', text)
            if not m:
                m = re.search(r'\bconnected\s+(\d+)x(\d+)\+', text)
            if m:
                w = int(m.group(1)) // scale
                h = int(m.group(2)) // scale
                if w >= 800 and h >= 600:
                    return w, h
    except Exception:
        pass
    return 1920, 1080


def build_panel_xfconf_commands(
    panel_xml_path,
    width=1920,
    height=1080,
    plugin_dir=Path('/usr/share/xfce4/panel/plugins'),
    xfdashboard_bin=Path('/usr/bin/xfdashboard'),
):
    """Convert RAPort OS 3-panel xfce4-panel.xml into ordered xfconf-query commands adapted to screen size.
    - panel-1 (top bar): R menu, window controls, global menu, tray, Control Center + DateTime at top-right
    - panel-2 (bottom-left pill): xfdashboard overview + weather
    - panel-3 (bottom-center unified dock): Docklike + vertical divider + App Grid launcher
    Writes plugin and panel definitions FIRST and switches `/panels` LAST so xfconfd never exposes half-built panels.
    """
    tree = ET.parse(panel_xml_path)
    root = tree.getroot()
    plugin_nodes = root.findall('./property[@name="plugins"]/property')
    missing = set()
    for node in plugin_nodes:
        pid = node.get('name', '').replace('plugin-', '')
        ident = node.get('value', '')
        if ident and not (Path(plugin_dir) / (ident + '.desktop')).is_file():
            missing.add(pid)
        if pid == '16' and ident == 'launcher' and not Path(xfdashboard_bin).is_file():
            missing.add(pid)

    commands = [
        ['/usr/bin/xfconf-query', '-c', 'xfce4-panel', '-p', '/configver', '-n', '-t', 'int', '-s', '2'],
    ]
    panels_prop = root.find('./property[@name="panels"]')
    if panels_prop is None:
        return commands

    positions = {
        'panel-1': f'p=6;x={width // 2};y=14',
        'panel-2': f'p=8;x=18;y={max(64, height - 28)}',
        'panel-3': f'p=10;x={width // 2};y={max(64, height - 28)}',
    }

    def emit_node(node, prefix):
        name = node.get('name')
        ptype = node.get('type')
        if not name or not ptype:
            return
        path = f'{prefix}/{name}'
        if ptype == 'empty':
            for child in node.findall('./property'):
                emit_node(child, path)
        elif ptype == 'array':
            values = []
            for v in node.findall('./value'):
                vtype = v.get('type', 'string')
                val = v.get('value', '')
                if name == 'plugin-ids' and val in missing:
                    continue
                values.append((vtype, val))
            if values:
                cmd = ['/usr/bin/xfconf-query', '-c', 'xfce4-panel', '-p', path, '-n', '-a']
                for vtype, val in values:
                    cmd += ['-t', vtype, '-s', val]
                commands.append(cmd)
        else:
            val = node.get('value', '')
            if name == 'autohide-behavior':
                val = '0'
            elif name == 'position' and prefix.rsplit('/', 1)[-1] in positions:
                val = positions[prefix.rsplit('/', 1)[-1]]
            commands.append(['/usr/bin/xfconf-query', '-c', 'xfce4-panel', '-p', path, '-n', '-t', ptype, '-s', val])

    plugins_root = root.find('./property[@name="plugins"]')
    if plugins_root is not None:
        for pnode in plugins_root.findall('./property'):
            pid = pnode.get('name', '').replace('plugin-', '')
            if pid in missing:
                continue
            ident = pnode.get('value', '')
            if ident:
                commands.append(['/usr/bin/xfconf-query', '-c', 'xfce4-panel', '-p', f'/plugins/plugin-{pid}', '-n', '-t', 'string', '-s', ident])
            for child in pnode.findall('./property'):
                emit_node(child, f'/plugins/plugin-{pid}')

    for pnode in panels_prop.findall('./property'):
        if pnode.get('name') == 'panel-4':
            continue
        emit_node(pnode, '/panels')

    panel_ids = [v.get('value') for v in panels_prop.findall('./value') if v.get('value') and v.get('value') != '4']
    if panel_ids:
        cmd = ['/usr/bin/xfconf-query', '-c', 'xfce4-panel', '-p', '/panels', '-n', '-a']
        for pid in panel_ids:
            cmd += ['-t', 'int', '-s', str(pid)]
        commands.append(cmd)

    return commands


def create_stored_transaction_dir(journal_dir, use_system_tmp=False):
    """Create a fresh, world-traversable (0755) directory owned by the current user for `dnf5 --store`
    so `pkexec dnf5 replay` can always read staged RPMs even when `/home` is 0700 NFS/FUSE/systemd-homed.
    """
    token = 'dnf-stored-' + uuid.uuid4().hex[:8]
    if use_system_tmp and Path('/var/tmp').is_dir() and not Path('/var/tmp').is_symlink():
        base = Path(f'/var/tmp/desert-gui-installer-{os.getuid()}')
        base.mkdir(mode=0o755, exist_ok=True)
        st = os.lstat(base)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
            raise RuntimeError('Direktori staging /var/tmp tidak aman atau bukan milik pengguna ini: ' + str(base))
        os.chmod(base, 0o755)
        target = base / token
        target.mkdir(mode=0o755, exist_ok=False)
        os.chmod(target, 0o755)
        return target
    return Path(journal_dir) / token


class Engine:
    def __init__(self, home=None, notify=None):
        if os.getuid() == 0:
            raise RuntimeError('Buka sebagai pengguna desktop biasa, bukan sudo/root')
        self.home = Path.home() if home is None else Path(home)
        base = core.safe_path(self.home, '.local/state/desert-gui-installer')
        base.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(base, 0o700)
        lock_file = core.safe_path(self.home, '.local/state/desert-gui-installer/installer.lock')
        self.lock = lock_file.open('a')
        os.chmod(lock_file, 0o600)
        try:
            core.fcntl.flock(self.lock, core.fcntl.LOCK_EX | core.fcntl.LOCK_NB)
        except Exception:
            self.lock.close()
            raise RuntimeError('Pemasang GUI RAPort OS lain masih aktif')
        self.notify = notify or (lambda text: None)
        self.journal = core.Journal(
            base / (time.strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:8]),
            on_output=lambda stream, text: self.notify(text),
        )
        self.report = {
            'version': VERSION,
            'status': 'opened',
            'mandatory_raport_os': True,
            'mandatory_desert': True,
            'backend': 'DNF5 only',
            'flatpak_used': False,
            'optional_apps': [],
            'full_Pro_parity': False,
            'full_Desert_behavior_accepted': False,
            'package_rollback_automatic': False,
        }
        self.prepared = None
        self.save()

    def close(self):
        if not self.lock.closed:
            self.lock.close()

    def save(self):
        self.report['updated_at'] = core.now()
        core.write_json(self.journal.directory / 'gui-report.json', self.report)
        core.atomic(self.journal.directory / 'gui-report.txt', json.dumps(self.report, indent=2, ensure_ascii=False).encode())
        self.notify(self.report['status'])

    def _last_error_detail(self, cmd_result):
        stderr_path = self.journal.directory / cmd_result.get('stderr_file', '')
        stdout_path = self.journal.directory / cmd_result.get('stdout_file', '')
        lines = []
        for p in (stderr_path, stdout_path):
            if p.is_file():
                lines.extend(ln.strip() for ln in p.read_text(errors='replace').splitlines() if ln.strip())
        return lines[-1][:220] if lines else ''

    def command(self, argv, timeout=300, check=True, stream_output=True):
        if stream_output:
            self.notify('$ ' + ' '.join(argv))
        r = self.journal.command(argv, timeout=timeout, stream_output=stream_output)
        if check and (r.get('error') or r['returncode'] != 0):
            if argv and argv[0].endswith('pkexec') and r.get('returncode') in (126, 127):
                raise RuntimeError(
                    f'Autentikasi sandi PolicyKit dibatalkan atau ditolak (command {r["id"]}, kode {r["returncode"]}).'
                )
            detail = self._last_error_detail(r)
            suffix = f': {detail}' if detail else ''
            raise RuntimeError(f'Perintah gagal/dibatalkan (command {r["id"]}, kode {r["returncode"]}){suffix}')
        return r

    def ensure_dnf5_readable(self):
        """Automatically repair /usr/lib/sysimage/libdnf5 permissions if locked by old umask 0077."""
        if not dnf5_state_unreadable():
            return False
        self.notify(
            'Mendeteksi file state DNF5 (/usr/lib/sysimage/libdnf5/packages.toml) terkunci izin 0600 '
            '(bug dnf5#1908 dari umask ketat sebelumnya). Meminta autentikasi PolicyKit sekali untuk '
            'memulihkan izin baca standar Fedora (0755/0644)...'
        )
        self.command(['/usr/bin/pkexec', '/usr/bin/python3', '-I', '-c', DNF5_REPAIR_SCRIPT], timeout=120)
        if dnf5_state_unreadable():
            raise RuntimeError('Izin baca /usr/lib/sysimage/libdnf5 masih terkunci setelah perbaikan')
        self.notify('Izin baca /usr/lib/sysimage/libdnf5 berhasil dipulihkan ke standar Fedora (0755/0644).')
        return True

    def target(self):
        facts = core.collect()
        core.write_json(self.journal.directory / 'preflight.json', facts)
        os_info = facts.get('os') or {}
        ver_str = str(os_info.get('VERSION_ID', ''))
        fedora_ok = os_info.get('ID') == 'fedora' and ver_str.isdigit() and int(ver_str) >= 45
        arch_ok = facts.get('architecture') == 'x86_64'

        desktop_tokens = [
            *(facts.get('desktop') or '').split(':'),
            os.environ.get('DESKTOP_SESSION', ''),
            os.environ.get('GDMSESSION', ''),
        ]
        xfce_ok = any('xfce' in tok.casefold() for tok in desktop_tokens if tok)
        if not xfce_ok and Path('/usr/bin/pgrep').is_file():
            p = subprocess.run(
                ['/usr/bin/pgrep', '-u', str(os.getuid()), '-x', 'xfce4-session'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
            )
            xfce_ok = (p.returncode == 0)

        session_type = facts.get('session_type') or ''
        x11_ok = session_type == 'x11' or (
            session_type in {'', 'unknown', 'tty'}
            and bool(os.environ.get('DISPLAY'))
            and not os.environ.get('WAYLAND_DISPLAY')
        )

        selinux_mode = facts.get('SELinux_mode')
        selinux_ok = selinux_mode in {'Enforcing', 'Permissive'}

        if not (fedora_ok and arch_ok and xfce_ok and x11_ok and selinux_ok):
            raise RuntimeError(
                'Target sistem harus Fedora 45+ x86_64 pada sesi desktop XFCE X11 aktif '
                f'(terdeteksi: OS={os_info.get("ID")}-{ver_str}, arch={facts.get("architecture")}, '
                f'desktop={facts.get("desktop")}, session={session_type}, SELinux={selinux_mode})'
            )

        sys_free = ((facts.get('storage') or {}).get('system') or {}).get('free_GiB')
        if isinstance(sys_free, (int, float)) and sys_free < 1.0:
            raise RuntimeError(f'Ruang kosong partisi sistem (/) kurang dari 1.0 GiB (tersisa {sys_free} GiB)')

        if not Path('/usr/bin/dnf5').is_file() or not Path('/usr/bin/pkexec').is_file():
            raise RuntimeError('DNF5 / PolicyKit native (/usr/bin/dnf5, /usr/bin/pkexec) tidak ditemukan')

    def validate_shadows(self):
        for suffix in [
            '.themes/RAPort', '.themes/RAPort-Dark', '.local/share/themes/RAPort', '.local/share/themes/RAPort-Dark',
            '.icons/RAPort', '.icons/RAPort-Dark', '.icons/RAPort-White',
            '.local/share/icons/RAPort', '.local/share/icons/RAPort-Dark', '.local/share/icons/RAPort-White',
            '.themes/DESERT', '.themes/DESERT-Dark', '.local/share/themes/DESERT', '.local/share/themes/DESERT-Dark',
            '.icons/DESERT', '.icons/DESERT-Dark', '.local/share/icons/DESERT', '.local/share/icons/DESERT-Dark',
        ]:
            shadow = self.home / suffix
            if shadow.exists() or shadow.is_symlink():
                raise RuntimeError('Tema lokal pengguna dapat menutupi aset sistem RAPort OS; pindahkan dulu: ' + str(shadow))

    def base_already_installed(self):
        try:
            expected = json.loads(REQUIRED_HASHES.read_text())
            for name, digest in expected.items():
                p = Path(name)
                if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                    return False
            q = self.command(
                ['/usr/bin/rpm', '-q', '--qf', '%{NAME}|%{VERSION}|%{RELEASE}|%{ARCH}', BASE_RPM_PACKAGE],
                check=False, stream_output=False,
            )
            if q['returncode'] != 0 or q['stdout'].strip() != core.ORIGINAL_NEVRA:
                return False
            return verify_desert_rpm_integrity(lambda a: self.command(a, check=False, stream_output=False), BASE_RPM_PACKAGE)
        except Exception:
            return False

    def validate_theme(self):
        self.validate_shadows()
        expected = json.loads(REQUIRED_HASHES.read_text())
        for name, digest in expected.items():
            p = Path(name)
            if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                raise RuntimeError('Basis RAPort OS belum terpasang atau tidak sesuai: ' + name)
        metadata = self.command(['/usr/bin/rpm', '-q', '--qf', '%{NAME}|%{VERSION}|%{RELEASE}|%{ARCH}', BASE_RPM_PACKAGE])
        if metadata['stdout'].strip() != core.ORIGINAL_NEVRA:
            raise RuntimeError('Paket basis RAPort OS harus berasal dari RPM resmi raport-os-desktop 1.0.1 yang terverifikasi')
        if not verify_desert_rpm_integrity(lambda a: self.command(a, check=False, stream_output=False), BASE_RPM_PACKAGE):
            raise RuntimeError(f'Verifikasi berkas paket {BASE_RPM_PACKAGE} gagal (rpm -V)')
        return True

    def prepare(self, ids, original_rpm=None):
        self.prepared = None
        self.report.update(status='memeriksa_dan_merencanakan', selected=ids, original_rpm_requested=bool(original_rpm))
        self.report['optional_apps'] = [
            {
                'id': ident,
                'name': title,
                'selected': ident in ids,
                'packages': deps,
                'status': 'selected' if ident in ids else 'not_selected',
                'functional_acceptance': False,
            }
            for ident, title, deps, _ in APPS
        ]
        self.save()
        self.target()
        self.validate_shadows()
        selected_packages = app_selection(ids)
        for package in selected_packages:
            if forbidden(package):
                raise RuntimeError('Paket sesi non-XFCE tidak diizinkan: ' + package)

        if not original_rpm and not self.base_already_installed():
            self.validate_theme()

        repaired = self.ensure_dnf5_readable()
        self.report['dnf5_sysimage_permissions_repaired'] = repaired

        verified_local_rpms = []
        if original_rpm and not self.base_already_installed():
            verified_rpm_path = core.validate_original(self.journal, original_rpm)
            verified_local_rpms.append(verified_rpm_path)

        before = core.installed_inventory(self.journal)
        core.write_json(self.journal.directory / 'rpm-before.json', before)
        installed_names = {k.rsplit('.', 1)[0] for k in before}
        self.notify(f'Inventaris sistem tercatat: {len(installed_names)} paket RPM terpasang.')

        dnf_targets = []
        extra_repos = []
        base_installed = BASE_RPM_PACKAGE in installed_names and self.base_already_installed()
        if base_installed:
            self.notify('Basis RAPort OS (raport-os-desktop 1.0.1) sudah terpasang & utuh; melewati pemasangan ulang RPM basis.')
            if 'unity-gtk3-module' not in installed_names:
                dnf_targets.append('unity-gtk3-module')
        elif original_rpm:
            if LEGACY_BASE_RPM_PACKAGE in installed_names:
                self.notify(
                    'Mendeteksi paket generasi sebelumnya (desert-original-evaluation 0.5.0); '
                    'DNF5 akan meng-upgrade otomatis ke raport-os-desktop 1.0.1.'
                )
            rpm_resolved = str((verified_local_rpms[0] if verified_local_rpms else Path(original_rpm)).resolve())
            if not verified_local_rpms:
                verified_local_rpms.append(Path(rpm_resolved))
            for installed_pkg in (LEGACY_BASE_RPM_PACKAGE, BASE_RPM_PACKAGE):
                if installed_pkg not in installed_names:
                    continue
                type_conflicts = rpm_directory_type_conflicts(installed_pkg, rpm_resolved)
                self.report.setdefault('directory_type_conflicts', {})[installed_pkg] = type_conflicts[:50]
                if type_conflicts:
                    raise RuntimeError(
                        f'RPM basis tidak dapat meng-upgrade {installed_pkg}: {len(type_conflicts)} jalur berubah '
                        'tipe direktori <-> symlink/berkas (contoh: ' + ', '.join(type_conflicts[:3]) + '). '
                        'Gunakan paket RAPort OS GUI Installer versi terbaru.'
                    )
            self.notify('Pemeriksaan pra-transaksi: tidak ada konflik tipe direktori/symlink terhadap paket terpasang.')
            dnf_targets.append(rpm_resolved)
            if 'openh264' not in installed_names:
                dnf_targets.append('openh264')
                if any(p.is_file() for p in CISCO_REPO_PATHS):
                    extra_repos.append('fedora-cisco-openh264')
            if 'unity-gtk3-module' not in installed_names:
                dnf_targets.append('unity-gtk3-module')
        else:
            self.validate_theme()

        already_present = [p for p in selected_packages if p in installed_names]
        missing_selected = [p for p in selected_packages if p not in installed_names]
        if already_present:
            self.notify('Aplikasi pilihan yang sudah terpasang di laptop (dilewati dari unduhan ulang): ' + ', '.join(already_present))
        dnf_targets.extend(missing_selected)

        use_sys_tmp = False
        try:
            use_sys_tmp = (self.home.resolve() == Path.home().resolve())
        except Exception:
            use_sys_tmp = False
        stored = create_stored_transaction_dir(self.journal.directory, use_system_tmp=use_sys_tmp)

        rows, hashes = [], {}
        stored_path = None
        if dnf_targets:
            self.command(
                ['/usr/bin/dnf5', *options(extra_repos), '--assumeyes', 'install', '--no-allow-downgrade',
                 '--store=' + str(stored), *dnf_targets],
                timeout=1800,
            )
            if (stored / 'transaction.json').is_file():
                staged_locals = stage_commandline_rpms(
                    stored,
                    local_rpm_paths=verified_local_rpms,
                    run_fn=lambda a: self.command(a, check=False, stream_output=False),
                )
                if staged_locals:
                    self.notify('Menyalin paket RPM lokal ke transaksi tersimpan DNF5: ' + ', '.join(staged_locals))
                shutil.copyfile(stored / 'transaction.json', self.journal.directory / 'transaction.json')
                os.chmod(self.journal.directory / 'transaction.json', 0o600)
                rows = inspect_transaction(stored, require_package_files=True)
                if rows:
                    hashes = tree_digest(stored)
                    stored_path = str(stored)
            if not rows:
                if stored.exists() and stored.parent != self.journal.directory:
                    shutil.rmtree(stored, ignore_errors=True)
                self.notify('DNF5 melaporkan semua target paket sudah terpenuhi (Nothing to do).')
        else:
            if stored.exists() and stored.parent != self.journal.directory:
                shutil.rmtree(stored, ignore_errors=True)
            self.notify('Semua paket basis & pilihan sudah terpasang; siap menerapkan profil penuh desktop RAPort OS.')

        self.prepared = {
            'selected': list(ids),
            'packages': dnf_targets,
            'extra_repos': extra_repos,
            'already_installed_selected': already_present,
            'before': before,
            'stored': stored_path,
            'stored_hashes': hashes,
            'resolved_transaction': rows,
            'original_rpm': str(original_rpm) if (original_rpm and not base_installed) else None,
        }
        self.report.update(
            status='rencana_siap_belum_dipasang',
            plan=self.prepared,
            mandatory_theme_status='will_verify_after_RPM' if self.prepared['original_rpm'] else 'original_theme_files_verified',
        )
        self.save()
        return self.prepared

    def _xfconf_get(self, channel, prop):
        r = self.command(['/usr/bin/xfconf-query', '-c', channel, '-p', prop], check=False, stream_output=False)
        if r['returncode'] != 0:
            return False, None
        return True, r['stdout'].rstrip('\n')

    def _xfconf_set(self, channel, prop, ptype, value, existed=True):
        argv = ['/usr/bin/xfconf-query', '-c', channel, '-p', prop]
        if not existed:
            argv += ['-n', '-t', ptype]
        argv += ['-s', str(value)]
        r = self.command(argv, check=False)
        if r['returncode'] != 0 and existed:
            self.command(['/usr/bin/xfconf-query', '-c', channel, '-p', prop, '-n', '-t', ptype, '-s', str(value)])

    def _discover_wallpaper_targets(self):
        wallpaper = '/usr/share/backgrounds/RAPort-v1.jpg'
        if not Path(wallpaper).is_file():
            wallpaper = '/usr/share/backgrounds/DESERT-v1.jpg'
        if not Path(wallpaper).is_file():
            wallpaper = '/usr/share/backgrounds/DESERT-default.jpg'
        if not Path(wallpaper).is_file():
            return []
        listed = self.command(['/usr/bin/xfconf-query', '-c', 'xfce4-desktop', '-l'], check=False, stream_output=False)
        existing_props = set(listed['stdout'].splitlines()) if listed['returncode'] == 0 else set()
        last_images = {p for p in existing_props if p.endswith('/last-image')}
        if not last_images:
            last_images.update(f'/backdrop/screen0/monitor0/workspace{w}/last-image' for w in range(4))
        xr = self.command(['/usr/bin/xrandr', '--query'], check=False, stream_output=False)
        if xr['returncode'] == 0:
            for mon in re.findall(r'^([A-Za-z0-9_-]+)\s+connected', xr['stdout'], re.M):
                for w in range(4):
                    last_images.add(f'/backdrop/screen0/monitor{mon}/workspace{w}/last-image')
        targets = []
        for p in sorted(last_images):
            prefix = p.rsplit('/', 1)[0]
            targets.append(('xfce4-desktop', p, 'string', wallpaper))
            targets.append(('xfce4-desktop', prefix + '/image-style', 'int', '5'))
        return targets

    def _adapt_docklike_rc(self, raw_bytes):
        """Ensure Docklike dock pins include Firefox as well if installed alongside Chromium."""
        text = raw_bytes.decode('utf-8', 'replace')
        has_firefox = any(
            Path(p).is_file()
            for p in ('/usr/share/applications/org.mozilla.firefox.desktop', '/usr/share/applications/firefox.desktop')
        )
        if has_firefox and 'firefox' not in text:
            pin_id = 'org.mozilla.firefox' if Path('/usr/share/applications/org.mozilla.firefox.desktop').is_file() else 'firefox'
            text = text.replace('pinned=thunar;chromium;', f'pinned=thunar;chromium;{pin_id};')
        return text.encode('utf-8')

    def _sync_gsettings_and_xfsettingsd(self):
        """Sync GSettings for GTK4/portal apps and ensure xfsettingsd broadcasts RAPort-Dark on X11."""
        if Path('/usr/bin/gsettings').is_file():
            for key, val in (
                ('gtk-theme', 'RAPort-Dark'),
                ('icon-theme', 'RAPort-Dark'),
                ('cursor-theme', 'RAPort-White'),
                ('color-scheme', 'prefer-dark'),
            ):
                self.command(
                    ['/usr/bin/gsettings', 'set', 'org.gnome.desktop.interface', key, val],
                    check=False, stream_output=False,
                )
        if Path('/usr/bin/xfsettingsd').is_file() and Path('/usr/bin/pgrep').is_file():
            running = subprocess.run(
                ['/usr/bin/pgrep', '-u', str(os.getuid()), '-x', 'xfsettingsd'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
            )
            if running.returncode != 0:
                subprocess.Popen(
                    ['/usr/bin/xfsettingsd', '--no-daemon'],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    start_new_session=True, umask=0o022,
                )
                time.sleep(0.4)

    def _start_live_session_daemons(self):
        """Start rounded-glass compositor (`desert-picom`) and XInput2 Super-key daemon (`raport-super-key`)."""
        if Path('/usr/local/bin/desert-picom').is_file():
            subprocess.Popen(
                ['/usr/local/bin/desert-picom'],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True, umask=0o022,
            )
        if Path('/usr/local/bin/raport-super-key').is_file():
            if Path('/usr/bin/pkill').is_file():
                subprocess.run(
                    ['/usr/bin/pkill', '-u', str(os.getuid()), '-x', 'raport-super-key'],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
                )
                time.sleep(0.15)
            subprocess.Popen(
                ['/usr/local/bin/raport-super-key'],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True, umask=0o022,
            )

    def _wait_panel_stopped(self, max_wait=2.0):
        if not Path('/usr/bin/pgrep').is_file():
            time.sleep(0.3)
            return
        deadline = time.monotonic() + max_wait
        while time.monotonic() < deadline:
            r = subprocess.run(
                ['/usr/bin/pgrep', '-u', str(os.getuid()), '-x', 'xfce4-panel'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
            )
            if r.returncode != 0:
                return
            time.sleep(0.1)

    def _start_clean_panel(self):
        if not Path('/usr/bin/xfce4-panel').is_file():
            return
        env = {**os.environ, 'GTK_MODULES': 'gail:atk-bridge', 'RAPORT_BRAND_UI': '1'}
        env.pop('UBUNTU_MENUPROXY', None)
        subprocess.Popen(
            ['/usr/bin/xfce4-panel', '--disable-wm-check'],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True, umask=0o022, env=env,
        )
        if Path('/usr/bin/pgrep').is_file():
            time.sleep(0.6)
            r = subprocess.run(
                ['/usr/bin/pgrep', '-u', str(os.getuid()), '-x', 'xfce4-panel'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
            )
            if r.returncode != 0:
                subprocess.Popen(
                    ['/usr/bin/xfce4-panel', '--disable-wm-check'],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    start_new_session=True, umask=0o022, env=env,
                )

    def apply_theme(self):
        """Apply mandatory RAPort OS theme; when /opt/desert-compat/profile exists, apply full RAPort OS 3-panel desktop."""
        self.notify('Memverifikasi keutuhan berkas paket Desktop RAPort OS yang terpasang...')
        self.validate_theme()
        if not PROFILE_ROOT.is_dir():
            # Minimal fallback / unit-test path when /opt/desert-compat/profile is not mounted.
            entries = []
            for channel, prop, desired in BASE_SETTINGS:
                r = self.command(['/usr/bin/xfconf-query', '-c', channel, '-p', prop])
                old = r['stdout'].rstrip('\n')
                if '\n' in old:
                    raise RuntimeError('Unexpected non-scalar XFCE theme property')
                entries.append({'channel': channel, 'property': prop, 'before': old, 'applied': desired, 'written': False})
            core.write_json(self.journal.directory / 'theme-backup.json', {'schema': 1, 'entries': entries})
            try:
                for row in entries:
                    row['write_started'] = True
                    core.write_json(self.journal.directory / 'theme-backup.json', {'schema': 1, 'entries': entries})
                    self.command(['/usr/bin/xfconf-query', '-c', row['channel'], '-p', row['property'], '-s', row['applied']])
                    row['written'] = True
                    core.write_json(self.journal.directory / 'theme-backup.json', {'schema': 1, 'entries': entries})
                for row in entries:
                    current = self.command(['/usr/bin/xfconf-query', '-c', row['channel'], '-p', row['property']])
                    if current['stdout'].rstrip('\n') != row['applied']:
                        raise RuntimeError('XFCE did not retain the mandatory RAPort OS theme value')
            except Exception:
                self.restore_theme(self.journal.directory)
                raise
            return {'status': 'applied_and_xfconf_readback_verified', 'settings': entries, 'full_desktop_profile_applied': False}

        # Full RAPort OS desktop setup across all Fedora 45+ XFCE X11 laptops.
        self.notify('Menyiapkan font, ikon RAPort-Dark, kompositor sudut membulat, tombol Super, dan tata letak 3-Panel RAPort OS...')
        if Path('/usr/bin/fc-cache').is_file() and Path('/usr/share/fonts/truetype/DESERT').is_dir():
            self.command(['/usr/bin/fc-cache', '-f', '/usr/share/fonts/truetype/DESERT'], check=False)

        all_settings = list(RAPORT_XFCONF_SETTINGS) + self._discover_wallpaper_targets()
        entries = []
        for channel, prop, ptype, desired in all_settings:
            existed, old = self._xfconf_get(channel, prop)
            if old is not None and '\n' in old:
                continue
            entries.append({
                'channel': channel,
                'property': prop,
                'type': ptype,
                'existed': existed,
                'before': old,
                'applied': str(desired),
                'written': False,
            })

        # Snapshot static files, generated configs, autostarts & panel XML before modifying anything.
        file_backups = []
        tracked_rels = (
            list(STATIC_PROFILE_RELPATHS)
            + list(GENERATED_USER_FILES.keys())
            + [
                '.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml',
                '.config/xfce4/xinitrc',
            ]
        )
        for rel in tracked_rels:
            dst = core.safe_path(self.home, rel)
            if dst.exists() and not dst.is_file():
                raise RuntimeError('Path konfigurasi bukan file biasa: ' + str(dst))
            file_backups.append({
                'relpath': rel,
                'existed': dst.is_file(),
                'before_b64': base64.b64encode(dst.read_bytes()).decode() if dst.is_file() else None,
                'mode': stat.S_IMODE(dst.stat().st_mode) if dst.is_file() else None,
                'applied_sha256': None,
            })

        backup_doc = {
            'schema': 2,
            'entries': entries,
            'files': file_backups,
            'sanitized_desktop_files': [],
            'identity_applied': False,
            'panel_applied': False,
            'daemons_started': False,
        }
        core.write_json(self.journal.directory / 'theme-backup.json', backup_doc)

        try:
            backup_by_rel = {f['relpath']: f for f in file_backups}

            # 1. Copy static RAPort OS RC & launcher files (docklike, wckbuttons, skippy-xd, helpers, default panel).
            for rel in STATIC_PROFILE_RELPATHS:
                src = PROFILE_ROOT / rel
                if not src.is_file() or src.is_symlink():
                    continue
                data = src.read_bytes()
                if src.suffix in {'.xml', '.rc', '.desktop', '.css', '.ini'}:
                    data = data.replace(b'/home/compat', str(self.home).encode()).replace(b'/home/desert', str(self.home).encode())
                if rel.endswith('docklike-19.rc'):
                    data = self._adapt_docklike_rc(data)
                dst = core.safe_path(self.home, rel)
                core.atomic(dst, data, mode=0o644)
                backup_by_rel[rel]['applied_sha256'] = hashlib.sha256(data).hexdigest()

            # 2. Write GTK3 settings.ini, R menu config, Control Center config & Super/Picom XDG autostarts.
            for rel, (fmode, body) in GENERATED_USER_FILES.items():
                data = body.encode('utf-8')
                dst = core.safe_path(self.home, rel)
                core.atomic(dst, data, mode=fmode)
                backup_by_rel[rel]['applied_sha256'] = hashlib.sha256(data).hexdigest()

            # 3. Configure Global Menu & RAPort UI branding session wrapper for next XFCE login.
            xinit_dst = core.safe_path(self.home, '.config/xfce4/xinitrc')
            if Path('/etc/xdg/xfce4/xinitrc').is_file() and (
                not xinit_dst.exists()
                or xinit_dst.read_text(errors='replace') in {GLOBALMENU_XINITRC, LEGACY_GLOBALMENU_XINITRC}
            ):
                data = GLOBALMENU_XINITRC.encode()
                core.atomic(xinit_dst, data, mode=0o755)
                backup_by_rel['.config/xfce4/xinitrc']['applied_sha256'] = hashlib.sha256(data).hexdigest()

            core.write_json(self.journal.directory / 'theme-backup.json', backup_doc)

            # 4. Apply all XFCE theme, icon, cursor, font, XFWM4, notifyd & wallpaper settings via xfconf-query FIRST
            # and sync GSettings + xfsettingsd so IconThemeName=RAPort-Dark is broadcast live on X11.
            self.notify('Menerapkan tema RAPort-Dark, ikon vektor tajam, kursor, dekorasi XFWM4, dan wallpaper RAPort OS...')
            for row in entries:
                row['write_started'] = True
                self._xfconf_set(row['channel'], row['property'], row['type'], row['applied'], existed=row['existed'])
                row['written'] = True
            core.write_json(self.journal.directory / 'theme-backup.json', backup_doc)

            for channel, prop, expected_val in BASE_SETTINGS:
                ok, current = self._xfconf_get(channel, prop)
                if not ok or current != expected_val:
                    raise RuntimeError(f'XFCE tidak menyimpan properti wajib RAPort OS: {channel} {prop}')

            self._sync_gsettings_and_xfsettingsd()

            if Path('/usr/bin/xfdesktop').is_file():
                self.command(['/usr/bin/xfdesktop', '--reload'], check=False)

            # 5. Rollback any legacy 0.5.0 absolute-path desktop overrides, sanitize stale ~/.local/share/applications
            # entries, and apply themed-stem XDG application identity & Docklike pin resolution.
            if Path('/usr/bin/desert-application-identity').is_file():
                self.notify('Menyelaraskan ikon aplikasi di App Grid & pin Docklike menggunakan nama tema standar...')
                prior_id = self.home / '.local/state/desert-application-identity/transaction.json'
                if prior_id.is_file():
                    self.command(['/usr/bin/desert-application-identity', '--rollback', '--force'], check=False)
                backup_doc['sanitized_desktop_files'] = sanitize_user_desktop_icons(self.home)
                id_res = self.command(
                    ['/usr/bin/desert-application-identity', '--apply', '--output',
                     str(self.journal.directory / 'application-identity-plan.json')],
                    timeout=120, check=False,
                )
                backup_doc['identity_applied'] = (id_res['returncode'] == 0)
                core.write_json(self.journal.directory / 'theme-backup.json', backup_doc)
            else:
                backup_doc['sanitized_desktop_files'] = sanitize_user_desktop_icons(self.home)
                core.write_json(self.journal.directory / 'theme-backup.json', backup_doc)

            # 6. Apply harmonious 3-panel RAPort OS layout (Top Bar with Control Center + DateTime at top-right,
            # Bottom-Left Overview+Weather pill, Bottom-Center Unified Docklike + App Grid; bottom-right cleared!).
            panel_src = PROFILE_ROOT / '.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml'
            if panel_src.is_file():
                width, height = detect_screen_geometry(lambda a: self.command(a, check=False, stream_output=False))
                self.notify(f'Menerapkan tata letak harmonis 3-panel RAPort OS untuk resolusi layar {width}x{height}...')
                panel_cmds = build_panel_xfconf_commands(panel_src, width=width, height=height)
                if Path('/usr/bin/xfce4-panel').is_file():
                    self.command(['/usr/bin/xfce4-panel', '--quit'], check=False)
                    self._wait_panel_stopped()
                self.command(['/usr/bin/xfconf-query', '-c', 'xfce4-panel', '-p', '/', '-r', '-R'], check=False)
                for pcmd in panel_cmds:
                    self.command(pcmd, check=False, stream_output=False)
                backup_doc['panel_applied'] = True
                panel_dst = core.safe_path(self.home, '.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml')
                if panel_dst.is_file():
                    backup_by_rel['.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml']['applied_sha256'] = hashlib.sha256(panel_dst.read_bytes()).hexdigest()
                core.write_json(self.journal.directory / 'theme-backup.json', backup_doc)
                self._start_clean_panel()

            # 7. Launch live rounded-glass compositor & Super-key App Grid daemon immediately!
            self._start_live_session_daemons()
            backup_doc['daemons_started'] = True
            core.write_json(self.journal.directory / 'theme-backup.json', backup_doc)
            self.notify('Desktop RAPort OS 1.0.1 berhasil diterapkan penuh!')
        except Exception:
            self.restore_theme(self.journal.directory, force=True)
            raise

        return {
            'status': 'applied_full_raport_os_desktop_and_verified',
            'settings_count': len(entries),
            'full_desktop_profile_applied': True,
            'panel_applied': backup_doc['panel_applied'],
            'application_identity_applied': backup_doc['identity_applied'],
            'daemons_started': backup_doc['daemons_started'],
        }

    def restore_theme(self, source, force=False):
        source = Path(source)
        if source.parent != self.journal.directory.parent or source.is_symlink():
            raise ValueError('Restore must reference a run in this user state directory')
        p = source / 'theme-backup.json'
        if p.is_symlink():
            raise ValueError('Symlinked theme backup')
        doc = json.loads(p.read_text())
        schema = doc.get('schema', 1)

        if schema == 1:
            rows = doc['entries']
            expected = {(c, prop): v for c, prop, v in BASE_SETTINGS}
            if len(rows) != len(expected) or len({(r['channel'], r['property']) for r in rows}) != len(expected):
                raise ValueError('Invalid theme backup entries')
            todo = []
            for row in rows:
                key = (row['channel'], row['property'])
                if key not in expected or row['applied'] != expected[key] or not isinstance(row['before'], str) or '\n' in row['before']:
                    raise ValueError('Invalid backup value')
                current = self.command(['/usr/bin/xfconf-query', '-c', key[0], '-p', key[1]])['stdout'].rstrip('\n')
                if current == row['before']:
                    continue
                if not force and (not row.get('write_started') or current != row['applied']):
                    raise RuntimeError('Edit tema pengguna dilindungi; tidak menimpa: ' + row['property'])
                todo.append(row)
            for row in reversed(todo):
                self.command(['/usr/bin/xfconf-query', '-c', row['channel'], '-p', row['property'], '-s', row['before']])
            self.report['theme_restore'] = {'restored_properties': len(todo), 'packages_removed': False}
            self.save()
            return len(todo)

        if schema != 2:
            raise ValueError('Unsupported theme backup schema')

        if doc.get('daemons_started') and Path('/usr/bin/pkill').is_file():
            for proc_name in ('raport-super-key', 'picom'):
                subprocess.run(
                    ['/usr/bin/pkill', '-u', str(os.getuid()), '-x', proc_name],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
                )

        rows = doc.get('entries', [])
        for row in rows:
            if row.get('channel') not in ALLOWED_RESTORE_CHANNELS or not str(row.get('property', '')).startswith('/'):
                raise ValueError('Invalid backup channel/property')
        restored = 0
        for row in reversed(rows):
            if not row.get('write_started'):
                continue
            existed_now, current = self._xfconf_get(row['channel'], row['property'])
            if row.get('existed'):
                if current == row['before']:
                    continue
                if not force and existed_now and current != row['applied']:
                    continue
                self._xfconf_set(row['channel'], row['property'], row.get('type', 'string'), row['before'], existed=existed_now)
                restored += 1
            elif existed_now:
                if not force and current != row['applied']:
                    continue
                self.command(['/usr/bin/xfconf-query', '-c', row['channel'], '-p', row['property'], '-r'], check=False)
                restored += 1

        if doc.get('identity_applied') and Path('/usr/bin/desert-application-identity').is_file():
            self.command(['/usr/bin/desert-application-identity', '--rollback', '--force'], check=False)

        for srow in reversed(doc.get('sanitized_desktop_files', [])):
            dst = core.safe_path(self.home, srow['relpath'])
            if srow.get('before_b64') is not None:
                core.atomic(dst, base64.b64decode(srow['before_b64']), mode=srow.get('mode') or 0o644)
                restored += 1

        panel_row = None
        for frow in doc.get('files', []):
            rel = frow['relpath']
            if rel == '.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml':
                panel_row = frow
                continue
            if frow.get('applied_sha256') is None and not force:
                continue
            dst = core.safe_path(self.home, rel)
            if frow['existed'] and frow.get('before_b64') is not None:
                core.atomic(dst, base64.b64decode(frow['before_b64']), mode=frow.get('mode') or 0o644)
                restored += 1
            elif dst.is_file():
                dst.unlink()
                restored += 1

        if doc.get('panel_applied') and panel_row is not None:
            if Path('/usr/bin/xfce4-panel').is_file():
                self.command(['/usr/bin/xfce4-panel', '--quit'], check=False)
                self._wait_panel_stopped()
            self.command(['/usr/bin/xfconf-query', '-c', 'xfce4-panel', '-p', '/', '-r', '-R'], check=False)
            panel_dst = core.safe_path(self.home, panel_row['relpath'])
            if panel_row['existed'] and panel_row.get('before_b64') is not None:
                core.atomic(panel_dst, base64.b64decode(panel_row['before_b64']), mode=panel_row.get('mode') or 0o644)
                subprocess.run(['/usr/bin/pkill', '-u', str(os.getuid()), '-x', 'xfconfd'], check=False)
            self._start_clean_panel()
        if Path('/usr/bin/xfdesktop').is_file():
            self.command(['/usr/bin/xfdesktop', '--reload'], check=False)

        self.report['theme_restore'] = {'restored_properties': restored, 'packages_removed': False}
        self.save()
        return restored

    def install(self, consent=False):
        if not consent or not self.prepared:
            raise RuntimeError('Rencana dan persetujuan GUI wajib')
        self.target()
        plan = self.prepared
        if core.installed_inventory(self.journal) != plan['before']:
            self.prepared = None
            raise RuntimeError('Inventaris paket berubah sejak rencana dibuat; klik "1. Periksa & buat rencana" lagi')
        if plan['stored']:
            stored_dir = Path(plan['stored'])
            if not stored_dir.is_dir() or stored_dir.is_symlink():
                self.prepared = None
                raise RuntimeError('Direktori transaksi tersimpan tidak ditemukan; klik "1. Periksa & buat rencana" lagi')
            st = os.lstat(stored_dir)
            if st.st_uid != os.getuid() or (st.st_mode & 0o022) != 0:
                self.prepared = None
                raise RuntimeError('Kepemilikan/izin direktori transaksi tersimpan tidak aman; rencana dibatalkan')
            if tree_digest(stored_dir) != plan['stored_hashes']:
                self.prepared = None
                raise RuntimeError('Stored transaction berubah; rencana dibatalkan')
        self.journal.event(
            'explicit_GUI_consent',
            selected=plan['selected'],
            stored_hashes=plan['stored_hashes'],
            single_DNF_assumeyes_after_review=True,
            normal_PolicyKit_required=True,
        )
        self.report['status'] = 'memasang_satu_transaksi_DNF'
        self.save()
        self.prepared = None
        replay_completed = False
        try:
            if plan['stored']:
                self.command(
                    ['/usr/bin/pkexec', '/usr/bin/dnf5', *options(plan.get('extra_repos')), '--assumeyes',
                     'replay', plan['stored']],
                    timeout=7200,
                )
                replay_completed = True
            self.report['theme'] = self.apply_theme()
            self.report['mandatory_theme_status'] = 'applied_verified_xfconf'
            after = core.installed_inventory(self.journal)
            for row in self.report['optional_apps']:
                if row['selected']:
                    found = {p: {k: v for k, v in after.items() if k.rsplit('.', 1)[0] == p} for p in row['packages']}
                    row.update(
                        installed_versions=found,
                        status='providers_installed' if all(found.values()) else 'missing_after_transaction',
                    )
            self.report['status'] = (
                'selesai_desktop_RAPort_OS_dan_aplikasi_pilihan_terpasang'
                if all(r['status'] in {'not_selected', 'providers_installed'} for r in self.report['optional_apps'])
                else 'finished_with_missing_packages'
            )
        finally:
            if plan.get('stored') and replay_completed:
                stored_cleanup = Path(plan['stored'])
                if stored_cleanup.exists() and stored_cleanup.parent != self.journal.directory:
                    shutil.rmtree(stored_cleanup, ignore_errors=True)
            after = core.installed_inventory(self.journal)
            core.write_json(self.journal.directory / 'rpm-after.json', after)
            for row in self.report['optional_apps']:
                if row['selected']:
                    row['final_package_presence'] = {
                        p: {k: v for k, v in after.items() if k.rsplit('.', 1)[0] == p}
                        for p in row['packages']
                    }
            delta = core.inventory_delta(plan['before'], after)
            core.write_json(self.journal.directory / 'rpm-delta.json', delta)
            self.report['unexpected_forbidden_additions'] = [
                k for k in delta['added'] if forbidden(k.rsplit('.', 1)[0])
            ]
            if self.report['unexpected_forbidden_additions']:
                self.report['status'] = 'policy_violation_inspect_logs_no_auto_removal'
            self.prepared = None
            self.save()

    def fail(self, error):
        previous = self.report['status']
        self.notify('[ERROR] ' + str(error))
        self.report.update(status='gagal_atau_dibatalkan_periksa_log', error=str(error), failed_stage=previous)
        for row in self.report['optional_apps']:
            if row['status'] == 'selected':
                row['status'] = 'not_installed_plan_or_transaction_failed'
        self.journal.event('GUI_operation_failed', error=str(error))
        self.save()
