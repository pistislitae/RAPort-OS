#!/usr/bin/env python3
"""Verify private RPM transaction and rollback in a disposable image, not the user's PC."""
from pathlib import Path
import hashlib,json,subprocess

def run(args):return subprocess.run(args,check=True,capture_output=True,text=True)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
core={str(p):digest(p) for p in [Path('/usr/lib64/libc.so.6'),Path('/usr/lib64/libgtk-3.so.0')] if p.exists()}
packages_before=set(run(['rpm','-qa']).stdout.splitlines())
rpms=[str(p) for p in Path('/opt/desert-packages').glob('*.rpm')];assert len(rpms)==1
run(['dnf','-y','install',*rpms])
run(['rpm','-V','desert-original-evaluation'])
meta=Path('/opt/desert-compat');hashes=json.loads((meta/'rpm-original-file-hashes.json').read_text())
assert all(digest('/'+p)==sha for p,sha in hashes.items()),'Original payload changed during packaging'
files=run(['rpm','-ql','desert-original-evaluation']).stdout.splitlines()
# No source helper/autostart/greeter can run from an RPM scriptlet: this RPM intentionally has none.
assert not run(['rpm','-q','--scripts','desert-original-evaluation']).stdout.strip()
run(['rpm','-e','desert-original-evaluation'])
remaining=[f for f in files if Path(f).is_file() or Path(f).is_symlink()]
assert not remaining,'Rollback left package-owned files'
assert all(digest(p)==sha for p,sha in core.items()),'Native Fedora core modified'
packages_after=set(run(['rpm','-qa']).stdout.splitlines());assert packages_before<=packages_after,'Rollback removed existing Fedora packages'
run(['dnf','-y','install',*rpms]);run(['rpm','-V','desert-original-evaluation'])
report={'private_evaluation_only':True,'native_source_rebuild':False,'production_ready':False,
 'rpm_install_test_passed':True,'rpm_verify_passed':True,'all_original_payload_hashes_preserved':True,
 'rollback_removed_owned_files':True,'rollback_preserved_native_core_hashes':True,'rollback_preserved_preexisting_packages':True,
 'reinstall_passed':True,'pam_lightdm_or_system_services_enabled':False,'owned_files':len(files)}
(Path('/opt/desert-packages')/'transaction-status.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
