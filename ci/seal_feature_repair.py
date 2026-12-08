#!/usr/bin/env python3
"""Retain original assets privately; publish machine-readable scoped evidence, never fake 100%."""
from pathlib import Path
import hashlib,json,os,tarfile
from nacl.public import PublicKey,SealedBox
from PIL import Image
from feature_acceptance import assess
from remaining_acceptance import assess_remaining
from glx_visual_acceptance import assess_glx_visual
from native_extra_apps import assess_extra,assess_theme_daemon
from software_fedora_probes import assess_software
from theme_native_actions import assess_theme_actions
from repository_exporter_actions import assess_exporter,assess_visual
from application_identity_probes import assess_identity
from repository_python_original_actions import assess_original_actions
from repository_settings_original_actions import assess as assess_repository_settings
root=Path(os.environ['PROBE_EVIDENCE']);out=Path('artifacts/original-feature-repair');out.mkdir(parents=True,exist_ok=True)
box=SealedBox(PublicKey(bytes.fromhex(os.environ['RAPORT_REVIEW_PUBLIC_KEY'])))
modes={}
for mode in ['picom-glx','picom-xrender','xfwm']:
    path=root/mode/'result.json'
    modes[mode]=json.loads(path.read_text()) if path.exists() else {'mode':mode,'status':'container-failed','tests':{},'screenshots':[]}
render_checks=['control_center_foreground_rendered','app_launcher_foreground_rendered','thunar_foreground_rendered','compositor_selection_owned']
def rank(r):
    checks=r.get('tests',{});renders=sum(checks.get(n,{}).get('passed') is True for n in render_checks)
    return r.get('status')=='scoped-functional-tests-recorded', renders, sum(c.get('passed') is True for c in checks.values()),-['picom-glx','picom-xrender','xfwm'].index(r['mode'])
chosen=max(modes.values(),key=rank);mode=chosen['mode']
public={}
for name,r in modes.items():
    public[name]={'status':r['status'],'tests':{n:{'passed':c.get('passed') is True,'execution':c.get('execution','current'),'evidence_run_id':c.get('evidence_run_id')} for n,c in r.get('tests',{}).items()},
      'passed_scoped_checks':sum(c.get('passed') is True for c in r.get('tests',{}).values()),'total_scoped_checks':len(r.get('tests',{})),
      **assess(r),**assess_exporter(r),**assess_original_actions(r),**assess_identity(r),**assess_repository_settings(r),'repository_settings_original_checks':r.get('repository_settings_original_checks',{}),'repository_python_original_action_checks':r.get('repository_python_original_action_checks',{}),**assess_visual(r),'repository_exporter_visual_checks':r.get('repository_exporter_visual_checks',{}),'repository_exporter_action_checks':r.get('repository_exporter_action_checks',{}),**assess_theme_actions(r),'native_theme_action_checks':r.get('native_theme_action_checks',{}),'retained_gtk_selector_checks':r.get('retained_gtk_selector_checks',{}),**assess_software(r),'software_fedora_checks':r.get('software_fedora_checks',{}),**assess_extra(r),**assess_theme_daemon(r),'retained_extra_evidence':r.get('retained_extra_evidence'),'software_unresolved_not_retested':r.get('software_unresolved_not_retested'),'extra_app_checks':r.get('extra_app_checks',{}),**assess_remaining(r),**assess_glx_visual(r),'glx_visual_trials':r.get('glx_visual_trials',[]),'remaining_feature_tests':r.get('remaining_feature_tests',{}),'retained_remaining_evidence':r.get('retained_remaining_evidence'),'retained_evidence':r.get('retained_evidence'),'execution_mode':r.get('execution_mode','full'),'current_passed_checks':sum(c.get('passed') is True and c.get('execution')!='retained-not-retested' for c in r.get('tests',{}).values()),'native_dependency_summary':r.get('native_dependency_summary'),'full_parity':False}
# Only chosen full-size scene set is transferred; diagnostics keep logs and genuine crops, not 3x duplicated wallpapers.
private=root.parent/'selected-private';private.mkdir(exist_ok=True)
for p in root.glob('container-*.log'):
    if p.is_file():(private/p.name).write_bytes(p.read_bytes())
for name,r in modes.items():
    dest=private/name;dest.mkdir(exist_ok=True)
    for p in (root/name).glob('*'):
        if not p.is_file() or p.is_symlink():continue
        if p.suffix!='.png' or name==mode:(dest/p.name).write_bytes(p.read_bytes())
        elif p.name=='03-control-center.png':
            Image.open(p).crop((1600,0,1920,430)).save(dest/'control-center-genuine-crop.png')
native_packages=Path(os.environ['RPM_DIRECTORY'])
for name in ['native-backend-transaction-status.json','native-backend-transaction-log.json']:
    (private/name).write_bytes((native_packages/name).read_bytes())
from latest_results_gallery import build_action_gallery
latest_gallery=build_action_gallery(private,chosen,mode)
if latest_gallery:
    (out/'latest-gallery-manifest.json').write_text(json.dumps(latest_gallery,indent=2))
package=private.parent/'feature-repair.tar.gz'
with tarfile.open(package,'w:gz') as t:t.add(private,arcname='feature-repair')
if package.stat().st_size>32*1024**2:raise RuntimeError('Chosen detailed evidence exceeds 32MiB cap')
s=box.encrypt(package.read_bytes());(out/'feature-repair.tar.gz.sealed').write_bytes(s)
packages=Path(os.environ['RPM_DIRECTORY']);rpm_out=Path('artifacts/private-original-rpm');rpm_out.mkdir(parents=True,exist_ok=True)
transaction=json.loads((packages/'transaction-status.json').read_text())
packaging=json.loads((packages/'packaging-status.json').read_text())
rpms=list(packages.glob('*.rpm'));assert len(rpms)==1
rpm=rpms[0]
if rpm.stat().st_size>64*1024**2:raise RuntimeError('Private RPM exceeds 64MiB budget')
srpm=box.encrypt(rpm.read_bytes());(rpm_out/(rpm.name+'.sealed')).write_bytes(srpm)
rpm_report={'artifact_name':'private-evaluation-assets','filename':rpm.name+'.sealed','sha256':hashlib.sha256(srpm).hexdigest(),
 'plain_rpm_sha256':hashlib.sha256(rpm.read_bytes()).hexdigest(),'native_backend_transaction':json.loads((packages/'native-backend-transaction-status.json').read_text()),'encrypted':True,'private_evaluation_only':True,'transaction':transaction,'packaging':packaging}
(rpm_out/'private-rpm-status.json').write_text(json.dumps(rpm_report,indent=2))
report={'actions_run_id':os.environ['GITHUB_RUN_ID'],'source_commit':os.environ['GITHUB_SHA'],'latest_gallery_generated_from_current_run':latest_gallery is not None,'target':'Fedora45-Spin-XFCE-X11','selected_capture_mode':mode,'modes':public,'full_desertos_parity':False,
 'native_source_rebuild':False,'private_rpm':rpm_report,'sealed_evidence_sha256':hashlib.sha256(s).hexdigest(),
 'feature_acceptance':'incomplete until every required behavior and hardware/login case passes',
 'known_scope_limits':['Xvfb/container is not physical Fedora Spin boot','Original picom XRender kernel mode is not original GLX dual-Kawase parity',
 'Virtual audio sink is not real audio hardware','No claim real wifi/BlueTooth/brightness/PAM/SELinux/GPU verified','No original-source or license clearance invented']}
(out/'feature-status.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
