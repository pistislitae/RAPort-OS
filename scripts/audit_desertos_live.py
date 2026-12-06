#!/usr/bin/env python3
"""Read-only reference audit of an existing DesertOS desktop. Python 3.9+, stdlib only.

Never installs packages, executes collected helpers, changes settings, logs out, or uploads.
Only a requested screenshot and audit output files are written. Review before sharing.
"""
import argparse
from collections import Counter
from urllib.parse import unquote, urlsplit
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile

VERSION = '1.0.0'
ALLOWED_PROBES = {'uname', 'glxinfo', 'eglinfo', 'vulkaninfo', 'nvidia-smi', 'xrandr', 'xprop', 'xfconf-query', 'gdbus', 'systemctl', 'systemd-detect-virt', 'fc-list', 'dpkg-query', 'rpm', 'loginctl', 'readelf', 'xfce4-screenshooter'}
TEXT_SUFFIXES = {'.py', '.c', '.h', '.cpp', '.vala', '.vapi', '.js', '.ts', '.html', '.css', '.scss', '.xml', '.desktop', '.conf', '.ini', '.rc', '.json', '.toml', '.yaml', '.yml', '.sh', '.txt', '.md', '.svg', '.theme', '.service', '.timer', '.cfg', '.qss'}
SOURCE_SUFFIXES = {'.py', '.c', '.h', '.cpp', '.vala', '.vapi', '.js', '.ts', '.rs', '.go'}
MEDIA_SUFFIXES = {'.mp4', '.mkv', '.webm', '.mov', '.avi', '.ogg', '.mp3', '.wav'}
LICENSE_NAMES = {'copyright', 'license', 'licence', 'copying', 'authors', 'notice'}
BUILD_NAMES = {'meson.build', 'meson_options.txt', 'Makefile', 'CMakeLists.txt', 'configure.ac', 'Cargo.toml', 'go.mod'}
SKIP_PARTS = {'.git', '__pycache__', '.cache', 'node_modules', 'clipman', 'sessions', 'keyrings', 'chromium', 'firefox'}
HELPERS = {'video-wallpapers', 'xwinwrap', 'picom', 'cortile', 'widget'}
FEATURE_TERMS = {
    'global_menu': ['globalmenu', 'global-menu', 'appmenu', 'dbusmenu'],
    'weather': ['weather'], 'accent_theme': ['theme-daemon', 'theme-update'],
    'control_center': ['controlcenter', 'control-center'],
    'datetime': ['datetime', 'calendar'], 'menu_launcher': ['desertmenu', 'desert-menu', 'desertapp', 'desert-app'],
    'compositor': ['picom', 'compton', 'desert.conf'],
    'video_wallpaper': ['video-wallpapers', 'xwinwrap'],
    'workspaces_corners': ['dynamic-workspaces', 'corners'],
    'dock_window_controls': ['docklike', 'windowck', 'wckbuttons'],
    'tiling': ['cortile'], 'login': ['lightdm', 'greeter', 'sddm'],
}


def clean_text(text, home=None):
    """Best-effort redaction, NOT a promise that arbitrary files contain no private data."""
    home = str(home if home is not None else Path.home())
    if len(home) > 1:
        text = text.replace(home, '~')
    text = re.sub(r'/home/[^/\s\"<>]+', '/home/USER', text)
    text = re.sub(r'/run/user/\d+', '/run/user/UID', text)
    text = re.sub(r'(?i)\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})', '[REDACTED_TOKEN]', text)
    text = re.sub(r'(?i)(\b(?:password|passwd|api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|authorization|autologin-user|greeter-hide-users)\b\s*[=:]\s*)[^\n]+', r'\1[REDACTED]', text)
    text = re.sub(r'''(?i)(["'](?:password|passwd|api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret)["']\s*:\s*["'])([^"'\n]*)(["'])''', r'\1[REDACTED]\3', text)
    text = re.sub(r'(?i)(Bearer\s+)[A-Za-z0-9._~+/-]+', r'\1[REDACTED]', text)
    text = re.sub(r'(?i)(https?://)[^\s/@]+:[^\s/@]+@', r'\1[REDACTED]@', text)
    text = re.sub(r'(?i)([?&](?:key|token|api_key|apikey|secret|password|id)=)[^&\s\"<>]+', r'\1[REDACTED]', text)
    text = re.sub(r'[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}', '[REDACTED_EMAIL]', text, flags=re.I)
    return text


