"""Unaccepted original Software/theme actions only; never reinterpret as full app parity."""
import json,re,time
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

def run_extra(probe):
    checks={};probe.result['extra_app_checks']=checks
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
    daemon=probe.spawn(['/usr/local/bin/desert-theme-daemon'],'original-extra-theme-daemon');time.sleep(3)
    check('original_theme_daemon_uses_native_python',native_maps(daemon,'desert-theme-daemon'),exit_code=daemon.poll())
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
