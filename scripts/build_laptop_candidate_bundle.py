#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a bounded source-only ZIP; never include private assets, RPMs or credentials."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    'scripts/laptop_installer.py', 'scripts/laptop_preflight.py', 'scripts/pasang-kandidat.sh',
    'src/powertools_addon/powertools.py', 'src/powertools_addon/features.json',
    'src/powertools_addon/LICENSE', 'src/powertools_addon/NOTICE.md',
    'src/powertools_addon/desert-power-tools.svg', 'tests/test_laptop_installer.py',
    'docs/LAPTOP-CANDIDATE-INSTALLER.md',
]
INTRO = '''# Pemasang kandidat laptop Desert — versi0.1.0

BUKAN installer desktop DesertOS penuh atau implementasi33 fitur lengkap.
Provider fitur yang tersedia dan GUI add-on bisa dipasang; shell/layout asli dipertahankan.
Aset/RPM asli privat tidak dibundel. Baca docs/LAPTOP-CANDIDATE-INSTALLER.md terlebih dahulu.

Target Fedora45/Xfce/X11/x86_64/SELinux Enforcing. Tanpa sudo pada perintah awal.
Backup data penting. Pastikan internet/daya/ruang cukup. DNF meminta autentikasi normal
serta konfirmasi transaksi; tidak ada persetujuan paket otomatis.

Setelah mengekstrak ZIP, buka terminal di direktori ini:

    sha256sum -c SHA256SUMS
    python3 scripts/laptop_installer.py plan --features all
    bash scripts/pasang-kandidat.sh

Saat diminta, ketik PASANG KANDIDAT hanya sesudah meninjau rencana.
Pilihan lebih kecil: python3 scripts/laptop_installer.py install --features browsers,notes,downloader
Semua33 entri dilaporkan; diblokir/belum tersedia bukan dianggap terpasang.
Flatpak opsional: --flatpak, hanya remote user flathub resmi yang SUDAH ada.

Log lengkap: ~/.local/state/desert-laptop-installer/<RUN-ID>/
Baca report.txt/report.json, events.jsonl, stdout/stderr, rpm-before/after/delta.
Local-backup/rollback hanya file GUI/launcher, BUKAN rollback paket/sistem.

    python3 scripts/laptop_installer.py rollback-local --run ID-RUN-INSTALL

Jangan mengganti ID dengan nama direktori lain atau menghapus paket massal dari log.
Jika terputus, periksa DNF/Flatpak/jurnal sebelum mengulang. Log tidak diupload otomatis.
Instalasi/auth/login/GPU/SELinux nyata tetap memerlukan pengujian di laptop Anda.

Lisensi: installer/integrasi/add-on GPL-3.0-or-later, lihat LICENSE-GPL-3.0.
Preflight port asli MIT, lihat LICENSE-MIT. Atribusi upstream ada pada NOTICE add-on.
'''


def build(destination, commit, run):
    if not re.fullmatch(r'[0-9a-f]{40}', commit) or not str(run).isdigit():
        raise ValueError('Use an actual full source commit and workflow run ID')
    data = {}
    for rel in FILES:
        path = ROOT / rel
        if path.is_symlink() or not path.is_file():
            raise ValueError('Missing/symlink source: ' + rel)
        data[rel] = path.read_bytes()
    data['README.md'] = INTRO.encode()
    data['LICENSE-GPL-3.0'] = (ROOT / 'src/powertools_addon/LICENSE').read_bytes()
    data['LICENSE-MIT'] = (ROOT / 'LICENSE').read_bytes()
    manifest = {'schema': 1, 'version': '0.1.0', 'source_commit': commit,
                'source_workflow_run': int(run), 'private_assets_bundled': False,
                'full_desktop': False, 'all_catalogue_features_functional': False,
                'files': {name: {'SHA256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
                          for name, raw in sorted(data.items())}}
    data['MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    data['SHA256SUMS'] = ''.join(hashlib.sha256(raw).hexdigest() + '  ' + name + '\n'
                               for name, raw in sorted(data.items())).encode()
    destination = Path(destination)
    if destination.suffix != '.zip' or destination.resolve().is_relative_to(ROOT):
        raise ValueError('Write the downloadable ZIP outside public source tree')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(data.items()):
            item = zipfile.ZipInfo('desert-laptop-candidate-0.1.0/' + name, (2026, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            archive.writestr(item, raw)
    with zipfile.ZipFile(destination) as archive:
        assert archive.testzip() is None
        for name, raw in data.items():
            assert archive.read('desert-laptop-candidate-0.1.0/' + name) == raw
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    destination.with_suffix('.zip.sha256').write_text(digest + '  ' + destination.name + '\n')
    return {'file': str(destination), 'bytes': destination.stat().st_size, 'SHA256': digest,
            'source_commit': commit, 'source_workflow_run': int(run), 'source_only': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--run', required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.commit, args.run), indent=2))
