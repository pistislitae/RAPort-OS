"""Unaccepted original Software/theme actions only; never reinterpret as full app parity."""
import hashlib,json,re,time
from pathlib import Path
from remaining_acceptance import SETUP
REQUIRED=frozenset(['original_software_uses_native_python','original_software_actual_title_rendered',
 'original_theme_daemon_uses_native_python','original_theme_ui_changes_native_gtk_setting','original_theme_ui_restores_native_gtk_setting'])

def assess_extra(result):
    tests=result.get('extra_app_checks',{});setup=result.get('tests',{})
    ok=result.get('status')=='extra-app-tests-recorded' and SETUP<=set(setup) and all(t.get('passed') is True for t in setup.values())
    return {'extra_apps_setup_valid':ok,'extra_apps_missing_checks':sorted(REQUIRED-set(tests)),
            'all_extra_app_scoped_checks_passed':ok and REQUIRED<=set(tests) and all(t.get('passed') is True for t in tests.values()),
            'extra_apps_scope_limits':['Software window/native Python only, NOT package catalog/search/install/remove acceptance',
              'Theme GTK selector and exact native xfconf restoration only, NOT accent/cursor/icons/all theme effects acceptance']}

RETAINED_SHA256='0fc4feecaea31f2b71b7307f95d4de3d2d41b854798c3f8d367ceeafc3583fdb'
THEME_REQUIRED=REQUIRED-{'original_software_uses_native_python','original_software_actual_title_rendered'}

