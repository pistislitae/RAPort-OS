"""Original Software actions on byte-verified official RPM Python; NOT full OS parity."""
import gzip,hashlib,json
from pathlib import Path
from repository_exporter_actions import SETUP
from software_fedora_probes import run_software,REQUIRED as SOFTWARE_REQUIRED
ROOT=Path('/opt/desert-repository-python')
EXPECTED_SOFTWARE='d882d85c123e9c65f91e1511b50b19133a8d401b8292f443c80d4602296608fc'
REQUIRED={'seven_actual_Fedora_RPM_signatures_verified','actual_RPM_interpreter_and_bindings_function_checks','original_Software_ELF_bytes_preserved','original_Software_has_no_private_built_or_Ubuntu_appmenu_runtime','all_actually_loaded_Software_libraries_have_verified_Fedora_RPM_provenance','original_Software_search_checks_pass','system_Python_preserved_in_original_UI_trial','original_Software_RPM_card_badges_match_actual_native_backend'}

PACKAGED_REQUIRED=REQUIRED|{'default_packaged_Software_launcher_used','actual_supplemental_olefile_RPM_Fedora45_signature_verified','actual_Pillow_FPX_MIC_plugins_and_olefile_import_from_RPM_prefix'}

def assess_original_actions(result):
    checks=result.get('repository_python_original_action_checks',{});setup=result.get('tests',{});software=result.get('software_fedora_checks',{})
    required=PACKAGED_REQUIRED if result.get('status')=='repository-packaged-launchers-recorded' else REQUIRED
    passed=result.get('status') in ['repository-python-original-actions-recorded','repository-packaged-launchers-recorded'] and SETUP<=set(setup) and all(x.get('passed') is True for x in setup.values()) and required<=set(checks) and all(x.get('passed') is True for x in checks.values()) and SOFTWARE_REQUIRED<=set(software) and all(x.get('passed') is True for x in software.values())
    return {'all_repository_python_original_action_checks_passed':passed,'repository_python_scope_limits':['Actual historically signed Fedora RPM cohort in separate process prefix on Fedora45; two extensions may be carry-over fc44-labelled builds signed by Fedora45, NOT current Fedora45-repository-only compatibility or security approval','Original Software window/search only. No UI install/remove/update/PolicyKit, all package dialogs, theme/settings, hardware/login or full desktop parity acceptance']}

