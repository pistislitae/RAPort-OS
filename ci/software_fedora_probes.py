"""Actual original Software UI and real native RPM package-search scope, not full parity."""
import json,os,re,time
from pathlib import Path
from remaining_acceptance import SETUP
REQUIRED=frozenset(['native_available_catalog_loaded_from_real_dnf','native_Flatpak_AppStream_GI_imports','original_software_uses_native_python','actual_original_software_title_visible','native_cache_matches_actual_mousepad_rpm','original_software_search_returns_native_mousepad','original_software_process_stays_alive'])

def assess_software(result):
    tests=result.get('software_fedora_checks',{});setup=result.get('tests',{})
    ok=result.get('status')=='software-fedora-tests-recorded' and SETUP<=set(setup) and all(t.get('passed') is True for t in setup.values())
    return {'all_software_fedora_scoped_checks_passed':ok and REQUIRED<=set(tests) and all(t.get('passed') is True for t in tests.values()),
      'software_fedora_scope_limits':['Catalog/search/native RPM metadata only plus separately tested native DNF transaction fixture; original UI/PolicyKit install/remove/update NOT accepted yet','Original APT labels, local DEB, Pacstall and repository management remain unresolved; not a replacement UI or Ubuntu runtime']}

def run_software(probe,python_root=None,launch_original_direct=False):
    tests={};probe.result['software_fedora_checks']=tests
    def check(name,passed,**detail):tests[name]={'passed':bool(passed),'execution':'current','detail':detail}
    # A real system query and the exact frontend API must agree; not just import/loader success.
    native=probe.run(['/usr/libexec/desert-fedora-package-backend','snapshot'],timeout=100)
    try:
        snapshot=json.loads(native.stdout);summary={k:v for k,v in snapshot.items() if k!='packages'};summary['real_native_package_count']=len(snapshot.get('packages',{}));summary['actual_mousepad']=snapshot.get('packages',{}).get('mousepad')
    except ValueError:summary={'error':native.stderr[-5000:],'returncode':native.returncode}
    (probe.out/'native-rpm-dnf-snapshot.json').write_text(json.dumps(summary,indent=2))
    check('native_available_catalog_loaded_from_real_dnf',summary.get('available_catalog_loaded') is True and not summary.get('errors') and summary.get('real_native_package_count',0)>0,actual_native_package_count=summary.get('real_native_package_count'),errors=summary.get('errors'))
    typelib='/usr/lib64/girepository-1.0/Flatpak-1.0.typelib'
    owner=probe.run(['rpm','-qf','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}',typelib])
    pyhome=python_root or '/opt/desert-native-python-abi-probe'
    expected_python_map=pyhome+('/lib64/libpython3.14' if python_root else '/lib/libpython3.14')
    gi_env={**os.environ,'PYTHONHOME':pyhome,'PYTHONPATH':pyhome+'/lib/python3.14/site-packages:'+pyhome+'/lib64/python3.14/site-packages','LD_LIBRARY_PATH':pyhome+('/lib64' if python_root else '/lib')}
    gi_code="import gi,json;gi.require_version('Flatpak','1.0');gi.require_version('AppStream','1.0');from gi.repository import Flatpak,AppStream;print(json.dumps({'Flatpak':str(Flatpak),'AppStream':str(AppStream)}))"
    gi=probe.run([pyhome+'/bin/python3.14','-c',gi_code],env=gi_env,timeout=30)
    (probe.out/'native-Fedora-GI-imports.log').write_text(owner.stdout+owner.stderr+'\n'+gi.stdout+gi.stderr)
    check('native_Flatpak_AppStream_GI_imports',gi.returncode==0 and owner.returncode==0 and owner.stdout.startswith('flatpak-libs|') and owner.stdout.endswith('|Fedora Project'),native_Fedora_typelib_owner=owner.stdout,import_exit_code=gi.returncode)
    expected=probe.run(['rpm','-q','--qf','%{VERSION}-%{RELEASE}','mousepad']).stdout.strip()
    code='import apt,json; c=apt.Cache(); p=c["mousepad"]; print(json.dumps({"installed":p.is_installed,"version":p.installed.version,"source":p.installed.native_source,"backend":c.native_backend_report}))'
    env={k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','LD_'))};env.update(PYTHONPATH='/opt/desert-compat/software-native-api')
    q=probe.run(['/usr/bin/python3','-c',code],env=env,timeout=100);(probe.out/'native-original-api-query.json').write_text(q.stdout+q.stderr)
    try:row=json.loads(q.stdout)
    except ValueError:row={}
    check('native_cache_matches_actual_mousepad_rpm',native.returncode==0 and q.returncode==0 and row.get('installed') is True and row.get('version')==expected and row.get('source')=='native Fedora RPM database',actual_version=expected,api=row)
    app_env={**os.environ,'DESERT_SETTINGS_DIAGNOSTICS':'1','DESERT_NATIVE_BADGE_DIAGNOSTICS':str(probe.out/'original-Software-actual-badge-widgets.json')}
    command=['/usr/local/bin/desert-software']
    if launch_original_direct:
        if not python_root:raise ValueError('Actual RPM process prefix required for direct original launch')
        app_env={k:v for k,v in app_env.items() if not k.startswith(('PYTHON','LD_'))}
        app_env.update(PYTHONHOME=pyhome,PYTHONPATH='/opt/desert-compat/software-native-api:'+pyhome+'/lib64/python3.14/site-packages:'+pyhome+'/lib/python3.14/site-packages',LD_LIBRARY_PATH=pyhome+'/lib64',DESERT_FEDORA_SOFTWARE_BACKEND='1',PYTHONDONTWRITEBYTECODE='1')
        app_env.update(DESERT_NATIVE_RPM_BADGES='1',DESERT_NATIVE_BADGE_AUDIT=str(probe.out/'original-RPM-badge-adaptation.json'))
        command=['/usr/libexec/desert-original-binaries/desert-software']
    if python_root and not launch_original_direct:
        app_env.update(DESERT_NATIVE_BADGE_AUDIT=str(probe.out/'original-RPM-badge-adaptation.json'))
    probe.result['actual_Software_launch_command']=command
    app=probe.spawn(command,'software-native-Fedora',env=app_env)
    probe.result['software_original_process_pid']=app.pid
    time.sleep(14)
    try:
        mappings=Path('/proc',str(app.pid),'maps').read_text();exe=Path('/proc',str(app.pid),'exe').resolve()
    except OSError:mappings='';exe=Path('/missing')
    (probe.out/'actual-original-Software-library-maps.txt').write_text(mappings)
    check('original_software_uses_native_python',app.poll() is None and exe==Path('/usr/libexec/desert-original-binaries/desert-software') and expected_python_map in mappings,exit_code=app.poll())
    probe.shot('18-original-software-native-fedora','Actual original Software on native Fedora backend; diagnostic until actual title/search gates pass')
    ocr=probe.run(['tesseract',str(probe.out/'18-original-software-native-fedora.png'),'stdout','--psm','11','-l','eng'],timeout=25)
    (probe.out/'native-software-title-ocr.txt').write_text(ocr.stdout+ocr.stderr)
    check('actual_original_software_title_visible',app.poll() is None and ocr.returncode==0 and 'software' in re.sub('[^a-z]','',ocr.stdout.lower()))
    # Original header controls are unnamed. Discover the real Search revealer by
    # observable state transition, never by hard-coded coordinates or fabricated UI.
    entries,search_trials=reveal_original_search(probe)
    (probe.out/'native-software-search-activation.json').write_text(json.dumps(search_trials,indent=2))
    entered=False
    for obj,role,name,box in entries:
        try:
            if name=='Search' and obj.get_editable_text_iface().set_text_contents('mousepad'):
                entered=True
                probe.click(box[0]+box[2]/2,box[1]+box[3]/2)
                probe.key('Return')
                break
        except Exception:pass
    # No Ctrl+F/type-to-nowhere success fallback: missing visible original entry fails.
    time.sleep(12);probe.shot('19-original-software-mousepad-search','Actual original Software native package search; only accepted if native Mousepad result is visible in this frame')
    ocr=probe.run(['tesseract',str(probe.out/'19-original-software-mousepad-search.png'),'stdout','--psm','11','-l','eng'],timeout=25)
    (probe.out/'native-software-search-ocr.txt').write_text(ocr.stdout+ocr.stderr)
    widgets=probe.widgets();(probe.out/'native-software-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in widgets],indent=2))
    # Exclude search input itself: require an actual result control/label too.
    result=any(n.strip().lower() in ['mousepad','mousepad text editor'] and r in ['label','button','push button','toggle button','list item'] and len(b)==4 and min(b[:2])>=0 and all(not (e[3][0]<=b[0]<=e[3][0]+e[3][2] and e[3][1]<=b[1]<=e[3][1]+e[3][3]) for e in entries) for _,r,n,b in widgets)
    check('original_software_search_returns_native_mousepad',entered and result and ocr.returncode==0 and 'mousepad' in ocr.stdout.lower(),actual_result_accessible=result)
    check('original_software_process_stays_alive',app.poll() is None,exit_code=app.poll())

def reveal_original_search(probe):
    def entries():return [(o,r,n,b) for o,r,n,b in probe.widgets() if r in ['text','entry'] and n=='Search' and len(b)==4 and min(b[:2])>=0 and b[2]>80 and b[3]>0]
    attempts=[]
    found=entries()
    if found:return found,attempts
    probe.click_named('Search',roles=('button','push button','toggle button','radio button'))
    found=entries()
    if found:return found,attempts
    widgets=probe.widgets()
    frames=[b for _,r,n,b in widgets if r=='frame' and n=='DESERT Software' and len(b)==4 and min(b[:2])>=0]
    if not frames:return [],[{'error':'actual original Software frame absent'}]
    frame=frames[0]
    candidates=[(o,r,n,b) for o,r,n,b in widgets if r=='toggle button' and not n and len(b)==4 and b[2]>0 and b[3]>0 and frame[0]<=b[0]<frame[0]+frame[2] and frame[1]<=b[1]<frame[1]+100]
    for obj,role,name,box in sorted(candidates,key=lambda x:x[3][0]):
        probe.click(box[0]+box[2]/2,box[1]+box[3]/2)
        found=entries();attempts.append({'actual_original_header_toggle_box':box,'visible_original_Search_entry_after_click':bool(found)})
        if found:return found,attempts
        # Undo unrelated toggle; keep package operations/privilege prompts unaccepted.
        probe.click(box[0]+box[2]/2,box[1]+box[3]/2)
    return [],attempts
