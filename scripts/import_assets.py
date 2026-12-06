#!/usr/bin/env python3
"""Strict asset-only nested-tar importer. No extractall, no personal files."""
import argparse
import hashlib
import io
import json
import posixpath
import tarfile
from pathlib import Path, PurePosixPath

MAPPINGS = {
    'usr/share/themes/DESERT/': '.themes/DESERT/',
    'usr/share/themes/DESERT-Dark/': '.themes/DESERT-Dark/',
    'usr/share/icons/DESERT/': '.local/share/icons/DESERT/',
    'usr/share/icons/DESERT-Dark/': '.local/share/icons/DESERT-Dark/',
    'usr/share/icons/DESERT-Dark-Glass/': '.local/share/icons/DESERT-Dark-Glass/',
    'usr/share/fonts/truetype/DESERT/': '.local/share/fonts/DESERT/',
}
EXTENSIONS = {'.css', '.svg', '.png', '.jpg', '.jpeg', '.xpm', '.ttf', '.otf',
              '.theme', '.ini', '.rc', '.xml', '.gresource', '.cur', '.gif'}
NAMES = {'gtkrc', 'themerc', 'license', 'copying', 'authors', 'copyright', 'readme'}

def mapped(name):
    p = PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts:
        return None
    name = str(p)
    for source, destination in MAPPINGS.items():
        if name.startswith(source):
            rel = name[len(source):]
            if not rel:
                return None
            result = destination + rel
            return result, destination.rstrip('/')
    return None

def allowed_file(name):
    p = PurePosixPath(name)
    return (p.suffix.lower() in EXTENSIONS or p.name.lower() in NAMES
            or '/cursors/' in name)

def import_tar(archive, destination):
    dest = Path(destination)
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise ValueError('Output must be an empty directory')
    copied, pending, total, manifest = 0, [], 0, []
    with tarfile.open(archive, 'r:gz') as outer:
        member = outer.getmember('backup-sistem-modif.tar.gz')
        if not member.isfile() or member.size > 300 * 1024**2:
            raise ValueError('Unexpected nested archive')
        data = outer.extractfile(member).read()
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as inner:
        for i, item in enumerate(inner):
            if i > 100000:
                raise ValueError('Too many archive entries')
            mapping = mapped(item.name)
            if not mapping:
                continue
            name, anchor = mapping
            if not allowed_file(name):
                continue
            path = dest / name
            if item.islnk():
                target_mapping = mapped(item.linkname)
                if target_mapping and target_mapping[1] == anchor and allowed_file(target_mapping[0]):
                    target_name = target_mapping[0]
                    relative = posixpath.relpath(target_name, posixpath.dirname(name))
                    pending.append((path, relative, dest / target_name))
            elif item.issym():
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), item.linkname))
                if item.linkname.startswith('/') or not target.startswith(anchor + '/'):
                    continue
                pending.append((path, item.linkname, dest / target))
            elif item.isfile():
                total += item.size
                if item.size > 32 * 1024**2 or total > 768 * 1024**2:
                    raise ValueError('Asset size budget exceeded')
                path.parent.mkdir(parents=True, exist_ok=True)
                if path.exists() or path.is_symlink():
                    raise ValueError('Duplicate asset path')
                content = inner.extractfile(item).read()
                # CSS must not load remote resources into the desktop.
                if path.suffix == '.css' and any(x in content.lower() for x in (b'https://', b'http://')):
                    # Comments often contain attribution URLs. Only reject CSS url/import fetches.
                    import re
                    if re.search(rb'(?:url\s*\(\s*[\'\"]?|@import\s+[\'\"])(?:https?:|//)', content, re.I):
                        raise ValueError('Remote CSS asset reference requires manual review')
                path.write_bytes(content); path.chmod(0o644)
                copied += 1
                manifest.append({'path': name, 'sha256': hashlib.sha256(content).hexdigest()})
    # Resolve safe links iteratively; never preserve dangling/outside links.
    for _ in range(12):
        rest = []
        for path, text, target in pending:
            if target.exists() and target.resolve().is_relative_to(dest.resolve()):
                path.parent.mkdir(parents=True, exist_ok=True)
                if path.exists() or path.is_symlink():
                    raise ValueError('Duplicate link path')
                path.symlink_to(text)
            else:
                rest.append((path, text, target))
        if len(rest) == len(pending):
            break
        pending = rest
    for required in ('.themes/DESERT-Dark/gtk-3.0/gtk.css',
                     '.themes/DESERT-Dark/xfwm4/themerc',
                     '.local/share/icons/DESERT-Dark/index.theme'):
        if not (dest / required).is_file():
            raise ValueError(f'Required asset missing: {required}')
    report = {'regular_files': copied, 'regular_bytes': total,
              'unresolved_links_skipped': len(pending), 'assets': manifest,
              'license_status': 'Unverified upstream asset licenses; private evaluation only',
              'not_imported': ['browser profiles', 'network connections', 'all /etc settings',
                               'autostart commands', 'upstream executables', 'upstream dconf']}
    return report

def main():
    p = argparse.ArgumentParser(); p.add_argument('archive'); p.add_argument('destination')
    a = p.parse_args()
    report = import_tar(a.archive, a.destination)
    Path('work/asset-manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'assets'}, indent=2))

if __name__ == '__main__':
    main()
