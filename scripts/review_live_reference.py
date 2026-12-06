#!/usr/bin/env python3
"""Actions-only private reference review. Never execute input files or publish raw metadata."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request

WORK = Path('work/private-live-review')
OUT = Path('artifacts/live-review')
PLUGINS = {'libdesertglobalmenu.so', 'libdesertweather.so', 'libdesertcontrolcenter.so', 'libdesertdatetime.so', 'libdesertmenu.so', 'libdesertapp.so'}


def main():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Private archive processing is restricted to the Actions job')
    release = Path('/etc/os-release').read_text()
    if 'ID=fedora\n' not in release or 'VERSION_ID=45\n' not in release:
        raise RuntimeError('This job must use Fedora 45')
    ident = os.environ.get('RAPORT_LIVE_FILE_ID', '')
    expected = os.environ.get('RAPORT_LIVE_SHA256', '')
    public = os.environ.get('RAPORT_REVIEW_PUBLIC_KEY', '')
    if not re.fullmatch('[A-Za-z0-9_-]{10,120}', ident) or not re.fullmatch('[0-9a-f]{64}', expected) or not re.fullmatch('[0-9a-fA-F]{64}', public):
        raise RuntimeError('Missing protected input configuration')
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    archive = WORK / 'reference.tar.gz'
    digest = hashlib.sha256()
    size = 0
    url = 'https://drive.usercontent.google.com/download?id=' + ident + '&export=download&confirm=t'
    with urllib.request.urlopen(url, timeout=120) as response, archive.open('wb') as target:
        for block in iter(lambda: response.read(1024**2), b''):
            size += len(block)
            if size > 400 * 1024**2:
                raise RuntimeError('Download budget exceeded')
            digest.update(block)
            target.write(block)
    if digest.hexdigest() != expected:
        raise RuntimeError('Protected reference checksum mismatch; refusing inspection')
    print('Protected archive downloaded and SHA256 verified; location and hash withheld.', flush=True)
    root = WORK / 'review'
    root.mkdir()
    uncompressed = 0
    copied = 0
    members = 0
    skipped_special = 0
    source_manifest = None
    reference_summary = None
    components = []
    for_private = []
    with tarfile.open(archive, 'r|gz') as source:
        for member in source:
            members += 1
            if members > 250000:
                raise RuntimeError('Archive member budget exceeded')
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts or not path.parts:
                raise RuntimeError('Unsafe archive path; refusing input')
            if member.isdir():
                continue
            if not member.isfile() or member.issym() or member.islnk():
                skipped_special += 1
                continue
            uncompressed += member.size
            if uncompressed > 1024**3:
                raise RuntimeError('Expanded archive budget exceeded')
            relative = PurePosixPath(*path.parts[1:])
            if not str(relative) or str(relative) == '.':
                continue
            metadata = (str(relative) in {'SUMMARY.json', 'file-manifest.json', 'elf-static-analysis.json', 'README.md'} or str(relative).startswith('runtime/'))
            component = (str(relative).startswith('files/') and (relative.name in PLUGINS or '/usr/local/bin/' in str(relative) or '/etc/xdg/xfce4/' in str(relative) or '/USER_HOME/.config/xfce4/' in str(relative) or '/usr/share/xfce4/panel/plugins/' in str(relative)))
            screenshot = str(relative).startswith('screenshots/') and relative.suffix == '.png'
            if not (metadata or component or screenshot):
                continue
            if member.size > 64 * 1024**2 or copied + member.size > 112 * 1024**2:
                for_private.append({'path': str(relative), 'status': 'review_transfer_budget_omitted'})
                continue
            stream = source.extractfile(member)
            if stream is None:
                continue
            data = stream.read(member.size + 1)
            if len(data) != member.size:
                raise RuntimeError('Invalid archive member length')
            dest = root / str(relative)
            if not dest.resolve().is_relative_to(root.resolve()):
                raise RuntimeError('Unsafe review destination')
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            dest.chmod(0o600)
            copied += len(data)
            if str(relative) == 'file-manifest.json':
                source_manifest = json.loads(data)
            elif str(relative) == 'SUMMARY.json':
                reference_summary = json.loads(data)
            if component and data.startswith(b'\x7fELF'):
                result = subprocess.run(['readelf', '-h', '-d', '--version-info', str(dest)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
                needed = sorted(set(re.findall(r'\(NEEDED\).*?\[(.*?)\]', result.stdout)))
                components.append({'path': str(relative), 'needed': needed, 'metadata_read_ok': result.returncode == 0, 'readelf': result.stdout})
    if not isinstance(reference_summary, dict) or not isinstance(source_manifest, list):
        raise RuntimeError('Required reference metadata is missing or invalid')
    providers = {}
    for name in sorted({name for component in components for name in component['needed']}):
        if not re.fullmatch(r'[A-Za-z0-9_.+-]{1,150}', name):
            raise RuntimeError('Unexpected SONAME')
        result = subprocess.run(['dnf', '-q', 'repoquery', '--available', '--whatprovides', name + '()(64bit)', '--qf', '%{name}-%{version}-%{release}.%{arch}' + chr(10)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
        providers[name] = {'ok': result.returncode == 0, 'packages': sorted(set(result.stdout.strip().splitlines())) if result.returncode == 0 else []}
    plugins = [row for row in components if PurePosixPath(row['path']).name in PLUGINS]
    analysis = {'components': components, 'fedora_providers': providers, 'omissions': for_private,
                'upstream_execution': False, 'target_runtime': 'Fedora45',
                'limits': ['All user-derived paths/config/runtime/screenshot evidence is encrypted, not printed',
                           'Provider availability does not prove ABI, behavior, safety, license or native rebuildability',
                           'Source screenshot, if any, is private evidence only; never a Fedora result screenshot']}
    (root / 'agent-static-review.json').write_text(json.dumps(analysis, indent=2))
    private_bundle = WORK / 'review.tar.gz'
    with tarfile.open(private_bundle, 'w:gz') as target:
        target.add(root, arcname='private-live-reference-review')
    from nacl.public import PublicKey, SealedBox
    (OUT / 'private-live-review.tar.gz.sealed').write_bytes(SealedBox(PublicKey(bytes.fromhex(public))).encrypt(private_bundle.read_bytes()))
    public_result = {'private_reference_sha256_verified': True, 'archive_members_checked': members,
                     'special_members_skipped': skipped_special, 'custom_panel_plugins_reviewed': len(plugins),
                     'elf_components_reviewed': len(components), 'sonames_queried': len(providers),
                     'sonames_without_provider': sum(v['ok'] and not v['packages'] for v in providers.values()),
                     'provider_query_failures': sum(not v['ok'] for v in providers.values()),
                     'raw_input_executed': False, 'raw_paths_or_screenshots_published': False,
                     'encrypted_private_report_created': True,
                     'runtime_compatibility_proven': False, 'native_plugin_rebuild_performed': False}
    (OUT / 'public-result.json').write_text(json.dumps(public_result, indent=2))
    print(json.dumps(public_result), flush=True)
    shutil.rmtree(WORK)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        # Exception strings can contain private Drive URLs, file paths or file data.
        print('Private reference review failed; details withheld. No raw error, URL, path or input content is published.', file=sys.stderr)
        shutil.rmtree(WORK, ignore_errors=True)
        shutil.rmtree(OUT, ignore_errors=True)
        sys.exit(1)
