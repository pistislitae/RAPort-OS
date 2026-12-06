#!/usr/bin/env python3
"""Extract and inspect official DesertOS components statically. Never execute ELF/scripts."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile
from urllib.parse import urlsplit

from audit_iso import download, NAME, BASE

EXPECTED_SHA256 = 'd217de2c2d1f96025d90c12fcfaa8a0977b64df6c0a3ee429783360e57e20c8d'
WORK = Path('work/deep-iso-review')
OUT = Path('artifacts/deep-iso-review')
SOURCE_SUFFIXES = {'.c', '.h', '.cc', '.cpp', '.hpp', '.vala', '.vapi', '.rs', '.go', '.py', '.js', '.qml'}
BUILD_NAMES = {'meson.build', 'meson_options.txt', 'CMakeLists.txt', 'Makefile', 'configure.ac', 'Cargo.toml', 'go.mod'}
BAD_MEDIA = {'.mp4', '.webm', '.mkv', '.avi', '.mov', '.iso', '.deb', '.rpm'}
FEATURES = {
    'global_menu': ['libdesertglobalmenu.so', 'desert-global-menu.desktop'],
    'weather': ['libdesertweather.so', 'desert-weather.desktop'],
    'adaptive_accent': ['desert-theme-daemon', 'desert-theme-update'],
    'system_menu': ['libdesertmenu.so', 'desert-menu.desktop'],
    'control_center': ['libdesertcontrolcenter.so', 'desert-control-center.desktop'],
    'datetime': ['libdesertdatetime.so', 'desert-datetime.desktop'],
    'app_launcher': ['libdesertapp.so', 'desert-app.desktop'],
    'compositor': ['desert-picom', 'picom'],
    'video_wallpaper': ['video-wallpapers', 'desert-video-wallpapers.desktop'],
    'workspaces_hot_corners': ['desert-corners', 'desert-dynamic-workspaces'],
    'dock_window_controls': ['libdocklike.so', 'libwckbuttons.so', 'libwindowck.so'],
}

def run(argv):
    result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, errors='replace', timeout=150)
    return result.stdout, result.returncode

def source_candidate(name):
    p = PurePosixPath(name)
    lower = name.lower()
    return (('desert' in lower or 'cortile' in lower)
            and (p.suffix in SOURCE_SUFFIXES or p.name in BUILD_NAMES)
            and not name.startswith(('usr/include/', 'var/cache/', 'home/desert/.cache/')))

def license_candidate(name):
    p = PurePosixPath(name)
    return ('desert' in name.lower() and p.suffix.lower() not in {'.svg', '.png', '.jpg', '.gif', '.xpm'}
            and p.name.lower().split('.')[0] in {'copyright', 'license', 'licence', 'copying', 'authors'})

def wanted(name):
    p = PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or '\n' in name:
        return False
    if p.suffix.lower() in BAD_MEDIA:
        return False
    if name.startswith(('etc/NetworkManager/', 'etc/ssh/', 'root/', 'var/log/')):
        return False
    # Only explicit source files may be collected from the bundled desktop account.
    if name.startswith('home/'):
        return source_candidate(name) and not any(x in name for x in ['/.config/', '/.cache/', '/.local/share/keyrings/'])
    if source_candidate(name) or license_candidate(name):
        return True
    if name.startswith(('usr/local/bin/', 'usr/bin/')) and (p.name.startswith('desert') or p.name in {'picom', 'cortile', 'widget', 'xwinwrap', 'video-wallpapers'}):
        return True
    if '/xfce4/panel/plugins/' in name:
        return (p.suffix == '.desktop' or p.name.startswith(('libdesert', 'libdocklike', 'libwck', 'libwindowck', 'libappmenu')))
    if name.startswith('usr/share/desert'):
        return True
    if name.startswith(('usr/share/themes/DESERT/', 'usr/share/themes/DESERT-Dark/')):
        return True
    if name.startswith('usr/share/icons/DESERT'):
        return p.name == 'index.theme'  # Full icon/font bundles are already in the supplied backup.
    if name.startswith(('etc/xdg/xfce4/', 'etc/xdg/picom/', 'etc/picom/', 'usr/share/picom/')):
        return True
    if name.startswith('etc/xdg/autostart/'):
        return p.name.startswith(('desert', 'cortile', 'org.xfce.xfdashboard'))
    if name.startswith('etc/skel/.config/'):
        return any(x in name.lower() for x in ['desert', 'picom', 'xfce4', 'xfdashboard', 'cortile']) and p.suffix in {'.xml', '.rc', '.conf', '.ini', '.css', '.desktop'}
    if name.startswith(('usr/share/applications/', 'usr/share/glib-2.0/schemas/')):
        return any(x in p.name.lower() for x in ['desert', 'picom', 'xfdashboard', 'cortile'])
    if name.startswith(('usr/share/doc/desert', 'usr/share/licenses/desert', 'usr/src/desert', 'usr/local/src/desert', 'opt/desert')):
        return True
    if name.startswith(('etc/systemd/', 'usr/lib/systemd/')):
        return 'desert' in p.name.lower()
    if name.startswith('var/lib/dpkg/info/') and p.name.lower().startswith('desert'):
        return p.suffix in {'.list', '.md5sums'}
    if name == 'var/lib/dpkg/status':
        return True
    if name in {'usr/share/backgrounds/DESERT-default.jpg', 'usr/share/backgrounds/DESERT-v1.jpg'}:
        return True
    if name.startswith(('usr/share/xfdashboard/', 'etc/xdg/xfdashboard/')):
        return True
    return False

def parse_listing(text):
    records = []
    for line in text.splitlines():
        parts = line.split(None, 5)
        if len(parts) != 6 or not parts[5].startswith('squashfs-root/'):
            continue
        if not parts[0].startswith('-'):  # Never request symlinks, devices or special files.
            continue
        try:
            size = int(parts[2])
        except ValueError:
            continue
        records.append({'path': parts[5][len('squashfs-root/'):], 'size': size})
    return records

def inspect_elf(path, relative, private_reports):
    header, _ = run(['readelf', '-h', str(path)])
    dynamic, _ = run(['readelf', '-d', str(path)])
    versions, _ = run(['readelf', '--version-info', str(path)])
    symbols, _ = run(['readelf', '--dyn-syms', '--wide', str(path)])
    strings, _ = run(['strings', '-a', str(path)])
    needed = re.findall(r'\(NEEDED\).*?\[(.*?)\]', dynamic)
    machine = re.search(r'^\s*Machine:\s*(.*)$', header, re.M)
    details = {
        'path': relative, 'needed': needed,
        'machine': machine.group(1).strip() if machine else 'unknown',
        'required_symbol_versions': sorted(set(re.findall(r'\b(?:GLIBC|GLIBCXX|CXXABI)_[0-9.]+', versions))),
        'rpath_runpath': [l.strip() for l in dynamic.splitlines() if 'RPATH' in l or 'RUNPATH' in l],
    }
    # Full extracted strings stay in the encrypted bundle only; may contain embedded service keys.
    stem = relative.replace('/', '__')
    (private_reports / (stem + '.readelf.txt')).write_text(header + '\n' + dynamic + '\n' + versions + '\n' + symbols)
    (private_reports / (stem + '.strings.txt')).write_text(strings)
    urls = re.findall(r'https?://[^\s\"\'<>]+', strings)
    hosts = set()
    for url in urls:
        try:
            host = urlsplit(url).hostname
            if host: hosts.add(host)
        except ValueError:
            pass
    details['referenced_hosts'] = sorted(hosts)
    return details

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local', action='store_true', help='Keep an unencrypted review bundle locally; forbidden in Actions')
    args = parser.parse_args()
    if args.local and os.environ.get('GITHUB_ACTIONS') == 'true':
        raise RuntimeError('Plaintext review bundle publication is forbidden in Actions')
    public_key = os.environ.get('REVIEW_PUBLIC_KEY', '')
    if not args.local and not re.fullmatch('[0-9a-fA-F]{64}', public_key):
        raise RuntimeError('Supply an X25519 recipient public key; never supply the private key')
    WORK.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    iso = WORK / NAME
    checksum = WORK / (NAME + '.sha256')
    download(BASE + NAME + '.sha256', checksum, 16384)
    matches = re.findall(r'\b[0-9a-fA-F]{64}\b', checksum.read_text())
    if matches != [EXPECTED_SHA256]:
        raise RuntimeError('Upstream checksum differs from the previously reviewed ISO lock')
    print('Downloading locked official ISO on GitHub runner...', flush=True)
    download(BASE + NAME, iso, 5 * 1024**3)
    with iso.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != EXPECTED_SHA256:
        raise RuntimeError('ISO SHA256 mismatch')
    seven = shutil.which('7z') or shutil.which('7zz') or shutil.which('7za')
    subprocess.run([seven, 'x', '-y', '-o' + str(WORK / 'iso'), str(iso), 'casper/*.squashfs'],
                   check=True, stdout=subprocess.DEVNULL)
    filesystems = sorted((WORK / 'iso').rglob('*.squashfs'))
    if not filesystems:
        raise RuntimeError('No SquashFS found in expected official ISO layout')
    review = WORK / 'review'; review.mkdir()
    private_reports = review / 'binary-analysis'; private_reports.mkdir()
    all_files, elf_records, sources, licenses, omitted = [], [], [], [], []
    total = 0
    for index, squash in enumerate(filesystems):
        listing, code = run(['unsquashfs', '-ll', str(squash)])
        if code: raise RuntimeError('Cannot read SquashFS inventory')
        records = parse_listing(listing)
        selections = []
        for record in records:
            name, size = record['path'], record['size']
            if source_candidate(name): sources.append(name)
            if license_candidate(name): licenses.append(name)
            if not wanted(name): continue
            if size > 16 * 1024**2 or total + size > 160 * 1024**2:
                omitted.append(record); continue
            total += size; selections.append(record)
        if not selections:
            continue
        names = WORK / f'selection-{index}.txt'
        names.write_text('\n'.join(r['path'] for r in selections) + '\n')
        root = review / f'filesystem-{index}'
        subprocess.run(['unsquashfs', '-no-xattrs', '-no-progress', '-no-wildcards',
                        '-d', str(root), '-ef', str(names), str(squash)],
                       check=True, stdout=subprocess.DEVNULL)
        for record in selections:
            path = root / record['path']
            if not path.exists() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                raise RuntimeError('Missing/unsafe extracted entry')
            if path.stat().st_size != record['size']:
                raise RuntimeError('Extracted file size does not match SquashFS inventory')
            content = path.read_bytes()
            relative = path.relative_to(review).as_posix()
            path.chmod(0o644)  # Review data only; not executable.
            kind, _ = run(['file', '--brief', str(path)])
            row = {'path': relative, 'original_path': record['path'], 'size': len(content),
                   'sha256': hashlib.sha256(content).hexdigest(), 'type': kind.strip()}
            all_files.append(row)
            if content.startswith(b'\x7fELF'):
                elf_records.append(inspect_elf(path, relative, private_reports))
    features = {}
    original_names = {PurePosixPath(f['original_path']).name: f for f in all_files}
    for feature, expected in FEATURES.items():
        features[feature] = {'found': [original_names[n]['original_path'] for n in expected if n in original_names],
                             'not_found': [n for n in expected if n not in original_names]}
    # Package discovery only; no installation or execution of Ubuntu component code.
    packages, code = run(['dnf', '-q', 'repoquery', '--available', '--qf', '%{name}-%{version}-%{release}.%{arch}' + chr(10),
                          '*appmenu*', '*dbusmenu*', '*weather*', '*picom*', '*docklike*', '*xfdashboard*', '*cortile*'])
    report = {
        'iso': NAME, 'sha256': digest, 'checksum_match': True,
        'binaries_executed': False, 'inspection_tools': ['file', 'readelf', 'strings'],
        'files_extracted': len(all_files), 'regular_bytes': total,
        'source_code_candidates': sorted(set(sources)), 'license_candidates': sorted(set(licenses)),
        'features': features, 'elf_components': elf_records,
        'omitted_for_size_budget': omitted,
        'fedora_package_discovery_ok': code == 0,
        'fedora_package_candidates': sorted(set(packages.splitlines())) if code == 0 else [],
        'privacy': 'Raw component files and full strings/readelf reports are encrypted; no user backup is read',
        'limits': ['No ELF execution, ldd or chroot', 'No automatic Fedora compatibility claim',
                   'Source filename candidates do not prove complete rebuildable sources',
                   'Only two static reference wallpapers; full icon/font bundles remain in supplied backup',
                   'Video media omitted; licenses must be reviewed before redistribution'],
    }
    (review / 'file-manifest.json').write_text(json.dumps(all_files, indent=2))
    (review / 'review-report.json').write_text(json.dumps(report, indent=2))
    (OUT / 'safe-report.json').write_text(json.dumps(report, indent=2))
    (OUT / 'extracted-file-inventory.json').write_text(json.dumps(all_files, indent=2))
    package = WORK / 'desert-components-review.tar.gz'
    with tarfile.open(package, 'w:gz') as archive:
        archive.add(review, arcname='desert-components-review', recursive=True)
    if package.stat().st_size > 80 * 1024**2:
        raise RuntimeError('Review transfer exceeds 80 MiB cap')
    if args.local:
        destination = OUT / package.name
        shutil.copy2(package, destination)
        print('Local plaintext review package:', destination, flush=True)
    else:
        from nacl.public import PublicKey, SealedBox
        encrypted = SealedBox(PublicKey(bytes.fromhex(public_key))).encrypt(package.read_bytes())
        (OUT / (package.name + '.sealed')).write_bytes(encrypted)
        print('Encrypted review package produced; private key never entered Actions.', flush=True)
    print(json.dumps({'files_extracted': len(all_files), 'ELF_components': len(elf_records),
                      'source_code_candidates': len(set(sources)), 'license_candidates': len(set(licenses)),
                      'package_bytes': package.stat().st_size, 'binaries_executed': False}), flush=True)
    shutil.rmtree(WORK)

if __name__ == '__main__':
    main()
