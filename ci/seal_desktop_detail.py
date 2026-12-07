#!/usr/bin/env python3
"""Publish scoped integrated-test status; seal original images and private diagnostics."""
import hashlib,json,os,tarfile
from pathlib import Path
from nacl.public import PublicKey,SealedBox
root=Path(os.environ['PROBE_EVIDENCE'])
out=Path('artifacts/desert-desktop-detail');out.mkdir(parents=True,exist_ok=True)
p=root/'desktop/desktop-result.json'
r=json.loads(p.read_text()) if p.exists() else {'status':'container-did-not-complete'}
# Only typed test metadata is public. Asset inventory and diagnostics remain sealed.
r['full_desertos_parity']=False
r['original_assets_published_plaintext']=False
package=root.parent/'desktop-detail.tar.gz'
with tarfile.open(package,'w:gz') as t:
    for f in sorted(root.rglob('*')):
        if f.is_file() and not f.is_symlink():t.add(f,arcname='desktop-detail/'+f.relative_to(root).as_posix(),recursive=False)
if package.stat().st_size>24*1024**2:raise RuntimeError('Detailed evidence exceeds 24MiB budget')
sealed=SealedBox(PublicKey(bytes.fromhex(os.environ['RAPORT_REVIEW_PUBLIC_KEY']))).encrypt(package.read_bytes())
(out/'desktop-detail.tar.gz.sealed').write_bytes(sealed)
r['sealed_evidence_sha256']=hashlib.sha256(sealed).hexdigest()
(out/'desktop-status.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r,indent=2))
