#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fedora45/Xfce/X11 candidate installer with durable local journals.
Not a production/full-Desert installer. No original assets or secrets bundled.
Run as the desktop user. Only DNF package commands request normal pkexec auth.
"""
import argparse
import collections
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import stat
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/powertools_addon'))
from powertools import features
sys.path.insert(0, str(Path(__file__).resolve().parent))
from laptop_preflight import collect

VERSION = '0.1.0'
# Package presence does not imply administrative configuration or feature acceptance.
BLOCKED = {
    'shell': 'Would replace the original Desert desktop.',
    'layouts': 'Would replace the original Desert layout.',
    'activedirectory': 'Domain/PAM integration needs a separate reviewed test and configuration.',
    'firewall': 'Firewall/service integration needs a separate reviewed test and configuration.',
    'zfs': 'Storage/kernel integration is not accepted for this laptop.',
    'remoteaccess': 'Remote access services must not be exposed by an untested pack.',
    'identity': 'Hardware/PAM/SSO integration is not accepted.',
    'monitoring': 'System-management/virtualization services need separate review.',
    'android': 'Waydroid needs kernel/session/container integration, not just packages.',
}
DEFAULTS = ['browsers', 'archive', 'notes', 'downloader']
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9+_.-]{0,180}\Z')
TRUSTED_FLATHUB = {'https://dl.flathub.org/repo/', 'https://flathub.org/repo/'}
ORIGINAL_SHA256 = 'dedba3c5498da9eef57e68f11ee57a117510eec79223c41190b48cb73c78b623'
ORIGINAL_NEVRA = 'desert-original-evaluation|5.5.10|1.fc45|x86_64'


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, data, mode=0o600):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp-' + uuid.uuid4().hex)
    try:
        with temp.open('xb') as f:
            os.chmod(temp, mode)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if temp.exists():
            temp.unlink()


def write_json(path, value):
    atomic(path, (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode())


def safe_path(home, relative):
    home = Path(home)
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts or not rel.parts:
        raise ValueError('Unsafe relative path')
    current = home
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError('Symlink path requires manual review: ' + str(current))
    return current


def rpm_rows(text):
    result = {}
    for line in text.splitlines():
        values = line.split('|')
        if len(values) == 3 and NAME.fullmatch(values[0]) and NAME.fullmatch(values[1]):
            result.setdefault(values[0] + '.' + values[1], []).append(values[2])
    return {key: sorted(values) for key, values in sorted(result.items())}


def inventory_delta(before, after):
    return {
        'added': {k: v for k, v in after.items() if k not in before},
        'removed': {k: v for k, v in before.items() if k not in after},
        'changed': {k: {'before': before[k], 'after': after[k]}
                    for k in before.keys() & after.keys() if before[k] != after[k]},
    }


def packages_for(row):
    rpm, flatpak = [], []
    for name in row.get('packages', []):
        if not NAME.fullmatch(name):
            raise ValueError('Unsafe catalogue name')
        (flatpak if name.startswith(('com.', 'org.', 'io.', 'net.')) else rpm).append(name)
    return rpm, flatpak


def selected_ids(value):
    ids = [f['id'] for f in features()]
    result = ids if value == 'all' else list(dict.fromkeys(value.split(',')))
    if not result or any(x not in ids for x in result):
        raise ValueError('Unknown feature selection; use list or --features all')
    return result


class Journal:
    def __init__(self, directory, on_output=None):
        self.on_output = on_output
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, mode=0o700, exist_ok=False)
        self.sequence = 0
        self.active = None
        self.event('run_created', version=VERSION)

    def event(self, kind, **data):
        events_file = self.directory / 'events.jsonl'
        with events_file.open('a', encoding='utf-8') as f:
            os.chmod(events_file, 0o600)
            f.write(json.dumps({'time_utc': now(), 'event': kind, **data}, ensure_ascii=False) + '\n')
            f.flush()
            os.fsync(f.fileno())

    def command(self, argv, *, timeout=180, echo=False, stream_output=True):
        self.sequence += 1
        ident = f'{self.sequence:04d}'
        self.event('command_started', id=ident, argv=argv, timeout_seconds=timeout)
        result = {'id': ident, 'argv': argv, 'started_at': now(), 'returncode': None,
                  'stdout_file': ident + '.stdout.log', 'stderr_file': ident + '.stderr.log'}
        proc = None
        self.active = ident
        try:
            # Always run child processes with standard 0022 umask so pkexec/dnf5 never writes
            # 0600 /usr/lib/sysimage/libdnf5/*.toml system-state files (upstream dnf5#1908).
            proc = subprocess.Popen(argv, stdin=None if echo else subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    start_new_session=True, umask=0o022,
                                    env={**os.environ, 'LC_ALL': 'C'})
            selector = selectors.DefaultSelector()
            streams = []
            try:
                for pipe, key in [(proc.stdout, 'stdout'), (proc.stderr, 'stderr')]:
                    log_path = self.directory / result[key + '_file']
                    out = log_path.open('wb')
                    os.chmod(log_path, 0o600)
                    streams.append(out)
                    selector.register(pipe, selectors.EVENT_READ, (key, out))
                started = time.monotonic()
                while selector.get_map():
                    if time.monotonic() - started > timeout:
                        raise subprocess.TimeoutExpired(argv, timeout)
                    for item, _ in selector.select(timeout=0.25):
                        chunk = os.read(item.fd, 65536)
                        if not chunk:
                            selector.unregister(item.fileobj)
                            continue
                        key, out = item.data
                        out.write(chunk)
                        out.flush()
                        if stream_output and self.on_output is not None:
                            self.on_output(key, chunk.decode('utf-8', 'replace'))
                        if echo:
                            target = sys.stdout if key == 'stdout' else sys.stderr
                            target.write(chunk.decode('utf-8', 'replace'))
                            target.flush()
                result['returncode'] = proc.wait(timeout=10)
            finally:
                selector.close()
                for stream in streams:
                    stream.flush()
                    os.fsync(stream.fileno())
                    stream.close()
        except (OSError, subprocess.TimeoutExpired) as error:
            result['error'] = str(error)
        except KeyboardInterrupt:
            result['error'] = 'interrupted_by_user'
            raise
        finally:
            if proc is not None:
                if proc.poll() is None:
                    # pkexec/root DNF may outlive this user process. Never assume cancellation
                    # rolled back RPM; log the uncertainty and require inspection before retry.
                    try:
                        os.killpg(proc.pid, signal.SIGTERM)
                        proc.wait(timeout=10)
                    except (OSError, subprocess.TimeoutExpired):
                        result['process_termination_unconfirmed'] = True
                result['returncode'] = proc.poll()
                for pipe in [proc.stdout, proc.stderr]:
                    if pipe is not None:
                        pipe.close()
            result['finished_at'] = now()
            write_json(self.directory / (ident + '.command.json'), result)
            self.event('command_finished', **result)
            self.active = None
        result['stdout'] = (self.directory / result['stdout_file']).read_text(errors='replace') if (self.directory / result['stdout_file']).exists() else ''
        return result


def installed_inventory(journal):
    result = journal.command(
        ['rpm', '-qa', '--qf', '%{NAME}|%{ARCH}|%{EPOCHNUM}:%{VERSION}-%{RELEASE}\n'],
        stream_output=False,
    )
    if result['returncode'] != 0:
        raise RuntimeError('Cannot snapshot installed RPMs; refusing package changes')
    return rpm_rows(result['stdout'])


def probe_rpm(journal, name, inventory):
    installed = {k: v for k, v in inventory.items() if k.rsplit('.', 1)[0] == name}
    row = {'ecosystem': 'rpm', 'package': name, 'installed_before': installed,
           'status': 'already_installed' if installed else 'pending', 'functional_acceptance': False}
    if installed:
        return row
    result = journal.command(['dnf', 'repoquery', '--available', '--queryformat',
                              r'%{name}|%{evr}|%{arch}|%{repoid}\n', name], timeout=300)
    providers = []
    for line in result['stdout'].splitlines():
        values = line.split('|')
        if len(values) == 4 and values[0] == name and values[2] in {'x86_64', 'noarch'}:
            providers.append(dict(zip(['name', 'evr', 'arch', 'repo'], values)))
    row.update(providers=providers, query_command=result['id'])
    row['status'] = 'available' if result['returncode'] == 0 and providers else 'query_failed' if result['returncode'] != 0 else 'unavailable'
    return row


def flatpak_environment(journal):
    if not shutil.which('flatpak'):
        return False, set()
    remotes = journal.command(['flatpak', '--user', 'remotes', '--columns=name,url'])
    trusted = remotes['returncode'] == 0 and any(
        len(v := line.split()) == 2 and v[0] == 'flathub' and v[1] in TRUSTED_FLATHUB
        for line in remotes['stdout'].splitlines())
    installed = journal.command(['flatpak', '--user', 'list', '--app', '--columns=application'])
    if installed['returncode'] != 0:
        return False, set()
    return trusted, set(installed['stdout'].splitlines())


def flatpak_snapshot(journal):
    if not shutil.which('flatpak'):
        return {'tool_available': False, 'user_installation_only': True}
    installed = journal.command(['flatpak', '--user', 'list', '--columns=all'])
    remotes = journal.command(['flatpak', '--user', 'remotes', '--columns=all'])
    return {'tool_available': True, 'user_installation_only': True,
            'list_returncode': installed['returncode'], 'list_all_columns': installed['stdout'],
            'remotes_returncode': remotes['returncode'], 'remotes_all_columns': remotes['stdout'],
            'command_ids': [installed['id'], remotes['id']]}


def probe_flatpak(journal, name, trusted, installed):
    row = {'ecosystem': 'flatpak-user', 'package': name, 'functional_acceptance': False}
    if name in installed:
        row['status'] = 'already_installed'
    elif not trusted:
        row['status'] = 'blocked_no_verified_user_flathub'
    else:
        result = journal.command(['flatpak', '--user', 'remote-info', '--arch=x86_64', 'flathub', name], timeout=300)
        row.update(status='available' if result['returncode'] == 0 else 'query_failed_or_unavailable', query_command=result['id'])
    return row


def build_plan(journal, chosen, inventory, allow_flatpak=False, include_addon=True):
    trusted, flat_installed = flatpak_environment(journal) if allow_flatpak else (False, set())
    cache = {}
    rows = []
    catalogue = features() + ([{'id': 'addon-runtime', 'name': 'Native GTK3 runtime for candidate add-on', 'packages': ['python3-gobject', 'gtk3']}] if include_addon else [])
    for feature in catalogue:
        row = {'id': feature['id'], 'name': feature['name'], 'selected': feature['id'] in chosen or feature['id'] == 'addon-runtime',
               'status': 'not_selected', 'packages': [], 'functional_acceptance': False,
               'integration': 'Provider installation only; descriptions may require additional unimplemented integration.'}
        rows.append(row)
        if not row['selected']:
            continue
        if feature['id'] in BLOCKED:
            row.update(status='blocked_preserve_desktop_or_admin_review', reason=BLOCKED[feature['id']])
            continue
        rpms, flatpaks = packages_for(feature)
        for name, ecosystem in [(x, 'rpm') for x in rpms] + [(x, 'flatpak') for x in flatpaks]:
            key = (ecosystem, name)
            if key not in cache:
                cache[key] = probe_rpm(journal, name, inventory) if ecosystem == 'rpm' else probe_flatpak(journal, name, trusted, flat_installed) if allow_flatpak else {'ecosystem': 'flatpak-user', 'package': name, 'status': 'blocked_flatpak_not_enabled_for_run', 'functional_acceptance': False}
            row['packages'].append(dict(cache[key]))
        row['status'] = 'planned'
    return rows


def feature_status(row):
    if row['status'] not in {'planned', 'providers_installed', 'partial', 'unavailable_or_blocked'}:
        return row['status']
    states = [p['status'] for p in row['packages']]
    if states and all(s in {'installed', 'already_installed'} for s in states):
        return 'providers_installed'
    if any(s in {'installed', 'already_installed'} for s in states):
        return 'partial'
    return 'unavailable_or_blocked'


def checkpoint(journal, report):
    report['updated_at'] = now()
    report['counts'] = dict(collections.Counter(row['status'] for row in report.get('features', [])))
    write_json(journal.directory / 'report.json', report)
    text = [f"Desert laptop candidate {VERSION}", f"Run: {journal.directory.name}",
            'Result: ' + report['status'], 'NOT production / NOT all-feature acceptance.',
            'Logs are local only; inspect before sharing (package inventories/paths may be sensitive).', '']
    for row in report.get('features', []):
        text.append(f"{row['id']}: {row['status']} — {row.get('reason', row.get('integration', ''))}")
        for pkg in row.get('packages', []):
            text.append(f"  {pkg['ecosystem']} {pkg['package']}: {pkg['status']}")
    text += ['', 'User add-on: ' + str(report.get('addon', {}).get('status', 'not_started')),
             'Original evaluation RPM: ' + str(report.get('original', {}).get('status', 'not_requested')),
             'RPM changes: see rpm-delta.json. No automatic package downgrade/removal on rollback.',
             'Interrupted transactions may have completed in DNF: inspect RPM inventory/DNF history before retry.']
    atomic(journal.directory / 'report.txt', ('\n'.join(text) + '\n').encode())


def local_destinations():
    return [f'.local/share/desert-laptop-candidate/{VERSION}/' + name for name in
            ['powertools.py', 'features.json', 'LICENSE', 'NOTICE.md', 'desert-power-tools.svg']] + [
                '.local/share/applications/desert-power-tools.desktop']


def desktop_quote(value):
    if any(ord(x) < 32 for x in value):
        raise ValueError('Control character in desktop path')
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$').replace('%', '%%') + '"'


def addon_contents(home):
    contents = {}
    base = f'.local/share/desert-laptop-candidate/{VERSION}/'
    for name in ['powertools.py', 'features.json', 'LICENSE', 'NOTICE.md', 'desert-power-tools.svg']:
        source = ROOT / 'src/powertools_addon' / name
        if source.is_symlink() or not source.is_file():
            raise ValueError('Missing or unsafe bundled add-on source')
        contents[base + name] = source.read_bytes()
    if any(ord(x) < 32 for x in str(home)):
        raise ValueError('Control character in home path')
    body = '[Desktop Entry]\nType=Application\nName=Desert Power Tools (candidate)\nComment=Add-on only; package presence is not functional acceptance\nExec=' + desktop_quote('/usr/bin/python3') + ' ' + desktop_quote(str(home / base / 'powertools.py')) + '\nIcon=' + str(home / base / 'desert-power-tools.svg').replace('\\', '\\\\') + '\nTerminal=false\nCategories=Settings;Utility;\nStartupWMClass=desert-power-tools\n'
    contents['.local/share/applications/desert-power-tools.desktop'] = body.encode()
    return contents


def install_addon(journal, home):
    # Import check, no module install through pip or system Python replacement.
    probe = journal.command(['/usr/bin/python3', '-c', 'import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk'])
    if probe['returncode'] != 0:
        return {'status': 'failed_missing_native_GI_GTK3', 'command': probe['id']}
    contents = addon_contents(home)
    rows = []
    for rel, data in contents.items():
        target = safe_path(home, rel)
        if target.exists() and not target.is_file():
            raise ValueError('Add-on destination is not a regular file')
        row = {'path': rel, 'existed': target.exists(), 'applied_sha256': sha(data)}
        if target.exists():
            old = target.read_bytes()
            backup = sha(rel.encode()) + '.backup'
            atomic(journal.directory / backup, old)
            row.update(backup=backup, original_sha256=sha(old), original_mode=stat.S_IMODE(target.stat().st_mode))
        rows.append(row)
    manifest = {'version': VERSION, 'complete': False, 'files': rows}
    # Persist every backup and intended checksum before first modification.
    write_json(journal.directory / 'local-backup.json', manifest)
    for row in rows:
        target = safe_path(home, row['path'])
        row['write_started'] = True
        write_json(journal.directory / 'local-backup.json', manifest)
        atomic(target, contents[row['path']], 0o644)
        row['written'] = True
        write_json(journal.directory / 'local-backup.json', manifest)
        journal.event('local_file_installed', path=row['path'], sha256=row['applied_sha256'])
    manifest['complete'] = True
    write_json(journal.directory / 'local-backup.json', manifest)
    return {'status': 'installed', 'files': len(rows), 'native_GI_GTK3_import_passed': True,
            'GUI_or_all_features_functional_acceptance': False, 'layout_theme_autostart_changed': False}


def rollback_local(journal, home, prior):
    source = prior / 'local-backup.json'
    if source.is_symlink():
        raise ValueError('Symlinked backup manifest')
    manifest = json.loads(source.read_text())
    if manifest.get('version') != VERSION:
        raise ValueError('Unsupported backup version')
    rows = manifest['files']
    if len({row['path'] for row in rows}) != len(rows) or any(row['path'] not in local_destinations() for row in rows):
        raise ValueError('Invalid rollback target')
    pending = []
    for row in rows:
        target = safe_path(home, row['path'])
        if target.exists() and not target.is_file():
            raise ValueError('Non-file rollback target')
        if row['existed']:
            if not isinstance(row.get('original_mode'), int) or not 0 <= row['original_mode'] <= 0o777:
                raise ValueError('Invalid backup mode')
            if row.get('backup') != sha(row['path'].encode()) + '.backup':
                raise ValueError('Invalid backup filename')
            backup = prior / row['backup']
            if backup.is_symlink() or sha(backup.read_bytes()) != row['original_sha256']:
                raise ValueError('Corrupt rollback backup')
        current = sha(target.read_bytes()) if target.exists() else None
        original = row.get('original_sha256') if row['existed'] else None
        if current == original:
            continue  # Already restored / never written / resumable rollback.
        if not row.get('write_started') or current != row['applied_sha256']:
            raise RuntimeError('User edit or unexpected change protected: ' + row['path'])
        pending.append((row, target))
    # Validate ALL files before changing any destination.
    for row, target in reversed(pending):
        if row['existed']:
            atomic(target, (prior / row['backup']).read_bytes(), row['original_mode'])
        else:
            target.unlink()
        journal.event('local_file_restored', path=row['path'])
    return {'status': 'local_files_restored', 'files': len(pending), 'packages_removed': False,
            'note': 'RPM/Flatpak packages retained. Review original run inventories and DNF history; no blind history undo.'}


def install_providers(journal, report, home, allow_flatpak):
    privileged = '/usr/bin/pkexec' if Path('/usr/bin/pkexec').is_file() else None
    dnf = '/usr/bin/dnf' if Path('/usr/bin/dnf').is_file() else None
    cache = {}
    for row in report['features']:
        if row['status'] != 'planned':
            continue
        for pkg in row['packages']:
            key = (pkg['ecosystem'], pkg['package'])
            if key in cache:
                pkg.update(cache[key])
                continue
            if pkg['status'] != 'available':
                continue
            pkg['status'] = 'installing'
            checkpoint(journal, report)
            before = installed_inventory(journal)
            if pkg['ecosystem'] == 'rpm':
                if not privileged or not dnf:
                    pkg.update(status='failed_missing_pkexec_or_dnf')
                    cache[key] = dict(pkg)
                    checkpoint(journal, report)
                    continue
                command = [privileged, dnf, '--setopt=install_weak_deps=False',
                           '--setopt=allow_vendor_change=False', 'install', pkg['package']]
            else:
                if not allow_flatpak:
                    raise RuntimeError('Flatpak not authorized')
                trusted, _ = flatpak_environment(journal)
                if not trusted:
                    pkg.update(status='blocked_no_verified_user_flathub')
                    checkpoint(journal, report)
                    continue
                command = ['flatpak', '--user', 'install', '--arch=x86_64', 'flathub', pkg['package']]
            # No -y, --allowerasing, --nogpgcheck, repository activation, or shell.
            result = journal.command(command, timeout=7200, echo=True)
            after = installed_inventory(journal)
            delta = inventory_delta(before, after)
            write_json(journal.directory / (result['id'] + '.rpm-delta.json'), delta)
            if pkg['ecosystem'] == 'rpm':
                found = {k: v for k, v in after.items() if k.rsplit('.', 1)[0] == pkg['package']}
                verified = bool(found)
                pkg['installed_after'] = found
            else:
                verify = journal.command(['flatpak', '--user', 'info', '--arch=x86_64', pkg['package']])
                verified = verify['returncode'] == 0
            pkg.update(status='installed' if result['returncode'] == 0 and verified else 'failed_or_cancelled',
                       install_command=result['id'], returncode=result['returncode'],
                       package_present_after=verified, functional_acceptance=False)
            if result.get('process_termination_unconfirmed') or 'error' in result:
                pkg['status'] = 'transaction_uncertain_inspect_before_retry'
                checkpoint(journal, report)
                raise RuntimeError('Timed out/uncertain transaction; stopping new changes. Inspect logs/DNF history.')
            cache[key] = dict(pkg)
            journal.event('package_result', **pkg)
            checkpoint(journal, report)
        row['status'] = feature_status(row)
        checkpoint(journal, report)


def validate_original(journal, path):
    path = Path(path).resolve()
    if not path.is_file() or sha(path.read_bytes()) != ORIGINAL_SHA256:
        raise ValueError('Original evaluation RPM absent or SHA256 does not match authenticated candidate5.5.10')
    metadata = journal.command(['rpm', '-qp', '--qf', '%{NAME}|%{VERSION}|%{RELEASE}|%{ARCH}', str(path)])
    if metadata['returncode'] != 0 or metadata['stdout'].strip() != ORIGINAL_NEVRA:
        raise ValueError('Unexpected original evaluation RPM identity')
    return path


def install_original(journal, path, report):
    if path is None:
        return {'status': 'not_supplied_private_artifact', 'desktop_transformation_performed': False,
                'reason': 'Original assets/RPM remain private. Add-on installation is not the full Desert desktop.'}
    path = validate_original(journal, path)
    if not Path('/usr/bin/pkexec').is_file() or not Path('/usr/bin/dnf').is_file():
        return {'status': 'failed_missing_pkexec_or_dnf'}
    result = journal.command(['/usr/bin/pkexec', '/usr/bin/dnf', '--setopt=install_weak_deps=False',
                              '--setopt=allow_vendor_change=False', 'install', str(path)], timeout=7200, echo=True)
    verify = journal.command(['rpm', '-q', '--qf', '%{NAME}|%{VERSION}|%{RELEASE}|%{ARCH}', 'desert-original-evaluation'])
    present = verify['returncode'] == 0 and verify['stdout'].strip() == ORIGINAL_NEVRA
    integrity = journal.command(['rpm', '-V', 'desert-original-evaluation']) if present else None
    intact = present and integrity['returncode'] == 0
    if 'error' in result or result.get('process_termination_unconfirmed'):
        raise RuntimeError('Uncertain original RPM transaction; inspect logs before retry')
    return {'status': 'installed_evaluation_only' if result['returncode'] == 0 and intact else 'failed_or_cancelled',
            'command': result['id'], 'package_present_after': present, 'RPM_file_verification_passed': intact,
            'profile_applied': False, 'boot_login_hardware_acceptance': False}


def run(args, home=None):
    if os.getuid() == 0:
        raise RuntimeError('Run as the logged-in desktop user, NOT sudo/root')
    home = Path.home() if home is None else Path(home)
    base = safe_path(home, '.local/state/desert-laptop-installer')
    base.mkdir(parents=True, mode=0o700, exist_ok=True)
    base.chmod(0o700)
    lockpath = safe_path(home, '.local/state/desert-laptop-installer/installer.lock')
    with lockpath.open('a') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        ident = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8]
        journal = Journal(base / ident)
        print('LOG:', journal.directory, flush=True)
        report = {'schema': 1, 'version': VERSION, 'mode': args.action, 'status': 'started',
                  'started_at': now(), 'features': [], 'full_parity': False,
                  'production_accepted': False, 'logs_uploaded': False,
                  'package_rollback_automatic': False}
        write_json(base / 'latest.json', {'run': ident})
        before = None
        flat_before = None
        try:
            if args.action == 'rollback-local':
                if not re.fullmatch(r'\d{8}T\d{6}Z-[a-f0-9]{8}', args.run or ''):
                    raise ValueError('Use the exact run ID printed by the installer')
                prior = safe_path(home, '.local/state/desert-laptop-installer/' + args.run)
                report['rollback'] = rollback_local(journal, home, prior)
                report['status'] = 'local_rollback_complete_packages_retained'
                return journal.directory, 0
            facts = collect()
            write_json(journal.directory / 'preflight.json', facts)
            if not facts['all_candidate_target_facts_match']:
                raise RuntimeError('Requires actual Fedora45/Xfce/X11/x86_64; see preflight.json')
            if facts['SELinux_mode'] != 'Enforcing':
                raise RuntimeError('Candidate requires SELinux Enforcing; do not disable security to install')
            if args.original_rpm:
                validate_original(journal, args.original_rpm)
                report['original'] = {'status': 'SHA256_and_NEVRA_validated_not_installed', 'expected_sha256': ORIGINAL_SHA256}
            else:
                report['original'] = {'status': 'not_supplied_private_artifact', 'desktop_transformation_performed': False}
            before = installed_inventory(journal)
            write_json(journal.directory / 'rpm-before.json', before)
            if args.flatpak:
                flat_before = flatpak_snapshot(journal)
                write_json(journal.directory / 'flatpak-before.json', flat_before)
            journal.command(['dnf', 'repolist', '--enabled'])
            chosen = selected_ids(args.features)
            report['selected_features'] = chosen
            report['features'] = build_plan(journal, chosen, before, args.flatpak, not args.skip_addon)
            report['status'] = 'plan_ready_no_installation'
            checkpoint(journal, report)
            print((journal.directory / 'report.txt').read_text(), flush=True)
            if args.action == 'plan':
                return journal.directory, 0
            print('Candidate only. Original layout/theme/autostart are NOT changed.\n'
                  'DNF/Flatpak show their own transaction prompts; review every summary.\n'
                  'Package installation may run upstream RPM scripts. No package rollback guarantee.\n'
                  'Local add-on files have exact backups. Original desktop needs a private artifact.\n'
                  'Type PASANG KANDIDAT to continue, anything else cancels.', flush=True)
            if input('> ').strip() != 'PASANG KANDIDAT':
                report['status'] = 'cancelled_no_installation'
                return journal.directory, 2
            report['status'] = 'installing'
            checkpoint(journal, report)
            install_providers(journal, report, home, args.flatpak)
            if not args.skip_addon:
                report['addon'] = {'status': 'installing_local_files'}
                checkpoint(journal, report)
                report['addon'] = install_addon(journal, home)
                checkpoint(journal, report)
            else:
                report['addon'] = {'status': 'skipped_by_user'}
            report['original'] = {'status': 'installing_evaluation_RPM' if args.original_rpm else 'not_supplied_private_artifact'}
            checkpoint(journal, report)
            report['original'] = install_original(journal, args.original_rpm, report)
            failed = any(p['status'] in {'failed_or_cancelled', 'failed_missing_pkexec_or_dnf', 'query_failed'}
                         for row in report['features'] for p in row['packages'])
            partial = any(row['selected'] and row['status'] != 'providers_installed' for row in report['features'])
            failed = failed or report['addon']['status'].startswith('failed') or report['original']['status'].startswith('failed')
            report['status'] = 'finished_with_failures' if failed else 'finished_with_unavailable_or_blocked_features' if partial else 'selected_providers_complete_not_full_desktop'
            return journal.directory, 2 if failed or partial else 0
        except (Exception, KeyboardInterrupt) as error:
            report['status'] = 'interrupted_inspect_before_retry' if isinstance(error, KeyboardInterrupt) else 'failed'
            report['error'] = str(error) or type(error).__name__
            for row in report['features']:
                for pkg in row['packages']:
                    if pkg['status'] == 'installing':
                        pkg['status'] = 'interrupted_or_uncertain'
            for key in ['addon', 'original']:
                if report.get(key, {}).get('status', '').startswith('installing'):
                    report[key]['status'] = 'interrupted_or_failed_inspect_journal'
            journal.event('run_error', error=report['error'])
            return journal.directory, 2
        finally:
            if before is not None:
                try:
                    after = installed_inventory(journal)
                    if args.action == 'install':
                        for row in report['features']:
                            for pkg in row['packages']:
                                if pkg['ecosystem'] == 'rpm' and pkg['status'] in {'installed', 'already_installed'}:
                                    found = {k: v for k, v in after.items() if k.rsplit('.', 1)[0] == pkg['package']}
                                    pkg['final_installed_versions'] = found
                                    if not found:
                                        pkg['status'] = 'missing_at_final_verification'
                                        report['status'] = 'finished_with_failures'
                            row['status'] = feature_status(row)
                    write_json(journal.directory / 'rpm-after.json', after)
                    write_json(journal.directory / 'rpm-delta.json', inventory_delta(before, after))
                except (Exception, KeyboardInterrupt) as error:
                    report['final_inventory_error'] = str(error)
            if flat_before is not None:
                try:
                    flat_after = flatpak_snapshot(journal)
                    write_json(journal.directory / 'flatpak-after.json', flat_after)
                    old = set(flat_before.get('list_all_columns', '').splitlines())
                    new = set(flat_after.get('list_all_columns', '').splitlines())
                    write_json(journal.directory / 'flatpak-delta.json', {
                        'added_or_changed_rows': sorted(new - old),
                        'removed_or_changed_rows': sorted(old - new),
                        'includes_applications_and_runtimes': True,
                        'note': 'All-columns row diff; compare snapshots/command logs for exact refs and changes.'})
                except (Exception, KeyboardInterrupt) as error:
                    report['final_flatpak_inventory_error'] = str(error)
            report['finished_at'] = now()
            checkpoint(journal, report)
            journal.event('run_finished', status=report['status'])
            print('HASIL:', report['status'], '\nLOG:', journal.directory, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['list', 'plan', 'install', 'rollback-local'])
    parser.add_argument('--features', default=','.join(DEFAULTS), help='Comma-separated IDs or all. Default: low-administration provider subset; not all features.')
    parser.add_argument('--flatpak', action='store_true', help='Allow user Flatpak only if an official user flathub remote already exists; never remote-add')
    parser.add_argument('--skip-addon', action='store_true')
    parser.add_argument('--original-rpm', type=Path, help='Optional PRIVATE authenticated evaluation5.5.10 local RPM; no automatic profile apply')
    parser.add_argument('--run', help='Exact prior run ID for rollback-local')
    args = parser.parse_args()
    if args.action == 'list':
        for f in features():
            print(f['id'] + ': ' + f['name'] + (' [BLOCKED: ' + BLOCKED[f['id']] + ']' if f['id'] in BLOCKED else ' [provider installation only]'))
        return 0
    try:
        directory, code = run(args)
        final = json.loads((directory / 'report.json').read_text())
        if final['status'] in {'failed', 'finished_with_failures', 'interrupted_inspect_before_retry'} or final.get('final_inventory_error') or final.get('final_flatpak_inventory_error'):
            return 2
        return code
    except (Exception, KeyboardInterrupt) as error:
        print('STOP:', str(error) or type(error).__name__, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
