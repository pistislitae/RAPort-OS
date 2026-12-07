#!/usr/bin/env python3
"""Seal ORIGINAL plugin screenshots/logs; publish only a typed load-test matrix."""
import hashlib
import json
import os
from pathlib import Path
import tarfile
from nacl.public import PublicKey, SealedBox
from desert_binary_probe import PLUGINS

root=Path(os.environ['PROBE_EVIDENCE'])
out=Path('artifacts/desert-binary-probe');out.mkdir(parents=True,exist_ok=True)
rows=[]
for ident in PLUGINS:
    p=root/ident/'result.json'
    try:
        r=json.loads(p.read_text())
    except (OSError,ValueError):r={}
    row={'plugin':ident}
    for field in ['probe_completed','original_hash_preserved','loader_dependencies_resolved','plugin_mapped','panel_alive']:
        row[field]=r.get(field) is True
    row['complete_functionality_verified']=False
    rows.append(row)
report={'target':'Fedora45-Spin-XFCE-X11','mode':'original Ubuntu ELF binary-compatibility pilot, NOT a source rebuild',
        'runtime_libraries':'native Fedora45; Ubuntu GTK/glibc not bundled',
        'runtime_isolation':{'network':'none','user_uid':1000,'rootfs':'read-only','capabilities':'all dropped',
                             'no_new_privileges':True,'host_display_or_bus_mounted':False,'credentials_passed_to_original_code':False},
        'plugins':rows,'loadable_plugins':sum(r['plugin_mapped'] and r['panel_alive'] for r in rows),
        'native_source_rebuild_performed':False,'full_behavior_parity_proven':False,
        'video_login_verified':False,'physical_gpu_verified':False,
        'limits':['Mapped original SO is load evidence only, not every function passing',
                  'Exact desktop layout/themes/helper integration and interactive actions need separate tests',
                  'Original plugin screenshots and diagnostic text are encrypted, not public raw artifacts',
                  'No production RPM or redistribution-license clearance follows automatically']}
package=root.parent/'original-plugin-probe.tar.gz'
with tarfile.open(package,'w:gz') as tar:
    for p in root.rglob('*'):
        if p.is_file() and not p.is_symlink():tar.add(p,arcname='original-plugin-probe/'+p.relative_to(root).as_posix(),recursive=False)
if package.stat().st_size>8*1024**2:raise RuntimeError('Probe evidence exceeds 8MiB publication cap')
box=SealedBox(PublicKey(bytes.fromhex(os.environ['RAPORT_REVIEW_PUBLIC_KEY'])))
sealed=box.encrypt(package.read_bytes());(out/'original-plugin-probe.tar.gz.sealed').write_bytes(sealed)
report['sealed_evidence_sha256']=hashlib.sha256(sealed).hexdigest()
(out/'compatibility-status.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
