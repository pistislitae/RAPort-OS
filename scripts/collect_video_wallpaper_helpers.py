#!/usr/bin/env python3
"""Collect ONLY named video wallpaper helpers as inert data, without running them."""
import hashlib
import io
import json
from pathlib import Path
import tarfile

NAMES = [
    '/usr/local/bin/video-wallpapers', '/usr/bin/video-wallpapers',
    '/usr/local/bin/xwinwrap', '/usr/bin/xwinwrap',
    '/etc/xdg/autostart/desert-video-wallpapers.desktop',
]


def main():
    output = Path('video-wallpaper-helpers.tar.gz')
    if output.exists():
        raise SystemExit('Output already exists; move it aside before collecting again.')
    manifest = []
    with tarfile.open(output, 'x:gz') as archive:
        for name in NAMES:
            path = Path(name)
            row = {'path': name}
            if path.is_symlink():
                row['status'] = 'symlink skipped; no target was followed'
            elif not path.is_file():
                row['status'] = 'not found as a regular file'
            elif path.stat().st_size > 16 * 1024**2:
                row['status'] = 'skipped: size exceeds 16 MiB budget'
            else:
                data = path.read_bytes()
                if len(data) > 16 * 1024**2:
                    raise RuntimeError('File changed beyond size budget')
                row.update(status='collected', size=len(data), sha256=hashlib.sha256(data).hexdigest())
                info = tarfile.TarInfo(name.lstrip('/'))
                info.size = len(data)
                info.mode = 0o644
                archive.addfile(info, io.BytesIO(data))
            manifest.append(row)
        data = json.dumps({'files': manifest, 'execution': False, 'collection_scope': 'fixed system helper paths only'}, indent=2).encode()
        info = tarfile.TarInfo('collection-manifest.json')
        info.size = len(data)
        info.mode = 0o644
        archive.addfile(info, io.BytesIO(data))
    print('Collected inert review archive:', output.resolve())
    print('No helper was run. No browser, credentials or user profiles were collected.')
    print('Upload privately for static review; do not install or execute Ubuntu binaries on Fedora.')


if __name__ == '__main__':
    main()
