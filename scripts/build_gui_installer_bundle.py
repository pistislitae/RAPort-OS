#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reproducible source-only GUI bundle; no private RPM/assets/logs/credentials."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    'scripts/build_gui_installer_bundle.py', 'scripts/desert_installer_gui.py', 'scripts/desert_installer_engine.py',
    'scripts/jalankan-installer-gui.sh', 'scripts/laptop_installer.py', 'scripts/laptop_preflight.py',
    'src/powertools_addon/powertools.py', 'src/powertools_addon/features.json',
    'src/powertools_addon/LICENSE', 'src/powertools_addon/NOTICE.md',
    'src/powertools_addon/desert-power-tools.svg', 'docs/desert-theme-required-hashes.json',
    'docs/GUI-INSTALLER-XFCE-DNF.md', 'tests/test_desert_installer_gui_engine.py',
]


def build(destination, commit, run):
    if not re.fullmatch('[a-f0-9]{40}', commit) or not str(run).isdigit():
        raise ValueError('Actual source commit/run required')
    destination = Path(destination)
    if destination.suffix != '.zip' or destination.resolve().is_relative_to(ROOT):
        raise ValueError('Write ZIP outside public source tree')
    contents = {}
    for rel in FILES:
        path = ROOT / rel
        if path.is_symlink() or not path.is_file():
            raise ValueError('Missing/unsafe source: ' + rel)
        contents[rel] = path.read_bytes()
    contents['README.md'] = ('''# DESERT GUI Installer0.2 — XFCE / DNF5 saja

Baca docs/GUI-INSTALLER-XFCE-DNF.md sebelum memasang. Kandidat, bukan produksi.

Setelah ekstrak, sebagai pengguna desktop biasa (TANPA sudo):

    sha256sum -c SHA256SUMS
    bash scripts/jalankan-installer-gui.sh

Basis DESERT wajib. Pilih aplikasi opsional, periksa rencana, konfirmasi sekali di GUI.
DNF menyimpan rencana tanpa memasang paket, lalu replay memakai autentikasi normal.
Tidak ada Flatpak/APT/desktop GNOME/Plasma, penggantian Python sistem atau bypass SELinux.
Paket asli privat TIDAK DIBUNDEL; tanpanya/tanpa basis asli yang sudah diverifikasi,
GUI akan berhenti sebelum memasang aplikasi. Ini belum installer DESERT lengkap dari nol.
Tidak mengklaim seluruh Winux/Zorin Pro, panel/wallpaper/boot/hardware sudah selesai.

Log lengkap: ~/.local/state/desert-gui-installer/<RUN-ID>/
Gunakan tombol Ekspor log ZIP; tidak ada upload otomatis.
Pulihkan tema memulihkan properti tema, BUKAN rollback paket/sistem.
Jangan gunakan kembali pemasang CLI0.1 untuk seluruh katalog atau hapus paket lama massal.

Lisensi integrasi GUI/engine/core: GPL-3.0-or-later. Preflight: MIT.
Lihat LICENSE-GPL-3.0, LICENSE-MIT dan NOTICE komponen.
''').encode()
    contents['LICENSE-GPL-3.0'] = (ROOT / 'src/powertools_addon/LICENSE').read_bytes()
    mit_license = ROOT / 'LICENSE' if (ROOT / 'LICENSE').is_file() else ROOT / 'LICENSE-MIT'
    contents['LICENSE-MIT'] = mit_license.read_bytes()
    manifest = {'version': '0.2.0', 'source_commit': commit, 'source_workflow_run': int(run),
                'private_original_assets_included': False, 'mandatory_Desert': True,
                'DNF_backend': 'DNF5 only', 'full_Pro_parity': False, 'full_Desert_parity': False,
                'files': {k: {'SHA256': hashlib.sha256(v).hexdigest(), 'bytes': len(v)} for k, v in sorted(contents.items())}}
    contents['MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    contents['SHA256SUMS'] = ''.join(hashlib.sha256(v).hexdigest() + '  ' + k + '\n' for k, v in sorted(contents.items())).encode()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for rel, data in sorted(contents.items()):
            item = zipfile.ZipInfo('desert-gui-installer-0.2.0/' + rel, (2026, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = (0o100755 if rel.endswith('.sh') else 0o100644) << 16
            archive.writestr(item, data)
    with zipfile.ZipFile(destination) as archive:
        assert archive.testzip() is None
        for rel, data in contents.items():
            assert archive.read('desert-gui-installer-0.2.0/' + rel) == data
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    destination.with_suffix('.zip.sha256').write_text(digest + '  ' + destination.name + '\n')
    return {'file': str(destination), 'SHA256': digest, 'bytes': destination.stat().st_size,
            'source_commit': commit, 'source_workflow_run': int(run)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--run', required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.commit, args.run), indent=2))