def retained_theme(probe):
    raw=Path(__file__).with_name('extra-retained-baseline.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RETAINED_SHA256:raise RuntimeError('Retained theme receipt hash mismatch')
    data=json.loads(raw);rows=json.loads(Path('/opt/desert-compat/helper-manifest.json').read_text())
    if {r['name']:r['sha256'] for r in rows}!=data['helper_hashes']:raise RuntimeError('Original helper identity changed; cannot retain theme UI passes')
    if set(data['passed_extra_checks'])!=THEME_REQUIRED-{'original_theme_daemon_uses_native_python'}:raise RuntimeError('Retained theme action coverage mismatch')
    probe.result['retained_extra_evidence']={'run_id':data['run_id'],'receipt_sha256':RETAINED_SHA256,'report_sha256':data['report_sha256'],'not_a_fresh_rerun':True}
    return {k:{'passed':True,'execution':'retained-not-retested','evidence_run_id':data['run_id']} for k in data['passed_extra_checks']}

def assess_theme_daemon(result):
    setup=result.get('tests',{});checks=result.get('extra_app_checks',{})
    passed=result.get('status')=='theme-daemon-tests-recorded' and SETUP<=set(setup) and all(c.get('passed') is True for c in setup.values()) and THEME_REQUIRED<=set(checks) and all(checks[k].get('passed') is True for k in THEME_REQUIRED)
    return {'all_theme_daemon_scoped_checks_passed':passed,'theme_daemon_scope':'native runtime/liveness only plus two explicitly retained GTK-selector actions; NOT actual automatic day/night/location/accent/login acceptance'}

def run_extra(probe,failed_theme_only=False):
    checks=retained_theme(probe) if failed_theme_only else {};probe.result['extra_app_checks']=checks
    def check(name,passed,**detail):checks[name]={'passed':bool(passed),'execution':'current','detail':detail}
    def native_maps(process,name):
        try:
            content=Path('/proc',str(process.pid),'maps').read_text()
            exe=Path('/proc',str(process.pid),'exe').resolve()
            return process.poll() is None and '/opt/desert-native-python-abi-probe/lib/libpython3.14' in content and exe==Path('/usr/libexec/desert-original-binaries')/name
        except OSError:return False
    # Static backend/dependency discovery of authorized original bytes. Never execute
    # the unpacked analysis copy, never publish its strings outside encrypted evidence.
    for name in ['desert-software','desert-theme-daemon']:
        unpacked=Path('/tmp')/('static-native-review-'+name)
        review=probe.run(['upx','-d','-o',str(unpacked),'/usr/libexec/desert-original-binaries/'+name],timeout=30)
        (probe.out/(name+'-static-unpack.txt')).write_text(review.stdout+review.stderr)
        if review.returncode==0:
            data=probe.run(['strings',str(unpacked)],timeout=20).stdout
            relevant=[line for line in data.splitlines() if re.search(r'apt|dpkg|dnf|flatpak|PackageKit|pkexec|subprocess|import|requests|theme|xfconf|/usr/',line,re.I)]
            (probe.out/(name+'-static-backend-strings.txt')).write_text('\n'.join(relevant)[:64000])
            unpacked.unlink()
    if not failed_theme_only:
        software=probe.spawn(['/usr/local/bin/desert-software'],'original-extra-software',env={**__import__('os').environ,'DESERT_SETTINGS_DIAGNOSTICS':'1'})
        time.sleep(6)
        check('original_software_uses_native_python',native_maps(software,'desert-software'),exit_code=software.poll())
        widgets=probe.widgets();(probe.out/'original-software-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in widgets],indent=2))
        visible=any(r=='frame' and 'software' in n.lower() and len(b)==4 and min(b[:2])>=0 and min(b[2:])>0 for _,r,n,b in widgets)
        probe.shot('16-original-software','Actual original Software frame, diagnostic until OCR/native process gate passes; no package backend claim')
        ocr=probe.run(['tesseract',str(probe.out/'16-original-software.png'),'stdout','--psm','11','-l','eng'],timeout=20)
        (probe.out/'software-actual-frame-ocr.txt').write_text(ocr.stdout+ocr.stderr)
        check('original_software_actual_title_rendered',visible and software.poll() is None and ocr.returncode==0 and 'software' in re.sub('[^a-z]','',ocr.stdout.lower()),accessible_title=visible,ocr_exit_code=ocr.returncode)
        probe.result['software_backend_accepted']=False
        # Close through its actual WM window, not arbitrary process-name kill.
        if software.poll() is None:
            import os,signal
            os.killpg(software.pid,signal.SIGTERM)
    daemon=probe.spawn(['/usr/local/bin/desert-theme-daemon'],'original-extra-theme-daemon',env={**__import__('os').environ,'DESERT_SETTINGS_DIAGNOSTICS':'1'});time.sleep(3)
    check('original_theme_daemon_uses_native_python',native_maps(daemon,'desert-theme-daemon'),exit_code=daemon.poll())
    if failed_theme_only:
        if daemon.poll() is not None:
            # Exit0 alone is not daemon acceptance. Determine whether this original
            # executable is one-shot or exits early because of a missing location tool.
            trace=probe.spawn(['strace','-f','-e','trace=execve,openat,write,exit_group','-s','256','-o',str(probe.out/'theme-original-native-syscalls.txt'),'/usr/local/bin/desert-theme-daemon'],'theme-native-syscall-diagnostic')
            time.sleep(4)
            probe.result['original_theme_native_exit_diagnostic']={'original_exit_code':daemon.poll(),'trace_exit_code':trace.poll(),'not_acceptance':True,'one_shot_or_missing_location_dependency_not_yet_resolved':True}
            if trace.poll() is None:
                import os,signal
                os.killpg(trace.pid,signal.SIGTERM)
        probe.result['software_unresolved_not_retested']={'run_id':47980471851,'reason':'Original imports apt/apt.debfile and exits; no fake apt provider or success claimed; native RPM backend integration still unresolved'}
        return
    settings=probe.spawn(['/usr/local/bin/desert-settings'],'original-extra-theme-settings');time.sleep(4)
    opened=probe.activate_named('Themes');time.sleep(1)
    def read_theme():return probe.run(['xfconf-query','-c','xsettings','-p','/Net/ThemeName']).stdout.strip()
    def select_theme(name):
        widgets=probe.widgets()
        label=next((b for _,r,n,b in widgets if r=='label' and n=='GTK Theme:' and len(b)==4 and b[0]>=800),None)
        combo=next((b for _,r,n,b in widgets if r=='combo box' and len(b)==4 and label and abs(b[1]-label[1])<12 and b[0]>label[0]),None)
        if combo is None:return False
        probe.click(combo[0]+combo[2]/2,combo[1]+combo[3]/2)
        clicked=probe.click_named(name,roles=('menu item','radio menu item'));time.sleep(2)
        if not clicked:probe.key('Escape')
        return clicked
    before=read_theme();target='DESERT' if before=='DESERT-Dark' else 'DESERT-Dark'
    changed=opened and select_theme(target);after=read_theme()
    check('original_theme_ui_changes_native_gtk_setting',changed and before!=target and after==target,before=before,requested=target,after=after)
    probe.shot('17-original-theme-change','Actual original Settings GTK-theme selection; only accepted if native setting changed and restored')
    restored=select_theme(before) if before else False;final=read_theme()
    check('original_theme_ui_restores_native_gtk_setting',restored and final==before and settings.poll() is None,before=before,final=final)
    (probe.out/'theme-final-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in probe.widgets()],indent=2))
    # Disposable user config only. Failed UI restoration stays failed; cleanup is not evidence.
    if before and final!=before:probe.run(['xfconf-query','-c','xsettings','-p','/Net/ThemeName','-s',before])
