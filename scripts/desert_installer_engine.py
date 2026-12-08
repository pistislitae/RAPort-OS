#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Strict XFCE/DNF-only GUI installer engine. Original assets never bundled.
One stored DNF transaction, explicit GUI consent, normal pkexec authentication.
"""
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time
import uuid
import laptop_installer as core

VERSION = '0.2.0'
# Strict requested profile: generic GTK/Qt libraries are not desktop sessions.
EXCLUDES = ['gnome-*', 'libgnome*', 'kde*', 'kf5-*', 'kf6-*', 'plasma*',
            'kwin*', 'gdm', 'sddm*', 'mate-desktop*', 'cinnamon*', 'cosmic-*']
# Independent curated native choices. These are NOT upstream paid feature parity.
APPS = [
    ('xfce-tools', 'Peralatan XFCE', ['catfish', 'xfce4-taskmanager', 'xfce4-screenshooter'], 'XFCE'),
    ('archive', 'Arsip XFCE: Xarchiver + 7-Zip', ['xarchiver', '7zip', 'thunar-archive-plugin'], 'XFCE'),
    ('media', 'Pemutar media Parole', ['parole'], 'XFCE'),
    ('office', 'LibreOffice', ['libreoffice-writer', 'libreoffice-calc', 'libreoffice-impress', 'libreoffice-gtk3'], 'Produktivitas'),
    ('firefox', 'Firefox', ['firefox'], 'Internet'),
    ('chromium', 'Chromium', ['chromium'], 'Internet'),
    ('wine', 'Wine + Winetricks', ['wine', 'winetricks', 'cabextract'], 'Kompatibilitas'),
    ('steam', 'Steam (hanya jika repo yang sudah aktif menyediakan)', ['steam'], 'Gaming'),
    ('gaming', 'MangoHud + GameMode', ['mangohud', 'gamemode'], 'Gaming'),
    ('obs', 'OBS Studio', ['obs-studio'], 'Kreatif'),
    ('gimp', 'GIMP', ['gimp'], 'Kreatif'),
    ('inkscape', 'Inkscape', ['inkscape'], 'Kreatif'),
    ('blender', 'Blender', ['blender'], 'Kreatif'),
    ('audio', 'Ardour', ['ardour8'], 'Kreatif'),
    ('notes', 'Xournal++', ['xournalpp'], 'Produktivitas'),
    ('deskflow', 'Deskflow (perlu konfigurasi perangkat)', ['deskflow'], 'Produktivitas'),
    ('backup', 'Restic + Borg (belum konfigurasi jadwal)', ['restic', 'borgbackup'], 'Backup'),
    ('cloud', 'Rclone (belum login/konfigurasi cloud)', ['rclone'], 'Internet'),
    ('downloader', 'yt-dlp', ['yt-dlp'], 'Internet'),
]
REQUIRED_HASHES = core.ROOT / 'docs/desert-theme-required-hashes.json'
BASE_SETTINGS = [('xsettings', '/Net/ThemeName', 'DESERT-Dark'),
                 ('xsettings', '/Net/IconThemeName', 'DESERT-Dark'),
                 ('xfwm4', '/general/theme', 'DESERT')]


def forbidden(name):
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in EXCLUDES)


def options():
    return ['--setopt=install_weak_deps=False', '--setopt=allow_vendor_change=False',
            '--exclude=' + ','.join(EXCLUDES)]


def app_selection(ids):
    known = {a[0] for a in APPS}
    if len(ids) != len(set(ids)) or any(i not in known for i in ids):
        raise ValueError('Unknown/duplicate application selection')
    return sorted({p for ident, _, packages, _ in APPS if ident in ids for p in packages})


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


def inspect_transaction(root):
    """Read the actual DNF5 transaction JSON; unknown schema fails closed."""
    p = Path(root) / 'transaction.json'
    value = json.loads(p.read_text())
    if not isinstance(value, dict) or not isinstance(value.get('rpms'), list):
        raise ValueError('Unknown DNF5 transaction schema; inspect logs, do not auto-approve')
    rows = []
    for row in value['rpms']:
        if not isinstance(row, dict) or not isinstance(row.get('nevra'), str) or not isinstance(row.get('action'), str):
            raise ValueError('Unknown DNF5 package entry')
        # NEVRA always has name-version-release.arch, with optional epoch.
        nevra = row['nevra']
        name = nevra.rsplit('-', 2)[0]
        if not core.NAME.fullmatch(name):
            raise ValueError('Malformed stored NEVRA')
        if forbidden(name):
            raise ValueError('Non-XFCE dependency blocked: ' + name)
        action = row['action'].lower()
        if action not in {'install', 'upgrade', 'reinstall', 'replaced', 'reason change'}:
            raise ValueError('Unapproved package action: ' + row['action'])
        rows.append({'name': name, 'nevra': nevra, 'action': row['action']})
    return rows


class Engine:
    def __init__(self, home=None, notify=None):
        if os.getuid() == 0:
            raise RuntimeError('Buka sebagai pengguna desktop, bukan sudo/root')
        self.home = Path.home() if home is None else Path(home)
        os.umask(0o077)
        base = core.safe_path(self.home, '.local/state/desert-gui-installer')
        base.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.lock = core.safe_path(self.home, '.local/state/desert-gui-installer/installer.lock').open('a')
        try:
            core.fcntl.flock(self.lock, core.fcntl.LOCK_EX | core.fcntl.LOCK_NB)
        except Exception:
            self.lock.close()
            raise RuntimeError('Pemasang GUI lain masih aktif')
        self.notify = notify or (lambda text: None)
        self.journal = core.Journal(base / (time.strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:8]),
                                    on_output=lambda stream, text: self.notify(text))
        self.report = {'version': VERSION, 'status': 'opened', 'mandatory_desert': True,
                       'backend': 'DNF5 only', 'flatpak_used': False, 'optional_apps': [],
                       'full_Pro_parity': False, 'full_Desert_behavior_accepted': False,
                       'package_rollback_automatic': False}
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

    def command(self, argv, timeout=300):
        self.notify('$ ' + ' '.join(argv))
        r = self.journal.command(argv, timeout=timeout)
        if r.get('error') or r['returncode'] != 0:
            raise RuntimeError('Perintah gagal/dibatalkan; lihat command ' + r['id'])
        return r

    def target(self):
        facts = core.collect()
        core.write_json(self.journal.directory / 'preflight.json', facts)
        if not facts['all_candidate_target_facts_match'] or facts['SELinux_mode'] != 'Enforcing':
            raise RuntimeError('Wajib Fedora45/XFCE/X11/x86_64 dan SELinux Enforcing')
        if not Path('/usr/bin/dnf5').is_file() or not Path('/usr/bin/pkexec').is_file():
            raise RuntimeError('DNF5/PolicyKit native tidak ditemukan')

    def validate_shadows(self):
        for suffix in ['.themes/DESERT', '.themes/DESERT-Dark', '.local/share/themes/DESERT',
                       '.local/share/themes/DESERT-Dark', '.icons/DESERT', '.icons/DESERT-Dark',
                       '.local/share/icons/DESERT', '.local/share/icons/DESERT-Dark']:
            shadow = self.home / suffix
            if shadow.exists() or shadow.is_symlink():
                raise RuntimeError('Tema pengguna dapat menutupi sumber asli; tinjau tanpa menghapus: ' + str(shadow))

    def validate_theme(self):
        self.validate_shadows()
        expected = json.loads(REQUIRED_HASHES.read_text())
        for name, digest in expected.items():
            p = Path(name)
            if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                raise RuntimeError('Basis DESERT asli belum tersedia/berbeda: ' + name)
        metadata = self.command(['/usr/bin/rpm', '-q', '--qf', '%{NAME}|%{VERSION}|%{RELEASE}|%{ARCH}', 'desert-original-evaluation'])
        if metadata['stdout'].strip() != core.ORIGINAL_NEVRA:
            raise RuntimeError('Tema wajib harus berasal dari RPM asli kandidat yang sudah diverifikasi')
        self.command(['/usr/bin/rpm', '-V', 'desert-original-evaluation'])
        return True

    def prepare(self, ids, original_rpm=None):
        self.prepared = None
        self.report.update(status='memeriksa_dan_merencanakan', selected=ids, original_rpm_requested=bool(original_rpm))
        self.report['optional_apps'] = [{'id': ident, 'name': title, 'selected': ident in ids,
                                        'packages': deps, 'status': 'selected' if ident in ids else 'not_selected',
                                        'functional_acceptance': False}
                                       for ident, title, deps, _ in APPS]
        self.save()
        self.target()
        self.validate_shadows()  # Reject BEFORE even planning an original-RPM + apps transaction.
        packages = app_selection(ids)
        if original_rpm:
            # Reviewed private candidate only, validated BEFORE any package changes.
            core.validate_original(self.journal, original_rpm)
            # Old helper RPM has no accepted strict-XFCE dependency proof. Do not sneak it
            # around the same solver exclusions used for selected applications.
            packages.append(str(Path(original_rpm).resolve()))
        else:
            self.validate_theme()  # Mandatory: never install apps-only and call Desert done.
        before = core.installed_inventory(self.journal)
        core.write_json(self.journal.directory / 'rpm-before.json', before)
        for package in packages:
            if not package.startswith('/') and forbidden(package):
                raise RuntimeError('Forbidden selected package: ' + package)
        stored = self.journal.directory / ('dnf-stored-' + uuid.uuid4().hex[:8])
        if packages:
            # DNF stores solver output; no catalogue app is installed here.
            self.command(['/usr/bin/dnf5', *options(), '--assumeyes', 'install', '--no-allow-downgrade',
                          '--store=' + str(stored), *packages], timeout=1800)
            rows = inspect_transaction(stored)
            hashes = tree_digest(stored)
        else:
            rows, hashes = [], {}
        self.prepared = {'selected': list(ids), 'packages': packages, 'before': before,
                         'stored': str(stored) if packages else None, 'stored_hashes': hashes,
                         'resolved_transaction': rows, 'original_rpm': str(original_rpm) if original_rpm else None}
        self.report.update(status='rencana_siap_belum_dipasang', plan=self.prepared,
                           mandatory_theme_status='will_verify_after_RPM' if original_rpm else 'original_theme_files_verified')
        self.save()
        return self.prepared

    def apply_theme(self):
        self.validate_theme()
        entries = []
        for channel, prop, desired in BASE_SETTINGS:
            r = self.command(['/usr/bin/xfconf-query', '-c', channel, '-p', prop])
            old = r['stdout'].rstrip('\n')
            if '\n' in old:
                raise RuntimeError('Unexpected non-scalar XFCE theme property')
            entries.append({'channel': channel, 'property': prop, 'before': old, 'applied': desired, 'written': False})
        # Back up all actual string values before modifying any property.
        core.write_json(self.journal.directory / 'theme-backup.json', {'entries': entries})
        try:
            for row in entries:
                row['write_started'] = True
                core.write_json(self.journal.directory / 'theme-backup.json', {'entries': entries})
                self.command(['/usr/bin/xfconf-query', '-c', row['channel'], '-p', row['property'], '-s', row['applied']])
                row['written'] = True
                core.write_json(self.journal.directory / 'theme-backup.json', {'entries': entries})
            for row in entries:
                current = self.command(['/usr/bin/xfconf-query', '-c', row['channel'], '-p', row['property']])
                if current['stdout'].rstrip('\n') != row['applied']:
                    raise RuntimeError('XFCE did not retain the mandatory Desert theme value')
        except Exception:
            self.restore_theme(self.journal.directory)
            raise
        return {'status': 'applied_and_xfconf_readback_verified', 'settings': entries,
                'pixel_or_full_original_desktop_parity': False}

    def restore_theme(self, source):
        source = Path(source)
        if source.parent != self.journal.directory.parent or source.is_symlink():
            raise ValueError('Restore must reference a run in this user state directory')
        p = source / 'theme-backup.json'
        if p.is_symlink():
            raise ValueError('Symlinked theme backup')
        rows = json.loads(p.read_text())['entries']
        expected = {(c, p): v for c, p, v in BASE_SETTINGS}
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
            if not row.get('write_started') or current != row['applied']:
                raise RuntimeError('Edit tema pengguna dilindungi; tidak menimpa: ' + row['property'])
            todo.append(row)
        for row in reversed(todo):
            self.command(['/usr/bin/xfconf-query', '-c', row['channel'], '-p', row['property'], '-s', row['before']])
        self.report['theme_restore'] = {'restored_properties': len(todo), 'packages_removed': False}
        self.save()
        return len(todo)

    def install(self, consent=False):
        if not consent or not self.prepared:
            raise RuntimeError('Rencana dan persetujuan GUI wajib')
        self.target()
        plan = self.prepared
        if core.installed_inventory(self.journal) != plan['before']:
            self.prepared = None
            raise RuntimeError('Inventaris paket berubah; periksa rencana lagi')
        if plan['stored'] and tree_digest(plan['stored']) != plan['stored_hashes']:
            self.prepared = None
            raise RuntimeError('Stored transaction berubah; rencana dibatalkan')
        self.journal.event('explicit_GUI_consent', selected=plan['selected'], stored_hashes=plan['stored_hashes'],
                           single_DNF_assumeyes_after_review=True, normal_PolicyKit_required=True)
        self.report['status'] = 'memasang_satu_transaksi_DNF'
        self.save()
        self.prepared = None
        try:
            if plan['stored']:
                self.command(['/usr/bin/pkexec', '/usr/bin/dnf5', *options(), '--assumeyes',
                              'replay', plan['stored']], timeout=7200)
            self.report['theme'] = self.apply_theme()
            self.report['mandatory_theme_status'] = 'applied_verified_xfconf'
            after = core.installed_inventory(self.journal)
            for row in self.report['optional_apps']:
                if row['selected']:
                    found = {p: {k: v for k, v in after.items() if k.rsplit('.', 1)[0] == p} for p in row['packages']}
                    row.update(installed_versions=found,
                               status='providers_installed' if all(found.values()) else 'missing_after_transaction')
            self.report['status'] = 'finished_theme_and_selected_providers' if all(
                r['status'] in {'not_selected', 'providers_installed'} for r in self.report['optional_apps']) else 'finished_with_missing_packages'
        finally:
            after = core.installed_inventory(self.journal)
            core.write_json(self.journal.directory / 'rpm-after.json', after)
            for row in self.report['optional_apps']:
                if row['selected']:
                    row['final_package_presence'] = {p: {k: v for k, v in after.items() if k.rsplit('.', 1)[0] == p} for p in row['packages']}
            delta = core.inventory_delta(plan['before'], after)
            core.write_json(self.journal.directory / 'rpm-delta.json', delta)
            self.report['unexpected_forbidden_additions'] = [k for k in delta['added'] if forbidden(k.rsplit('.', 1)[0])]
            if self.report['unexpected_forbidden_additions']:
                self.report['status'] = 'policy_violation_inspect_logs_no_auto_removal'
            self.prepared = None  # Reusing a plan after a partial/error transaction is prohibited.
            self.save()

    def fail(self, error):
        previous = self.report['status']
        self.report.update(status='gagal_atau_dibatalkan_periksa_log', error=str(error), failed_stage=previous)
        for row in self.report['optional_apps']:
            if row['status'] == 'selected':
                row['status'] = 'not_installed_plan_or_transaction_failed'
        self.journal.event('GUI_operation_failed', error=str(error))
        self.save()
