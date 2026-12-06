#!/usr/bin/env python3
"""Seal private compose logs and any candidate ISO. Never emit raw logs or keys."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile


def main():
    from nacl.public import PublicKey, SealedBox
    output = Path('artifacts/live-build')
    output.mkdir(parents=True, exist_ok=True)
    logbundle = io.BytesIO()
    with tarfile.open(fileobj=logbundle, mode='w:gz') as archive:
        for path in [Path('work/rpm-build.log'), Path('work/compose.log'), Path('work/live-compose/vm-console.log')]:
            if not path.is_file():
                continue
            # Bound log transfer. Paths/diagnostic contents remain encrypted.
            with path.open('rb') as source:
                source.seek(max(0, path.stat().st_size - 8 * 1024**2))
                data = source.read()
            info = tarfile.TarInfo(path.name)
            info.mode = 0o600
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    box = SealedBox(PublicKey(bytes.fromhex(os.environ['RAPORT_REVIEW_PUBLIC_KEY'])))
    (output / 'private-build-logs.tar.gz.sealed').write_bytes(box.encrypt(logbundle.getvalue()))
    candidates = list(Path('work/live-compose').glob('*.iso'))
    success = os.environ.get('COMPOSE_SUCCESS') == 'true' and len(candidates) == 1
    report = {'target': 'Fedora45-XFCE-X11', 'experimental_remix_not_official_spin': True,
              'compose_succeeded': success, 'iso_encrypted': False,
              'ubuntu_elf_imported': False, 'personal_live_audit_imported_into_iso': False,
              'boot_test_performed': False, 'physical_gpu_test_performed': False,
              'complete_desertos_parity': False, 'contains_private_evaluation_visual_assets': success,
              'unverified_third_party_asset_licenses': True}
    vm_status = Path('artifacts/live-vm/vm-status.json')
    if vm_status.is_file():
        report['vm_display_observation'] = json.loads(vm_status.read_text())
        report['boot_test_performed'] = report['vm_display_observation'].get('qemu_started', False)
    if success:
        iso = candidates[0]
        digest = hashlib.sha256()
        with iso.open('rb') as source:
            for block in iter(lambda: source.read(1024**2), b''):
                digest.update(block)
        report.update(iso_size_bytes=iso.stat().st_size, iso_sha256=digest.hexdigest())
        password = os.environ.get('RAPORT_ISO_PASSPHRASE', '')
        if len(password) < 48:
            raise RuntimeError('Missing protected output encryption key')
        encrypted = output / 'RAPort-XFCE-45-evaluation.iso.gpg'
        result = subprocess.run(['gpg', '--batch', '--yes', '--pinentry-mode', 'loopback', '--passphrase-fd', '0', '--symmetric', '--cipher-algo', 'AES256', '--compress-algo', 'none', '--output', str(encrypted), str(iso)], input=password.encode() + b'\n', stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            encrypted.unlink(missing_ok=True)
            raise RuntimeError('ISO encryption failed')
        report['iso_encrypted'] = True
        iso.unlink()
    (output / 'build-status.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('Build output sealing failed. No raw error details or key values are printed.', file=sys.stderr)
        sys.exit(1)
