#!/usr/bin/env python3
"""Fail on credential literals or forbidden bundled private archive data."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {'.iso', '.squashfs', '.zip', '.gz', '.pem', '.key', '.nmconnection'}
PATTERNS = [re.compile(rb'(?:drive\.google\.com/(?:file/d/|uc\?id=)|drive\.usercontent[^\s]*[?&]id=)[A-Za-z0-9_-]{15,}'), re.compile(rb'github_(?:pat)_[A-Za-z0-9_]{30,}'),
            re.compile(rb'gh[pousr]_[A-Za-z0-9]{30,}'),
            re.compile(rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----')]

def main():
    files = []
    for name in ('.github', 'scripts', 'ci', 'src', 'tests', 'docs'):
        files.extend(p for p in (ROOT / name).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    files += [ROOT / name for name in ('README.md', 'LICENSE', 'sources.lock.json')]
    for path in files:
        if path.suffix in FORBIDDEN or path.stat().st_size > 2 * 1024**2:
            raise SystemExit(f'Forbidden source payload: {path.relative_to(ROOT)}')
        data = path.read_bytes()
        if any(pattern.search(data) for pattern in PATTERNS):
            raise SystemExit(f'Credential-like literal: {path.relative_to(ROOT)}')
    print(f'Repository safety checks passed for {len(files)} source files; raw backups are not included.')

if __name__ == '__main__':
    main()