def executable(name):
    # Do not resolve a user's PATH, where a custom helper could shadow a diagnostic.
    for directory in ('/usr/bin', '/bin', '/usr/sbin', '/sbin'):
        path = Path(directory) / name
        if path.is_file() and os.access(str(path), os.X_OK):
            return str(path)
    return None


def probe(argv, timeout=20, output_limit=2 * 1024**2):
    if not argv or argv[0] not in ALLOWED_PROBES:
        return {'status': 'blocked', 'command': argv, 'reason': 'Not a permitted diagnostic'}
    tool = executable(argv[0])
    if not tool:
        return {'status': 'unavailable', 'command': argv}
    environment = os.environ.copy()
    environment['LC_ALL'] = 'C'
    environment['LANG'] = 'C'
    try:
        # Temp files avoid unbounded in-memory capture. No shell and no collected ELF is used.
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            process = subprocess.Popen([tool, *argv[1:]], stdout=stdout, stderr=stderr, env=environment, start_new_session=True)
            timed_out = False
            try:
                code = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                import signal
                timed_out = True
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                code = process.wait()
            stdout.seek(0); stderr.seek(0)
            out = stdout.read(output_limit + 1)
            err = stderr.read(min(output_limit, 65536) + 1)
        return {'status': 'timeout' if timed_out else ('ok' if code == 0 else 'command_failed'),
                'command': argv, 'exit_code': code,
                'stdout': clean_text(out[:output_limit].decode('utf-8', errors='replace')),
                'stderr': clean_text(err[:65536].decode('utf-8', errors='replace')),
                'truncated': len(out) > output_limit or len(err) > 65536}
    except OSError as error:
        return {'status': 'error', 'command': argv, 'error': clean_text(str(error))}


def permitted_user_file(path):
    if any(part.lower() in SKIP_PARTS or any(word in part.lower() for word in ('history', 'recent', 'clipboard')) for part in path.parts):
        return False
    return path.suffix.lower() in TEXT_SUFFIXES or path.name in {'settings', 'config', 'gtkrc', 'gtkrc-2.0'}


