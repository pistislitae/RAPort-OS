"""Original Settings + one-shot theme on official RPM prefix. NOT automatic-theme parity."""
import gzip,hashlib,json,os,signal,time
from pathlib import Path
from repository_exporter_actions import SETUP
from repository_python_runtime_review import core_snapshot
ROOT=Path('/opt/desert-repository-python');PREFIX=ROOT/'prefix';PYROOT=str(PREFIX/'usr')
PAGES=['home','wallpapers','themes','display','fonts','sound','hot_corners','panel','tweaks','video_wallpapers']
REQUIRED={'original_Settings_ELF_preserved','original_Settings_actual_RPM_runtime','original_Settings_all_loaded_libraries_have_RPM_provenance','actual_RPM_runtime_and_stdlib_checks','original_Settings_ten_pages_and_actual_panel_actions','system_Python_preserved','original_theme_ELF_preserved','original_theme_actual_RPM_ephem_opened','original_theme_one_shot_changes_all_theme_values','original_theme_values_exactly_restored'}

def assess(result):
    checks=result.get('repository_settings_original_checks',{});setup=result.get('tests',{})
    passed=result.get('status') in ['repository-settings-original-actions-recorded','repository-packaged-launchers-recorded'] and SETUP<=set(setup) and all(x.get('passed') is True for x in setup.values()) and REQUIRED<=set(checks) and all(x.get('passed') is True for x in checks.values())
    return {'all_repository_settings_original_action_checks_passed':passed,'repository_settings_scope_limits':['Historical signed Fedora Python/binding cohort, not current Fedora45-repository-only runtime','Ten Settings page visibility + actual panel-height change/restore + theme one-shot counterfactual only','No automatic solar/location/scheduler/LightDM/Plymouth, physical hardware/login, all Settings actions, production security or full desktop parity acceptance']}

