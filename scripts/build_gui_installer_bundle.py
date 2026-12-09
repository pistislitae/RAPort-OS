#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reproducible GUI installer bundle builder (0.5.0).
Default mode produces a clean public source bundle (no large binaries/secrets).
Pass --with-base-rpm to produce the complete ready-to-run laptop ZIP including base/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

VERSION = '0.5.0'
PREFIX = f'desert-gui-installer-{VERSION}/'
EXPECTED_BASE_RPM_NAME = 'desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm'
EXPECTED_BASE_RPM_SHA256 = 'dedba3c5498da9eef57e68f11ee57a117510eec79223c41190b48cb73c78b623'

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    'scripts/build_gui_installer_bundle.py',
    'scripts/desert_installer_gui.py',
    'scripts/desert_installer_engine.py',
    'scripts/jalankan-installer-gui.sh',
    'scripts/laptop_installer.py',
    'scripts/laptop_preflight.py',
    'src/powertools_addon/powertools.py',
    'src/powertools_addon/features.json',
    'src/powertools_addon/LICENSE',
    'src/powertools_addon/NOTICE.md',
    'src/powertools_addon/desert-power-tools.svg',
    'docs/desert-theme-required-hashes.json',
    'docs/GUI-INSTALLER-XFCE-DNF.md',
    'docs/TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md',
    'tests/test_desert_installer_gui_engine.py',
]


def build(destination, commit, run, base_rpm=None):
    if not re.fullmatch('[a-f0-9]{40}', commit) or not str(run).isdigit():
        raise ValueError('Actual source commit/run required')
    destination = Path(destination)
    if destination.suffix != '.zip' or destination.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('Write ZIP outside public source tree')

    contents = {}
    for rel in FILES:
        path = ROOT / rel
        if path.is_symlink() or not path.is_file():
            raise ValueError('Missing/unsafe source: ' + rel)
        contents[rel] = path.read_bytes()

    base_included = False
    if base_rpm is not None:
        rpm_path = Path(base_rpm)
        if rpm_path.is_symlink() or not rpm_path.is_file():
            raise ValueError('Missing/unsafe base RPM: ' + str(rpm_path))
        rpm_bytes = rpm_path.read_bytes()
        rpm_sha = hashlib.sha256(rpm_bytes).hexdigest()
        if rpm_sha != EXPECTED_BASE_RPM_SHA256:
            raise ValueError(f'Unexpected base RPM SHA256: {rpm_sha}')
        contents['base/' + EXPECTED_BASE_RPM_NAME] = rpm_bytes
        base_included = True

    contents['README.md'] = (f'''# DESERT GUI Installer {VERSION} — Universal Fedora XFCE / DNF5 Laptop Edition

Panduan lengkap langkah demi langkah tersedia di:
  docs/TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md

Cara menjalankan setelah diekstrak (sebagai pengguna desktop biasa, TANPA sudo):

    sha256sum -c SHA256SUMS
    bash scripts/jalankan-installer-gui.sh

Ringkasan pembaruan v{VERSION} (Universal untuk semua laptop Fedora 45+ XFCE X11):
- Memperbaiki penuh bug upstream `dnf5 install --store` (`@stored_transaction(@commandline)`) yang tidak
  menyalin RPM lokal `desert-original-evaluation` ke folder `packages/` saat `pkexec dnf5 replay`
  (`No such file or directory`), sekaligus menempatkan staging transaksi di `/var/tmp` dengan izin baca
  terverifikasi (`0755`/`0644`) agar berjalan di semua konfigurasi direktori `/home` laptop.
- Menyelaraskan `docs/desert-theme-required-hashes.json` secara presisi dengan payload RPM kandidat
  `desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm` sehingga verifikasi pasca-replay berjalan mulus,
  baik pada laptop baru maupun laptop yang sudah memasang RPM basis pada percobaan sebelumnya.
- Memperbaiki verifikasi `rpm -V` non-root pada berkas `0600` `/usr/local/bin/desert.conf` serta menambahkan
  `--setopt=localpkg_gpgcheck=0` untuk kompatibilitas `rpm 6` Fedora 45 di seluruh laptop.
- Mendukung semua laptop Fedora 45+ XFCE X11 (AMD / Intel / NVIDIA / VM, layar HD / FHD / QHD / 4K HiDPI,
  SELinux Enforcing maupun Permissive, serta deteksi repositori `/usr/share/dnf5/repos.d/`).
- Menerapkan Desktop DESERT Lengkap secara live & atomik tanpa race condition panel: Tema DESERT-Dark,
  Ikon, Kursur, Font, dekorasi XFWM4 tombol kiri (`CHM|`), Wallpaper `DESERT-v1.jpg` di semua monitor,
  dan tata letak 4-Panel Docklike DESERT sesuai resolusi logis layar laptop.
- Menyimpan cadangan penuh di `~/.local/state/desert-gui-installer/<RUN-ID>/theme-backup.json`
  yang dapat dipulihkan kapan saja lewat tombol "Pulihkan tema & panel".

Lisensi integrasi GUI/engine/core: GPL-3.0-or-later. Preflight: MIT.
Lihat LICENSE-GPL-3.0, LICENSE-MIT dan NOTICE komponen.
''').encode()

    contents['LICENSE-GPL-3.0'] = (ROOT / 'src/powertools_addon/LICENSE').read_bytes()
    mit_license = ROOT / 'LICENSE' if (ROOT / 'LICENSE').is_file() else ROOT / 'LICENSE-MIT'
    contents['LICENSE-MIT'] = mit_license.read_bytes()

    manifest = {
        'version': VERSION,
        'source_commit': commit,
        'source_workflow_run': int(run),
        'private_original_assets_included': base_included,
        'base_rpm_included': base_included,
        'mandatory_Desert': True,
        'DNF_backend': 'DNF5 only',
        'full_desert_desktop_profile_applied': True,
        'universal_fedora_xfce_laptop_ready': True,
        'files': {
            k: {'SHA256': hashlib.sha256(v).hexdigest(), 'bytes': len(v)}
            for k, v in sorted(contents.items())
        },
    }
    contents['MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    contents['SHA256SUMS'] = ''.join(
        hashlib.sha256(v).hexdigest() + '  ' + k + '\n'
        for k, v in sorted(contents.items())
    ).encode()

    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED, compresslevel=6 if base_included else 9) as archive:
        for rel, data in sorted(contents.items()):
            item = zipfile.ZipInfo(PREFIX + rel, (2026, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_STORED if rel.endswith('.rpm') else zipfile.ZIP_DEFLATED
            item.external_attr = (0o100755 if rel.endswith(('.sh', '_gui.py')) else 0o100644) << 16
            archive.writestr(item, data)

    with zipfile.ZipFile(destination) as archive:
        assert archive.testzip() is None
        for rel, data in contents.items():
            assert archive.read(PREFIX + rel) == data

    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    destination.with_suffix('.zip.sha256').write_text(digest + '  ' + destination.name + '\n')
    return {
        'version': VERSION,
        'file': str(destination),
        'SHA256': digest,
        'bytes': destination.stat().st_size,
        'base_rpm_included': base_included,
        'source_commit': commit,
        'source_workflow_run': int(run),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--with-base-rpm', type=Path, default=None, help='Include verified desert-original-evaluation 5.5.10 RPM under base/')
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.commit, args.run, base_rpm=args.with_base_rpm), indent=2))
