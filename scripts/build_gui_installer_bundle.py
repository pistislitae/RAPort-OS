#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reproducible RAPort OS GUI installer bundle builder (1.0.1).
Default mode produces a clean public source bundle (no large binaries/secrets).
Pass --with-base-rpm to produce the complete ready-to-run laptop ZIP including base/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

VERSION = '1.0.1'
PREFIX = f'raport-os-gui-installer-{VERSION}/'
EXPECTED_BASE_RPM_NAME = 'raport-os-desktop-1.0.1-1.fc45.x86_64.rpm'
EXPECTED_BASE_RPM_SHA256 = 'c4466a462ea8c09f18ef5940d79d9ab21278cc7bbec1d6940ac2bf297affb3bd'

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    'scripts/application_identity.py',
    'scripts/build_gui_installer_bundle.py',
    'scripts/desert_installer_gui.py',
    'scripts/desert_installer_engine.py',
    'scripts/jalankan-installer-gui.sh',
    'scripts/laptop_installer.py',
    'scripts/laptop_preflight.py',
    'src/raport_super_key/raport-super-key.c',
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

    contents['README.md'] = (f'''# RAPort OS GUI Installer {VERSION} — Universal Fedora 45+ XFCE / DNF5 Laptop Edition

Panduan lengkap langkah demi langkah tersedia di:
  docs/TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md

Cara menjalankan setelah diekstrak (sebagai pengguna desktop biasa, TANPA sudo):

    sha256sum -c SHA256SUMS
    bash scripts/jalankan-installer-gui.sh

Ringkasan pembaruan besar v{VERSION} (RAPort OS Desktop Edition):
- **Perbaikan 1.0.1 — upgrade dari 0.5.0 kini berhasil**: RPM 1.0.0 mengubah symlink
  `/usr/share/icons/DESERT-Dark/apps/scalable` menjadi direktori sehingga RPM menolak transaksi
  (`file ... conflicts with file from package desert-original-evaluation`). Versi 1.0.1 mempertahankan
  symlink asli, builder menolak setiap perubahan tipe direktori <-> symlink, dan installer memeriksa
  konflik tipe ini SEBELUM meminta sandi PolicyKit.
- Rebranding menyeluruh menjadi **RAPort OS 1.0.1** (`raport-os-desktop-1.0.1-1.fc45.x86_64.rpm`,
  otomatis meng-upgrade mulus paket lama `desert-original-evaluation` v0.5.0 melalui DNF5 `Obsoletes`):
  logo vektor tajam huruf **R**, tema `RAPort-Dark`/`RAPort`/`RAPort-White`, wallpaper `RAPort-v1.jpg`,
  lokalisasi penuh Inggris & Bahasa Indonesia (`en`, `en_US`, `id`), dan judul aplikasi RAPort.
- Perbaikan tuntas seluruh ikon App Grid, Control Center, Top Bar, dan Dock:
  cache ikon `%post gtk-update-icon-cache`, fallback `hicolor` + `Adwaita`, perbaikan 47 symlink ikon rusak,
  ikon putih vektor `#ffffff` tajam pada Control Center & Top Bar, ikon vektor 3x3 App Grid, serta penulisan
  nama ikon bertema (`Icon=<stem>`) pada `.desktop` agar seluruh ikon aplikasi tampil penuh di App Grid.
- Tata letak **3-Panel Harmonis RAPort OS** tanpa panel kanan-bawah yang menumpuk:
  1. **Top Bar (`panel-1`)**: Menu logo **R** di kiri, Window Controls, Global Menu, Tray indikator tajam,
     tombol **Control Center** + **Tanggal & Jam 1 baris horizontal** berdampingan di kanan atas (klik
     membuka popup Kalender interaktif).
  2. **Bottom-Left Pill (`panel-2`)**: Tombol Overview (`xfdashboard`) + Cuaca (`desert-weather`).
  3. **Bottom-Center Unified Dock (`panel-3`)**: Dock aplikasi (`docklike`) menyatu harmonis dalam satu
     kapsul kaca membulat bersama pemisah halus dan tombol **App Grid Launcher** (`desert-app`).
- **Dukungan Tombol Keyboard `Super` (Windows) Instan (`raport-super-key`)**: menekan tombol `Super`
  tunggal langsung membuka/menutup App Grid tanpa mengganggu pintasan kombinasi `<Super>+tombol lain`.
- **Sudut Membulat & Bayangan Halus (`desert.conf` izin `0644` + `desert-picom`)**: memperbaiki bug izin
  `0600` pada konfigurasi `picom` sehingga panel, dock, menu popup, dan jendela tampil membulat elegan
  dengan fallback otomatis ke kompositor `xfwm4` pada mesin virtual.

Lisensi integrasi GUI/engine/core/super-key: GPL-3.0-or-later. Preflight: MIT.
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
        'mandatory_RAPort_OS': True,
        'mandatory_Desert': True,
        'DNF_backend': 'DNF5 only',
        'full_raport_os_desktop_profile_applied': True,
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
    parser.add_argument('--with-base-rpm', type=Path, default=None, help='Include verified raport-os-desktop 1.0.1 RPM under base/')
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.commit, args.run, base_rpm=args.with_base_rpm), indent=2))
