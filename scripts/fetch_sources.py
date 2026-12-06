#!/usr/bin/env python3
"""Read source identifiers from Actions secrets/environment; never print identifiers."""
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.request

SOURCES = [
    ('RAPORT_SOURCE_FILE_ID', 'desert-os.tar.gz', b'\x1f\x8b', 228153233),
    ('RAPORT_PREVIOUS_FILE_ID', 'previous.zip', b'PK', 1621404),
]

def main():
    root = Path('work/raw'); root.mkdir(parents=True, exist_ok=True)
    manifest = []
    for variable, name, magic, expected in SOURCES:
        ident = os.environ.get(variable, '')
        if not re.fullmatch(r'[A-Za-z0-9_-]{10,120}', ident):
            raise RuntimeError('Missing/invalid source identifier in secret: ' + variable)
        url = f'https://drive.usercontent.google.com/download?id={ident}&export=download&confirm=t'
        path = root / name
        digest = hashlib.sha256(); size = 0
        try:
            with urllib.request.urlopen(url, timeout=90) as response, path.open('wb') as out:
                first = response.read(65536)
                if not first.startswith(magic):
                    raise RuntimeError('Drive returned HTML/access page instead of archive')
                chunk = first
                while chunk:
                    size += len(chunk)
                    if size > 350 * 1024**2:
                        raise RuntimeError('Source exceeds size budget')
                    out.write(chunk); digest.update(chunk)
                    chunk = response.read(1024**2)
            if size != expected:
                raise RuntimeError('Source size changed; review before importing')
        except Exception as exc:
            path.unlink(missing_ok=True)
            # Do not expose raw request URLs/source identifiers in public tracebacks.
            raise RuntimeError(f'Failed to retrieve {name}: {type(exc).__name__}; details suppressed for privacy') from None
        manifest.append({'name': name, 'size': size, 'sha256': digest.hexdigest()})
        print(f'Downloaded reviewed source {name}: {size} bytes; source location is private')
    lock = json.loads(Path('sources.lock.json').read_text())
    for record in manifest:
        if lock.get(record['name']) != record['sha256']:
            raise RuntimeError('Source SHA256 differs from reviewed source lock')
    Path('work/source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')

if __name__ == '__main__':
    main()
