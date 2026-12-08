"""Original Desert global-menu actions with actual Fedora unity exporter, not dlopen parity."""
import json,os,re,time
from pathlib import Path
from remaining_acceptance import SETUP as OLD_SETUP
SETUP=(OLD_SETUP-{'original_gtk_exporter_module_present','original_gtk_exporter_schema_present'})|{'repository_gtk_exporter_module_present'}
REQUIRED={'original_ubuntu_appmenu_libraries_absent','unity_exporter_and_parser_owned_by_actual_Fedora_RPMs','actual_Thunar_loads_Fedora_unity_exporter','actual_GTK_menu_export_property','original_globalmenu_File_visible','original_globalmenu_New_Window_creates_real_Thunar_window','Thunar_window_state_restored'}

def assess_exporter(result):
    setup=result.get('tests',{});checks=result.get('repository_exporter_action_checks',{})
    passed=result.get('status')=='repository-exporter-actions-recorded' and SETUP<=set(setup) and all(v.get('passed') is True for v in setup.values()) and REQUIRED<=set(checks) and all(v.get('passed') is True for v in checks.values())
    return {'all_repository_exporter_action_checks_passed':passed,'repository_exporter_limits':['Original six panel ELFs and real File/New Window plus restoration only; not all GTK/Qt/Electron applications or full desktop parity','Other private-built runtimes remain migration gaps; no entire Fedora-repository-only compliance claim']}

def run_exporter(probe):
    checks={};probe.result['repository_exporter_action_checks']=checks
    def check(name,value,**detail):checks[name]={'passed':bool(value),'execution':'current','detail':detail}
    check('original_ubuntu_appmenu_libraries_absent',not Path('/usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so').exists() and not list(Path('/usr/lib64').glob('libappmenu-gtk3-parser.so*')))
    paths=['/usr/lib64/gtk-3.0/modules/libunity-gtk-module.so','/usr/lib64/libunity-gtk3-parser.so.0']
    owners=[probe.run(['rpm','-qf','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}',p]) for p in paths]
    check('unity_exporter_and_parser_owned_by_actual_Fedora_RPMs',all(p.returncode==0 and p.stdout.endswith('|Fedora Project') for p in owners) and owners[0].stdout.startswith('unity-gtk3-module|') and owners[1].stdout.startswith('libunity-gtk3-parser|'),rpm_owners=[p.stdout for p in owners])
    baseline=probe.thunar_window_ids();app=probe.spawn(['thunar',str(Path.home())],'Fedora-thunar-unity-export');time.sleep(4)
    wins=probe.thunar_window_ids();maps=''
    for pid in probe.run(['pgrep','-x','Thunar']).stdout.split():
        try:maps+=Path('/proc',pid,'maps').read_text()
        except OSError:pass
    (probe.out/'actual-thunar-library-maps.txt').write_text(maps)
    check('actual_Thunar_loads_Fedora_unity_exporter',bool(wins-baseline) and all(Path(p).name in maps for p in paths))
    properties=[]
    for wid in wins-baseline:
        probe.run(['wmctrl','-i','-a',wid]);time.sleep(.5)
        p=probe.run(['xprop','-id',wid,'_GTK_UNIQUE_BUS_NAME','_GTK_MENUBAR_OBJECT_PATH','_GTK_APP_MENU_OBJECT_PATH']);properties.append(p.stdout+p.stderr)
    (probe.out/'actual-unity-menu-export-properties.txt').write_text('\n'.join(properties))
    check('actual_GTK_menu_export_property',any(re.search(r'_GTK_MENUBAR_OBJECT_PATH.*=\s*"/',s) for s in properties))
    widgets=probe.widgets();check('original_globalmenu_File_visible',any(n.replace('_','')=='File' and len(b)==4 and 0<=b[1]<35 and b[0]>=0 for _,_,n,b in widgets))
    try:
        probe.global_menu_action()
        state=probe.result.get('global_menu_action',{})
        check('original_globalmenu_New_Window_creates_real_Thunar_window',probe.result.get('tests',{}).get('original_global_menu_creates_real_thunar_window',{}).get('passed') is True,actual_action=state)
        probe.shot('20-original-globalmenu-Fedora-unity','Actual original Desert globalmenu using Fedora unity GTK exporter; accepted only with real action and exact window restoration gates')
    finally:
        for wid in probe.thunar_window_ids()-baseline:probe.run(['wmctrl','-i','-c',wid])
        time.sleep(1)
        check('Thunar_window_state_restored',probe.thunar_window_ids()==baseline,before=sorted(baseline),after=sorted(probe.thunar_window_ids()))
