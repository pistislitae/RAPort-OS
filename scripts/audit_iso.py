#!/usr/bin/env python3
"""Inventory an official ISO on Actions, without running any upstream binaries."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import urllib.request

NAME = 'DESERT_5.5.2_26.04_LTS_amd64.iso'
BASE = 'https://downloads.sourceforge.net/project/desert-os-linux/release/'
WORK = Path('work/iso-audit')
OUT = Path('artifacts/upstream-audit')

def download(url, path, budget):
    count = 0
    with urllib.request.urlopen(url, timeout=120) as response, path.open('wb') as out:
        while chunk := response.read(1024**2):
            count += len(chunk)
            if count > budget:
                raise RuntimeError('Download exceeds budget')
            out.write(chunk)

def main():
    WORK.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    checksum = WORK / (NAME + '.sha256')
    download(BASE + NAME + '.sha256', checksum, 16384)
    text = checksum.read_text()
    matches = re.findall(r'\b[0-9a-fA-F]{64}\b', text)
    if len(matches) != 1:
        raise RuntimeError('Upstream SHA256 file format needs manual review')
    iso = WORK / NAME
    download(BASE + NAME, iso, 5 * 1024**3)
    digest = hashlib.file_digest(iso.open('rb'), 'sha256').hexdigest()
    if digest.lower() != matches[0].lower():
        raise RuntimeError('Upstream ISO SHA256 mismatch')
    # Checksums from the same host ensure consistency, not independent authenticity.
    subprocess.run([shutil.which('7z') or shutil.which('7zz') or shutil.which('7za') or '7z', 'x', '-y', '-o' + str(WORK / 'extracted'), str(iso), 'casper/*.squashfs'], check=True,
                   stdout=subprocess.DEVNULL)
    squash = sorted((WORK / 'extracted').rglob('*.squashfs'))
    if not squash:
        raise RuntimeError('No casper squashfs found; review ISO layout')
    selected = []
    for index, filesystem in enumerate(squash):
        # Inventory only: no root filesystem extraction, no execution or chroot.
        listing = subprocess.run(['unsquashfs', '-ll', str(filesystem)], check=True,
                                 stdout=subprocess.PIPE, text=True).stdout
        lines = []
        for line in listing.splitlines():
            lower = line.lower()
            if any(term in lower for term in ['usr/local/bin/desert', 'xfce4/panel/plugins/',
                                               'usr/lib/x86_64-linux-gnu/xfce4/panel/',
                                               'usr/share/doc/desert', 'usr/share/desert',
                                               'usr/share/backgrounds/', 'usr/share/wallpapers/']):
                lines.append(line)
        (OUT / f'system-visual-inventory-{index}.txt').write_text('\n'.join(lines) + '\n')
        selected.append({'filesystem': filesystem.name, 'selected_inventory_entries': len(lines)})
    report = {'iso': NAME, 'sha256': digest, 'checksum_match': True,
              'verification_limit': 'Checksum fetched from same upstream host, not independently signed',
              'filesystems': selected, 'binaries_executed': False,
              'purpose': 'Locate missing custom applications/plugins; not an automatic Fedora binary port',
              'next_step': 'Review source and licenses; rebuild source against Fedora libraries, never copy Ubuntu .so blindly'}
    (OUT / 'audit.json').write_text(json.dumps(report, indent=2) + '\n')
    shutil.rmtree(WORK)
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