def runtime_env():
    env={k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','LD_'))}
    env.update(PYTHONHOME=PYROOT,PYTHONPATH=PYROOT+'/lib64/python3.14/site-packages:'+PYROOT+'/lib/python3.14/site-packages',LD_LIBRARY_PATH=PYROOT+'/lib64',PYTHONDONTWRITEBYTECODE='1',DESERT_SETTINGS_DIAGNOSTICS='1')
    return env

def audit_loaded(probe,maps):
    entries=json.loads(gzip.decompress((ROOT/'reports/actual-RPM-file-hashes.json.gz').read_bytes()));expected={x['path']:x['sha256'] for x in entries};paths=set()
    for line in maps.splitlines():
        if '/' in line:
            path='/'+line.split('/',1)[1]
            if '.so' in path:paths.add(path)
    result=[]
    for name in sorted(paths):
        path=Path(name);row={'path':name,'verified':False}
        if path.is_file() and path.is_relative_to(PREFIX):
            actual=hashlib.sha256(path.read_bytes()).hexdigest();row.update(actual_SHA256=actual,verified=expected.get(path.relative_to(PREFIX).as_posix())==actual)
        elif path.is_file():
            q=probe.run(['rpm','-qf','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}',str(path.resolve())]);row.update(actual_RPM=q.stdout,verified=q.returncode==0 and q.stdout.endswith('|Fedora Project'))
        result.append(row)
    return result

def run_settings(probe,packaged=False):
    before=core_snapshot();checks={};probe.result['repository_settings_original_checks']=checks
    def check(name,value,**detail):checks[name]={'passed':bool(value),'execution':'current','detail':detail}
    helpers=json.loads(Path('/opt/desert-compat/helper-manifest.json').read_text());expected={x['name']:x['sha256'] for x in helpers}
    binary=Path('/usr/libexec/desert-original-binaries/desert-settings')
    check('original_Settings_ELF_preserved',hashlib.sha256(binary.read_bytes()).hexdigest()==expected['desert-settings'])
    dest=probe.out/'actual-RPM-Settings-runtime';dest.mkdir(exist_ok=True)
    q=probe.run(['/usr/bin/python3','/opt/desert-compat/repository_python_runtime_review.py','runtime',str(ROOT),str(dest)],timeout=90)
    (probe.out/'Settings-RPM-runtime-probe.log').write_text(q.stdout+q.stderr)
    report=dest/'repository-python-prefix-runtime.json';report=json.loads(report.read_text()) if report.is_file() else {}
    check('actual_RPM_runtime_and_stdlib_checks',q.returncode==0 and report.get('all_repository_RPM_prefix_import_checks_passed') is True,actual_checks=report.get('checks'))
    command=['/usr/local/bin/desert-settings'] if packaged else [str(binary)]
    env={k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','LD_'))} if packaged else runtime_env()
    app=probe.spawn(command,'original-Settings-actual-RPM',env=env);time.sleep(6)
    if packaged:
        check('default_packaged_Settings_launcher_used',command==['/usr/local/bin/desert-settings'] and not Path('/opt/desert-native-python-abi-probe').exists())
    try:
        maps=Path('/proc',str(app.pid),'maps').read_text()
    except OSError:maps=''
    check('original_Settings_actual_RPM_runtime',app.poll() is None and PYROOT+'/lib64/libpython3.14.so.1.0' in maps and '/opt/desert-native-python-abi-probe/' not in maps,exit_code=app.poll())
    (probe.out/'original-Settings-actual-library-maps.txt').write_text(maps)
    prov=audit_loaded(probe,maps);(probe.out/'original-Settings-actual-RPM-provenance.json').write_text(json.dumps(prov,indent=2))
    check('original_Settings_all_loaded_libraries_have_RPM_provenance',bool(prov) and all(x['verified'] for x in prov),loaded_libraries=len(prov),unverified=[x for x in prov if not x['verified']])
    if app.poll() is None:
        probe.settings_actions(app)
        activated=probe.activate_named('Video Wallpapers');time.sleep(2)
        labels={n for _,r,n,b in probe.widgets() if r=='label' and len(b)==4 and min(b[:2])>=0 and min(b[2:])>0}
        probe.check('original_settings_page_video_wallpapers',activated and 'Video Wallpapers' in labels and app.poll() is None)
        probe.activate_named('Panel');time.sleep(1)
        probe.shot('22-original-settings-official-RPM','Original Settings Panel with official signed Fedora RPM Python; current run actual UI actions, not old screenshots')
        check('original_Settings_ten_pages_and_actual_panel_actions',all(probe.test.get('original_settings_page_'+p,{}).get('passed') is True for p in PAGES) and all(probe.test.get(x,{}).get('passed') is True for x in ['original_settings_panel_height_changes_real_xfconf','original_settings_panel_height_restores_through_ui']),actual_UI_checks={k:v['passed'] for k,v in probe.test.items() if k.startswith('original_settings_')})
        if packaged:
            from application_identity_probes import observe
            observe(probe,app.pid,'original_Settings')
        os.killpg(app.pid,signal.SIGTERM)
    else:check('original_Settings_ten_pages_and_actual_panel_actions',False)
    theme=Path('/usr/libexec/desert-original-binaries/desert-theme-daemon');check('original_theme_ELF_preserved',hashlib.sha256(theme.read_bytes()).hexdigest()==expected['desert-theme-daemon'])
    channels=[('xsettings','/Net/ThemeName'),('xsettings','/Net/IconThemeName'),('xfwm4','/general/theme')];gkeys=['color-scheme','gtk-theme','icon-theme']
    def readx():return {c+':'+k:probe.run(['xfconf-query','-c',c,'-p',k]).stdout.strip() for c,k in channels}
    def readg():return {k:probe.run(['gsettings','get','org.gnome.desktop.interface',k]).stdout.strip().strip("'") for k in gkeys}
    def setx(values):return all([probe.run(['xfconf-query','-c',c,'-p',k,'-s',values[c+':'+k]]).returncode==0 for c,k in channels])
    def setg(values):return all([probe.run(['gsettings','set','org.gnome.desktop.interface',k,values[k]]).returncode==0 for k in gkeys])
    bx,bg=readx(),readg()
    def invoke(name):
        trace=probe.out/(name+'-openat.txt');p=probe.spawn(['strace','-f','-e','trace=openat','-o',str(trace),'/usr/local/bin/desert-theme-daemon' if packaged else str(theme)],name,env=env if packaged else runtime_env())
        try:p.wait(timeout=30)
        except Exception:
            os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
        return p.returncode,trace.read_text() if trace.exists() else ''
    try:
        code,log=invoke('theme-RPM-observe');chosenx,choseng=readx(),readg();choice=chosenx['xsettings:/Net/ThemeName'];recognized=code==0 and choice in ['DESERT','DESERT-Dark']
        opposite='DESERT' if choice=='DESERT-Dark' else 'DESERT-Dark';fx={k:opposite for k in chosenx};fg={k:('prefer-light' if opposite=='DESERT' else 'prefer-dark') if k=='color-scheme' else opposite for k in gkeys}
        initialized=recognized and setx(fx) and setg(fg) and readx()==fx and readg()==fg
        code,log=invoke('theme-RPM-counterfactual');afterx,afterg=readx(),readg()
        matching=[line for line in log.splitlines() if PYROOT+'/lib64/python3.14/site-packages/ephem/_libastro' in line and '= -1' not in line]
        check('original_theme_actual_RPM_ephem_opened',code==0 and bool(matching) and '/opt/desert-native-python-abi-probe/' not in log,actual_ephem_successful_opens=matching)
        check('original_theme_one_shot_changes_all_theme_values',initialized and code==0 and afterx==chosenx and afterg==choseng and all(afterx[k]!=fx[k] for k in fx) and all(afterg[k]!=fg[k] for k in fg),counterfactual_x=fx,actual_x=afterx,counterfactual_g=fg,actual_g=afterg,not_automatic_theme_acceptance=True)
    finally:
        restored=setx(bx) and setg(bg);check('original_theme_values_exactly_restored',restored and readx()==bx and readg()==bg)
        check('system_Python_preserved',before==core_snapshot())
