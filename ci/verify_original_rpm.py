#!/usr/bin/env python3
"""Verify private RPM transaction and rollback in a disposable image, not the user's PC."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,os,shutil

def run(args):return subprocess.run(args,check=True,capture_output=True,text=True)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fingerprint(path):
    p=Path(path)
    if p.is_symlink():return {'kind':'symlink','target':os.readlink(p),'mode':p.lstat().st_mode&0o7777}
    if p.is_file():return {'kind':'regular','sha256':digest(p),'mode':p.stat().st_mode&0o7777}
    return None
def assert_rollback_inventory(files,preexisting):
    remaining=[f for f in files if Path(f).is_file() or Path(f).is_symlink()]
    introduced_remaining=[f for f in remaining if f not in preexisting]
    assert not introduced_remaining,'Rollback left newly introduced owned files: '+repr(introduced_remaining[:12])
    assert all(fingerprint(f)==state for f,state in preexisting.items()),'Rollback modified/removed a preexisting native file'
    # Identical shared files may legitimately remain owned by native Fedora packages.
    # They must not be deleted just to make an overly broad absence assertion pass.
    assert set(remaining)==set(preexisting),'Rollback shared-file inventory mismatch'
    return len(preexisting)

def main():
    core={str(p):digest(p) for p in [Path('/usr/lib64/libc.so.6'),Path('/usr/lib64/libgtk-3.so.0')] if p.exists()}
    packages_before=set(run(['rpm','-qa']).stdout.splitlines())
    rpms=[str(p) for p in Path('/opt/desert-packages').glob('*.rpm')];assert len(rpms)==1
    payload_files=run(['rpm','-qpl',rpms[0]]).stdout.splitlines()
    preexisting={f:fingerprint(f) for f in payload_files if fingerprint(f) is not None}
    run(['dnf','-y','install',*rpms])
    run(['rpm','-V','desert-original-evaluation'])
    meta=Path('/opt/desert-compat');hashes=json.loads((meta/'rpm-original-file-hashes.json').read_text())
    assert all(digest('/'+p)==sha for p,sha in hashes.items()),'Original payload changed during packaging'
    native_hashes=json.loads((meta/'native-python-file-hashes.json').read_text())
    assert all(digest('/'+p)==sha for p,sha in native_hashes.items()),'Isolated runtime dependency hashes changed'
    bridge_receipt=json.loads((meta/'native-glx-bridge-receipt.json').read_text())
    assert digest('/opt/desert-compat/libdesert-glx-software-rebind.so')==bridge_receipt['library_sha256']
    assert digest('/usr/libexec/desert-original-binaries/picom')==bridge_receipt['original_picom_elf_sha256']
    assert Path('/usr/local/bin/picom').read_text().startswith('#!/bin/sh')
    backend_hashes=json.loads((meta/'native-software-backend-hashes.json').read_text())
    assert all(digest('/'+name)==sha for name,sha in backend_hashes.items()),'Native backend changed'
    repository_receipt=meta/'repository-runtime-packaging.json'
    if repository_receipt.is_file():
        candidate=json.loads(repository_receipt.read_text())
        assert candidate['default_launchers_use_verified_Fedora45_signed_RPM_prefix'] is True
        assert not Path('/opt/desert-native-python-abi-probe').exists(),'Private-built Python remained installed'
        for name in ['desert-settings','desert-software','desert-theme-daemon']:
            text=Path('/usr/local/bin',name).read_text()
            assert 'export PYTHONHOME=/opt/desert-repository-python/prefix/usr' in text
            assert 'exec /usr/libexec/desert-original-binaries/'+name+' "$@"' in text
        assert 'DESERT_NATIVE_RPM_BADGES=1' in Path('/usr/local/bin/desert-software').read_text()
    additive=meta/'additive-tools-hashes.json'
    if additive.is_file():
        assert all(digest('/'+name)==sha for name,sha in json.loads(additive.read_text()).items()),'Additive tools changed'
    files=run(['rpm','-ql','desert-original-evaluation']).stdout.splitlines()
    # No source helper/autostart/greeter can run from an RPM scriptlet: this RPM intentionally has none.
    assert not run(['rpm','-q','--scripts','desert-original-evaluation']).stdout.strip()
    # Exercise the installed adapter with actual packaged original profiles, not only fixtures.
    with tempfile.TemporaryDirectory(prefix='desert-profile-test-') as tmp:
        home=Path(tmp);os.chown(home,1000,1000)
        target=home/'.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml'
        target.parent.mkdir(parents=True);target.write_text('PREEXISTING FEDORA PROFILE\n');target.chmod(0o640)
        for p in [*home.rglob('*')]:os.chown(p,1000,1000)
        def profile(action):
            return json.loads(run(['runuser','-u','compat','--','env','HOME='+str(home),'/usr/bin/desert-original-profile',action,'--yes']).stdout)
        applied=profile('apply');assert applied['applied_files']>0
        assert target.read_text()!='PREEXISTING FEDORA PROFILE\n'
        profile('rollback')
        assert target.read_text()=='PREEXISTING FEDORA PROFILE\n' and target.stat().st_mode&0o777==0o640
        assert not (home/'.local/state/desert-original-evaluation/active.json').exists()
    run(['rpm','-e','desert-original-evaluation'])
    assert_rollback_inventory(files,preexisting)
    assert all(digest(p)==sha for p,sha in core.items()),'Native Fedora core modified'
    packages_after=set(run(['rpm','-qa']).stdout.splitlines());assert packages_before<=packages_after,'Rollback removed existing Fedora packages'
    run(['dnf','-y','install',*rpms]);run(['rpm','-V','desert-original-evaluation'])
    report={'private_evaluation_only':True,'native_source_rebuild':False,'production_ready':False,
     'fedora_built_python_dependency_hashes_verified':True,'default_repository_RPM_launcher_packaging_verified':repository_receipt.is_file(),'native_python_files_verified':len(native_hashes),
     'native_glx_compatibility_hashes_verified':True,'native_software_backend_hashes_verified':True,'rpm_install_test_passed':True,'rpm_verify_passed':True,'all_original_payload_hashes_preserved':True,
     'rollback_removed_owned_files':True,'rollback_removed_newly_introduced_owned_files':True,'rollback_preserved_preexisting_shared_files':len(preexisting),'rollback_preserved_native_core_hashes':True,'rollback_preserved_preexisting_packages':True,
     'installed_profile_apply_rollback_passed':True,'profile_original_files_applied':applied['applied_files'],
     'reinstall_passed':True,'pam_lightdm_or_system_services_enabled':False,'owned_files':len(files)}
    (Path('/opt/desert-packages')/'transaction-status.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