class Audit:
    def __init__(self, staging, assets=False, budget_mib=192):
        self.root = Path(staging)
        self.assets = assets
        self.budget = budget_mib * 1024**2
        self.total = 0
        self.files = []
        self.elf = []
        self.seen = set()
        self.inventory_limit = 120000
        self.notes = []

    def save_json(self, name, value):
        destination = self.root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf-8')

    def add(self, path, category, user=False):
        path = Path(path)
        source = str(path)
        if source in self.seen or len(self.files) >= self.inventory_limit:
            return
        self.seen.add(source)
        display = clean_text(source)
        if path.suffix.lower() in {'.pem', '.key', '.p12', '.pfx'} or path.name.lower() in {'keys.conf', 'passwd', 'shadow', 'gshadow', 'machine-id', 'secret', 'secrets'}:
            self.files.append({'path': display, 'category': category, 'status': 'excluded_credential_file'})
            return
        row = {'path': display, 'category': category}
        try:
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                row.update(status='symlink_inventory_only', target=clean_text(os.readlink(path)))
                self.files.append(row)
                return
            if not stat.S_ISREG(info.st_mode):
                row['status'] = 'not_regular_file'
                self.files.append(row)
                return
            row['size'] = info.st_size
            is_media = path.suffix.lower() in MEDIA_SUFFIXES
            broad_asset = category in {'icons', 'fonts', 'wallpapers', 'other_themes'}
            if is_media or (broad_asset and not self.assets and path.name != 'index.theme'):
                row['status'] = 'inventory_only_media' if is_media else 'inventory_only_asset'
            elif user and not permitted_user_file(path):
                row['status'] = 'excluded_user_data'
            elif info.st_size > 24 * 1024**2:
                row['status'] = 'inventory_only_file_limit_24MiB'
            elif self.total + info.st_size > self.budget:
                row['status'] = 'inventory_only_total_budget'
            else:
                flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
                descriptor = os.open(str(path), flags)
                with os.fdopen(descriptor, 'rb') as stream:
                    current = os.fstat(stream.fileno())
                    if not stat.S_ISREG(current.st_mode) or current.st_ino != info.st_ino or current.st_dev != info.st_dev:
                        raise OSError('File changed while collecting')
                    data = stream.read(24 * 1024**2 + 1)
                if len(data) > 24 * 1024**2:
                    raise OSError('File grew beyond individual size limit')
                is_elf = data.startswith(b'\x7fELF')
                is_text = not is_elf and b'\x00' not in data and (path.suffix.lower() in TEXT_SUFFIXES or (path.name.lower() in LICENSE_NAMES or path.name in BUILD_NAMES) or data.startswith(b'#!') or category in {'config', 'user_config', 'package_metadata'})
                if user and not is_text:
                    row['status'] = 'excluded_nontext_user_config'
                    self.files.append(row)
                    return
                row['sha256_original'] = hashlib.sha256(data).hexdigest()
                if is_text:
                    data = clean_text(data.decode('utf-8', errors='replace')).encode('utf-8')
                row['text_redaction_attempted'] = is_text
                row['sha256_collected'] = hashlib.sha256(data).hexdigest()
                label = display.lstrip('/').replace('~', 'USER_HOME')
                dest = self.root / 'files' / label
                if not dest.resolve().is_relative_to(self.root.resolve()):
                    raise OSError('Unsafe destination')
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                dest.chmod(0o600)
                row['archive_path'] = str(dest.relative_to(self.root))
                row['status'] = 'collected'
                self.total += len(data)
                if is_elf:
                    analysis = probe(['readelf', '-h', '-d', '--version-info', '--dyn-syms', '--wide', str(path)], timeout=15, output_limit=1024**2)
                    # Omit full strings: they may embed API tokens. readelf is static parsing only.
                    needed = sorted(set(re.findall(r'\(NEEDED\).*?\[(.*?)\]', analysis.get('stdout', ''))))
                    self.elf.append({'path': display, 'needed': needed, 'readelf': analysis,
                                     'no_execution': True, 'warning': 'No NEEDED entries does not prove no dependencies or compatibility'})
        except (OSError, ValueError) as error:
            row['status'] = 'unreadable_or_changed'
            row['error'] = clean_text(str(error))
        self.files.append(row)

    def tree(self, root, category, user=False):
        root = Path(root)
        if not root.exists() and not root.is_symlink():
            self.notes.append({'path': clean_text(str(root)), 'status': 'not_present'})
            return
        if root.is_symlink() or not root.is_dir():
            self.add(root, category, user)
            return
        def error_handler(error):
            self.notes.append({'path': clean_text(str(getattr(error, 'filename', root))), 'status': 'unreadable_directory'})
        for directory, directories, files in os.walk(root, followlinks=False, onerror=error_handler):
            if len(self.files) >= self.inventory_limit:
                self.notes.append({'status': 'inventory_limit_reached', 'limit': self.inventory_limit})
                break
            directories[:] = sorted(d for d in directories if d.lower() not in SKIP_PARTS)
            # Record but do not follow directory symlinks.
            for d in list(directories):
                p = Path(directory) / d
                if p.is_symlink():
                    self.add(p, category, user)
                    directories.remove(d)
            for name in sorted(files):
                p = Path(directory) / name
                if not user or permitted_user_file(p):
                    self.add(p, category, user)

    def system_files(self):
        print('1/6 Mengumpulkan plugin, helper, resource dan konfigurasi sistem...', flush=True)
        for directory in ('/usr/local/bin', '/usr/bin', '/usr/local/sbin'):
            root = Path(directory)
            if root.is_dir():
                for p in sorted(root.iterdir()):
                    if p.name.startswith('desert') or p.name in HELPERS:
                        self.add(p, 'helpers')
        for base in ('/usr/lib/x86_64-linux-gnu/xfce4/panel/plugins', '/usr/lib64/xfce4/panel/plugins', '/usr/lib/xfce4/panel/plugins'):
            self.tree(base, 'panel_plugins')
        for base in ('/usr/share/xfce4/panel/plugins', '/etc/xdg/xfce4', '/etc/xdg/picom', '/etc/picom', '/etc/lightdm', '/usr/share/lightdm/lightdm.conf.d', '/usr/share/xsessions', '/usr/share/wayland-sessions', '/usr/share/lightdm-gtk-greeter-settings', '/etc/xdg/xfdashboard', '/usr/share/xfdashboard', '/etc/xdg/cortile'):
            self.tree(base, 'config')
        for base in ('/usr/share', '/usr/lib', '/usr/local/lib', '/usr/share/doc', '/usr/share/licenses', '/usr/src', '/usr/local/src', '/opt'):
            root = Path(base)
            if root.is_dir():
                for p in sorted(root.iterdir()):
                    if any(x in p.name.lower() for x in ('desert', 'cortile', 'xwinwrap')):
                        self.tree(p, 'resources_and_sources')
        for base in ('/usr/share/lightdm-webkit/themes', '/usr/share/web-greeter/themes'):
            self.tree(base, 'login_resources')
        filters = [('/etc/xdg/autostart', ('desert', 'cortile', 'picom', 'video', 'widget', 'xwinwrap', 'appmenu', 'xfdashboard')),
                   ('/usr/share/applications', ('desert', 'cortile', 'picom', 'xfdashboard')),
                   ('/usr/share/glib-2.0/schemas', ('desert', 'xfce', 'appmenu')),
                   ('/etc/profile.d', ('desert', 'appmenu')),
                   ('/usr/share/dbus-1/services', ('desert', 'appmenu', 'registrar')),
                   ('/etc/systemd/system', ('desert', 'lightdm', 'display-manager', 'picom', 'cortile')),
                   ('/usr/lib/systemd/system', ('desert', 'lightdm', 'display-manager', 'picom', 'cortile')),
                   ('/var/lib/dpkg/info', ('desert', 'appmenu', 'cortile', 'picom'))]
        for base, terms in filters:
            root = Path(base)
            if root.is_dir():
                for p in sorted(root.iterdir()):
                    if any(term in p.name.lower() for term in terms):
                        # Maintainer scripts are data, never executed.
                        self.tree(p, 'package_metadata' if 'dpkg' in base else 'config')
        for base in ('/etc/environment', '/etc/default/keyboard', '/etc/xdg/gtk-3.0/settings.ini'):
            if Path(base).exists():
                self.add(base, 'config')
        for base, category in [('/usr/share/themes', 'themes'), ('/usr/share/icons', 'icons'), ('/usr/share/fonts', 'fonts'), ('/usr/local/share/fonts', 'fonts'), ('/usr/share/backgrounds', 'wallpapers'), ('/usr/share/wallpapers', 'wallpapers')]:
            root = Path(base)
            if root.is_dir():
                if category in {'fonts', 'wallpapers'}:
                    self.tree(root, category)
                else:
                    for p in sorted(root.iterdir()):
                        cat = category if 'desert' in p.name.lower() else ('other_themes' if category == 'themes' else 'icons')
                        self.tree(p, cat)
        self.tree('/etc/skel/.config/xfce4', 'default_user_config', user=True)

    def user_files(self, enabled):
        if not enabled:
            self.notes.append({'status': 'active_user_configs_disabled'})
            return
        print('2/6 Membaca konfigurasi desktop pengguna aktif (tanpa history/browser)...', flush=True)
        home = Path.home()
        for relative in ('.config/xfce4', '.config/picom', '.config/cortile', '.config/desert', '.config/xfdashboard', '.config/gtk-3.0', '.config/gtk-4.0'):
            self.tree(home / relative, 'user_config', user=True)
        for relative in ('.config/picom.conf', '.gtkrc-2.0'):
            p = home / relative
            if p.exists():
                self.add(p, 'user_config', user=True)
        auto = home / '.config/autostart'
        if auto.is_dir():
            for p in sorted(auto.glob('*.desktop')):
                if any(t in p.name.lower() for t in ('desert', 'picom', 'cortile', 'video', 'xwinwrap', 'widget', 'xfdashboard')):
                    self.add(p, 'user_config', user=True)
        for relative, category in (('.themes', 'other_themes'), ('.icons', 'icons'), ('.local/share/themes', 'other_themes'), ('.local/share/icons', 'icons')):
            self.tree(home / relative, category)

    def runtime(self):
        print('3/6 Memeriksa sesi, XFConf, D-Bus, GPU dan display manager...', flush=True)
        commands = {
            'kernel': ['uname', '-srmo'],
            'gpu_glx': ['glxinfo', '-B'],
            'gpu_egl': ['eglinfo', '-B'],
            'gpu_vulkan': ['vulkaninfo', '--summary'],
            'gpu_nvidia': ['nvidia-smi', '--query-gpu=name,driver_version,pstate', '--format=csv,noheader'],
            'display_outputs': ['xrandr', '--current'],
            'x11_root': ['xprop', '-root', '_NET_SUPPORTING_WM_CHECK', '_NET_NUMBER_OF_DESKTOPS', '_NET_CURRENT_DESKTOP', '_NET_DESKTOP_GEOMETRY'],
            'xsettings': ['xfconf-query', '-c', 'xsettings', '-lv'],
            'panel': ['xfconf-query', '-c', 'xfce4-panel', '-lv'],
            'desktop_wallpaper': ['xfconf-query', '-c', 'xfce4-desktop', '-lv'],
            'window_manager': ['xfconf-query', '-c', 'xfwm4', '-lv'],
            'keyboard_shortcuts': ['xfconf-query', '-c', 'xfce4-keyboard-shortcuts', '-lv'],
            'session_settings': ['xfconf-query', '-c', 'xfce4-session', '-lv'],
            'theme_settings': ['xfconf-query', '-c', 'desert', '-lv'],
            'appmenu_registrar': ['gdbus', 'call', '--session', '--dest', 'org.freedesktop.DBus', '--object-path', '/org/freedesktop/DBus', '--method', 'org.freedesktop.DBus.NameHasOwner', 'com.canonical.AppMenu.Registrar'],
            'display_manager': ['systemctl', 'show', 'display-manager', '--property=Id,Names,FragmentPath,ActiveState,SubState'],
            'boot_target': ['systemctl', 'get-default'],
            'virtualization': ['systemd-detect-virt'],
            'fonts': ['fc-list', '--format', '%{family}\t%{style}\n'],
        }
        if executable('dpkg-query'):
            commands['packages'] = ['dpkg-query', '-W', '-f=${binary:Package}\t${Version}\t${Architecture}\n']
        elif executable('rpm'):
            commands['packages'] = ['rpm', '-qa', '--qf', '%{NAME}\t%{VERSION}-%{RELEASE}\t%{ARCH}\n']
        session = os.environ.get('XDG_SESSION_ID', '')
        if re.fullmatch(r'[A-Za-z0-9_-]{1,48}', session):
            commands['session_type'] = ['loginctl', 'show-session', session, '--property=Type,Class,Remote,State,Desktop,Service']
        results = {name: probe(cmd, timeout=25) for name, cmd in commands.items()}
        for name, data in results.items():
            self.save_json('runtime/' + name + '.json', data)
        env_names = ('XDG_SESSION_TYPE', 'XDG_CURRENT_DESKTOP', 'DESKTOP_SESSION', 'XDG_SESSION_DESKTOP', 'GTK_MODULES', 'GTK_PATH', 'UBUNTU_MENUPROXY', 'QT_QPA_PLATFORMTHEME', 'QT_STYLE_OVERRIDE', 'LIBGL_ALWAYS_SOFTWARE', 'GDK_BACKEND')
        self.save_json('runtime/desktop-environment.json', {key: clean_text(os.environ[key]) for key in env_names if key in os.environ})
        release = Path('/etc/os-release')
        if release.exists():
            self.save_json('runtime/os-release.json', {'content': clean_text(release.read_text(errors='replace'))})
        selected_processes = []
        # No ps arguments, window titles, network addresses, environment dumps or users list.
        proc = Path('/proc')
        if proc.is_dir():
            for p in sorted(proc.iterdir()):
                if not p.name.isdigit():
                    continue
                try:
                    comm = (p / 'comm').read_text().strip()
                    exe = os.readlink(p / 'exe')
                    match = comm.lower() + ' ' + Path(exe).name.lower()
                    if any(t in match for t in ('desert', 'picom', 'xfce', 'xfwm', 'lightdm', 'greeter', 'cortile', 'xwinwrap', 'video-wall', 'mpv', 'ffplay', 'gst-launch', 'appmenu', 'xorg', 'xwayland')):
                        row = {'name': comm, 'executable': clean_text(exe)}
                        # Record only local media-file arguments, never full argv or process environment.
                        media = []
                        try:
                            arguments = (p / 'cmdline').read_bytes()[:65536].split(b'\x00')
                            for argument in arguments:
                                value = argument.decode('utf-8', errors='replace')
                                if value.startswith('file://'):
                                    value = unquote(urlsplit(value).path)
                                if value.startswith('/') and Path(value).suffix.lower() in MEDIA_SUFFIXES:
                                    record = {'path': clean_text(value)}
                                    try:
                                        record['size'] = Path(value).stat().st_size
                                    except OSError:
                                        record['status'] = 'unreadable'
                                    media.append(record)
                        except OSError:
                            pass
                        if media:
                            row['local_media_arguments_metadata_only'] = media
                        selected_processes.append(row)
                except (OSError, ValueError):
                    pass
        self.save_json('runtime/relevant-processes.json', selected_processes)
        drm = {}
        for vendor in Path('/sys/class/drm').glob('card[0-9]*/device/vendor'):
            try:
                device = vendor.parent / 'device'
                drm[vendor.parent.parent.name] = {'vendor_id': vendor.read_text().strip(), 'device_id': device.read_text().strip() if device.exists() else 'unknown'}
            except OSError:
                pass
        self.save_json('runtime/gpu-pci-identifiers.json', drm)
        return results

    def screenshot(self, enabled):
        if not enabled:
            return {'status': 'not_requested', 'reason': 'Explicit --screenshot opt-in required; screen contents may be private'}
        print('4/6 Mengambil satu screenshot layar SAAT INI atas permintaan Anda...', flush=True)
        destination = self.root / 'screenshots/current-desktop.png'
        destination.parent.mkdir(parents=True, exist_ok=True)
        result = probe(['xfce4-screenshooter', '-f', '-s', str(destination)], timeout=25)
        # Keep output location abstract; screenshots do not receive text redaction.
        result['command'] = ['xfce4-screenshooter', '-f', '-s', 'screenshots/current-desktop.png']
        result['image_saved'] = destination.is_file()
        if destination.is_file():
            destination.chmod(0o600)
        return result