def run_original_actions(probe,packaged=False):
    from repository_python_runtime_review import core_snapshot
    checks={};probe.result['repository_python_original_action_checks']=checks
    def check(name,value,**detail):checks[name]={'passed':bool(value),'execution':'current','detail':detail}
    before=core_snapshot();report=json.loads((ROOT/'preparation.json').read_text());packages=report.get('package_records',[])
    check('seven_actual_Fedora_RPM_signatures_verified',len(packages)==7 and all(x.get('official_signature_verified') is True and x.get('scriptlets_executed') is False and x.get('metadata','').endswith('|x86_64|Fedora Project') for x in packages),actual_RPMs=packages)
    smoke_out=probe.out/'repository-python-runtime';smoke_out.mkdir(exist_ok=True)
    q=probe.run(['/usr/bin/python3','/opt/desert-compat/repository_python_runtime_review.py','runtime',str(ROOT),str(smoke_out)],timeout=90)
    (probe.out/'actual-RPM-python-runtime-probe.log').write_text(q.stdout+q.stderr)
    path=smoke_out/'repository-python-prefix-runtime.json';smoke=json.loads(path.read_text()) if path.is_file() else {}
    check('actual_RPM_interpreter_and_bindings_function_checks',q.returncode==0 and smoke.get('all_repository_RPM_prefix_import_checks_passed') is True,actual_checks=smoke.get('checks'))
    prefix=ROOT/'prefix';pyroot=str(prefix/'usr')
    original=Path('/usr/libexec/desert-original-binaries/desert-software');original_before=hashlib.sha256(original.read_bytes()).hexdigest()
    run_software(probe,python_root=pyroot,launch_original_direct=not packaged)
    if packaged:
        package_receipt=json.loads(Path('/opt/desert-compat/repository-runtime-packaging.json').read_text())
        check('default_packaged_Software_launcher_used',probe.result.get('actual_Software_launch_command')==['/usr/local/bin/desert-software'] and package_receipt.get('default_launchers_use_verified_Fedora45_signed_RPM_prefix') is True and not Path('/opt/desert-native-python-abi-probe').exists())
    if packaged:
        from repository_runtime_supplement import audit_original_actions
        audit_original_actions(probe)
    audit=probe.out/'original-RPM-badge-adaptation.json';audit=json.loads(audit.read_text()) if audit.is_file() else {}
    visible=[(r,n,b) for _,r,n,b in probe.widgets() if r=='label' and len(b)==4 and min(b[:2])>=0 and min(b[2:])>0]
    changes=audit.get('changes',[])
    check('original_Software_RPM_card_badges_match_actual_native_backend',bool(changes) and all(x.get('before')=='DEB' and x.get('after')=='RPM' and x.get('original_CSS_classes')==x.get('CSS_classes_after') and x.get('native_authority',{}).get('native_source_fields_verified') is True and x.get('native_authority',{}).get('native_package_count',0)>0 for x in changes) and any(n=='RPM' for _,n,_ in visible) and not any(n=='DEB' for _,n,_ in visible),actual_visible_package_badges=[{'text':n,'box':b} for _,n,b in visible if n in ['DEB','RPM','Flatpak']],actual_adaptations=changes,scope='Only original native RPM app-card format badges; not DEB import support, all dialogs or UI transaction acceptance')
    mappings=(probe.out/'actual-original-Software-library-maps.txt').read_text()
    private=['/opt/desert-native-python-abi-probe/','libdesert-glx-software-rebind.so','libappmenu-gtk-module.so','libappmenu-gtk3-parser.so']
    check('original_Software_has_no_private_built_or_Ubuntu_appmenu_runtime',bool(mappings) and all(x not in mappings for x in private) and pyroot+'/lib64/libpython3.14.so.1.0' in mappings,forbidden_mapped_paths=private)
    manifest=json.loads(gzip.decompress((ROOT/'reports/actual-RPM-file-hashes.json.gz').read_bytes()));hashes={x['path']:x['sha256'] for x in manifest}
    loaded=set()
    for line in mappings.splitlines():
        if '/' not in line:continue
        path='/'+line.split('/',1)[1]
        if '.so' in path:loaded.add(path)
    provenance=[]
    for name in sorted(loaded):
        path=Path(name);row={'path':name,'verified_Fedora_RPM_provenance':False}
        if path.is_file() and path.is_relative_to(prefix):
            rel=path.relative_to(prefix).as_posix();actual=hashlib.sha256(path.read_bytes()).hexdigest();row.update(expected_actual_RPM_sha256=hashes.get(rel),actual_sha256=actual,verified_Fedora_RPM_provenance=hashes.get(rel)==actual)
        elif path.is_file():
            q=probe.run(['rpm','-qf','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}',str(path.resolve())]);row.update(actual_RPM_owner=q.stdout,verified_Fedora_RPM_provenance=q.returncode==0 and q.stdout.endswith('|Fedora Project'))
        provenance.append(row)
    (probe.out/'original-Software-actual-RPM-library-provenance.json').write_text(json.dumps(provenance,indent=2))
    check('all_actually_loaded_Software_libraries_have_verified_Fedora_RPM_provenance',bool(provenance) and all(x['verified_Fedora_RPM_provenance'] for x in provenance),actual_library_count=len(provenance),unverified=[x for x in provenance if not x['verified_Fedora_RPM_provenance']])
    check('original_Software_ELF_bytes_preserved',original_before==EXPECTED_SOFTWARE==hashlib.sha256(original.read_bytes()).hexdigest(),actual_original_sha256=original_before)
    actual=probe.result.get('software_fedora_checks',{});check('original_Software_search_checks_pass',SOFTWARE_REQUIRED<=set(actual) and all(x.get('passed') is True for x in actual.values()),checks={k:v.get('passed') for k,v in actual.items()})
    check('system_Python_preserved_in_original_UI_trial',before==core_snapshot()==report['host_python_before'],before=before,after=core_snapshot())