def build_summary(audit, runtime, screenshot):
    features = {}
    for name, terms in FEATURE_TERMS.items():
        rows = [r for r in audit.files if any(t in r['path'].lower() for t in terms)]
        features[name] = {'matching_files': len(rows), 'collected': sum(r['status'] == 'collected' for r in rows), 'paths': [r['path'] for r in rows[:100]], 'interpretation': 'Presence only; feature behavior was not automatically tested'}
    sources = [r['path'] for r in audit.files if Path(r['path']).suffix in SOURCE_SUFFIXES or Path(r['path']).name in BUILD_NAMES]
    licenses = [r['path'] for r in audit.files if Path(r['path']).name.lower().split('.')[0] in LICENSE_NAMES and Path(r['path']).suffix.lower() not in {'.svg', '.png', '.jpg'}]
    return {'collector_version': VERSION, 'created_utc': datetime.now(timezone.utc).isoformat(),
            'reference_only': True, 'fedora_test_performed': False, 'upstream_helpers_executed': False,
            'settings_changed': False, 'network_upload_performed': False,
            'inventory_entries': len(audit.files), 'collected_bytes': audit.total,
            'file_status_counts': dict(Counter(r['status'] for r in audit.files)),
            'features': features, 'source_candidates': sources, 'license_candidates': licenses,
            'runtime_statuses': {key: value['status'] for key, value in runtime.items()},
            'screenshot': screenshot, 'notes': audit.notes,
            'limits': ['No root access: unreadable login-manager files are recorded, not bypassed',
                       'No logout, greeter launch, wallpaper change, compositor restart, benchmark or app interaction',
                       'GPU probes describe this DesertOS machine/session, not the Fedora Actions runner',
                       'Login configuration/process evidence does not prove an interactive login works',
                       'Media files are inventoried, not copied; asset copying is bounded and optional',
                       'Symlinks are inventoried but never followed by the file collector',
                       'Redaction is best effort; raw binaries/assets and screenshot may contain private/licensed material',
                       'File/source/license presence does not prove behavior, buildability, permission or Fedora compatibility']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=Path(__file__).resolve().parent, help='Default: folder containing this script')
    parser.add_argument('--screenshot', action='store_true', help='Explicitly capture current full desktop; close private windows first')
    parser.add_argument('--include-assets', action='store_true', help='Also copy icon/font/static-wallpaper assets within the budget. Video/audio still inventory only')
    parser.add_argument('--max-mib', type=int, default=192, help='Regular-file copy budget, 32..768 MiB; default 192')
    parser.add_argument('--no-user-config', action='store_true', help='Do not read selected active-user desktop configuration files')
    args = parser.parse_args()
    if not 32 <= args.max_mib <= 768:
        parser.error('--max-mib must be 32..768')
    if os.geteuid() == 0:
        parser.error('Run as the normal desktop user, NOT sudo/root, so the active session can be inspected safely.')
    os.umask(0o077)
    output = args.output_dir.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    tag = datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + os.urandom(3).hex()
    name = 'DesertOS-Live-Audit-' + tag
    target = output / (name + '.tar.gz')
    print('DesertOS Live Audit', VERSION)
    print('Tidak memasang paket, mengubah setting, menjalankan helper terkumpul, atau upload.')
    print('Arsip privat berisi binary/config; periksa sebelum membagikan. Screenshot:', args.screenshot)
    with tempfile.TemporaryDirectory(prefix='.desertos-audit-', dir=output) as temporary:
        staging = Path(temporary) / name
        staging.mkdir(mode=0o700)
        audit = Audit(staging, assets=args.include_assets, budget_mib=args.max_mib)
        audit.system_files()
        audit.user_files(not args.no_user_config)
        runtime = audit.runtime()
        screenshot = audit.screenshot(args.screenshot)
        print('5/6 Menulis manifest, dependensi statis dan ringkasan...', flush=True)
        summary = build_summary(audit, runtime, screenshot)
        audit.save_json('SUMMARY.json', summary)
        audit.save_json('file-manifest.json', audit.files)
        audit.save_json('elf-static-analysis.json', audit.elf)
        lines = ['# DesertOS live reference audit', '',
                 'This is reference evidence from DesertOS, NOT a Fedora test or installer.',
                 'Upstream helpers were not executed. No system settings were changed.',
                 'No packages installed. No automatic upload. No logout or greeter replacement.',
                 '', '## Status',
                 'Inventory entries: ' + str(len(audit.files)),
                 'Copied regular bytes: ' + str(audit.total),
                 'File states: ' + json.dumps(summary['file_status_counts']), '',
                 '## Read these first',
                 '- SUMMARY.json: component map, runtime tool status and limitations.',
                 '- file-manifest.json: collected/skipped/symlink/permission/size statuses.',
                 '- elf-static-analysis.json: readelf results; no ldd or upstream execution.',
                 '- runtime/: current session/GPU/XFConf/package/reference evidence.',
                 '- files/: selected system resources and redacted desktop text configs.',
                 '- screenshots/: only when --screenshot was explicitly used.', '',
                 'Missing tools/read permissions are reported, not silently treated as PASS.',
                 'Media and symlink targets may be absent. Not every feature is behavior-tested.',
                 'Text redaction is best effort. Binaries can embed service keys; assets may have licenses.',
                 'Screenshot pixels are not redacted. Inspect before sharing. Do not commit publicly.',
                 'Do not execute/install Ubuntu binaries or replace Fedora libraries from this archive.']
        (staging / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        print('6/6 Membuat arsip...', flush=True)
        temporary_archive = output / (name + '.tar.gz.partial')
        try:
            def safe_header(info):
                info.uid = info.gid = 0
                info.uname = info.gname = ''
                info.mode = 0o700 if info.isdir() else 0o600
                return info
            with tarfile.open(temporary_archive, 'x:gz', compresslevel=3) as archive:
                archive.add(staging, arcname=name, recursive=True, filter=safe_header)
            temporary_archive.replace(target)
        finally:
            temporary_archive.unlink(missing_ok=True)
    target.chmod(0o600)
    digest = hashlib.sha256()
    with target.open('rb') as stream:
        for block in iter(lambda: stream.read(1024**2), b''):
            digest.update(block)
    checksum = output / (target.name + '.sha256')
    checksum.write_text(digest.hexdigest() + '  ' + target.name + '\n')
    pointer = output / 'HASIL-AUDIT-DESERTOS.txt'
    pointer.write_text('Arsip terbaru / latest archive:\n' + str(target) + '\n\nSHA256:\n' + digest.hexdigest() + '\n\nUpload arsip .tar.gz secara privat, bukan file .py ini.\nPeriksa isi sebelum membagikan. Jangan commit publik.\n')
    print('\nSELESAI — ARSIP HASILNYA:')
    print(str(target))
    print('Ukuran:', target.stat().st_size, 'byte')
    print('SHA256:', digest.hexdigest())
    print('Petunjuk lokasi:', str(pointer))
    print('Upload ARSIP .tar.gz di atas. Jangan upload file .py sebagai hasil audit.')


if __name__ == '__main__':
    main()
