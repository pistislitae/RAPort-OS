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

VISUAL_REQUIRED={'original_menu_consumer_does_not_self_export','counterfactual_local_menu_visible_before_shell_export','actual_shell_shows_menubar_setting_received_by_GTK','local_Thunar_menubar_hidden_with_global_menu','global_menu_action_still_works_with_local_menubar_hidden','shell_menu_settings_exactly_restored'}

def assess_visual(result):
    checks=result.get('repository_exporter_visual_checks',{})
    return {'all_repository_exporter_visual_checks_passed':assess_exporter(result)['all_repository_exporter_action_checks_passed'] and VISUAL_REQUIRED<=set(checks) and all(x.get('passed') is True for x in checks.values())}

def run_exporter(probe):
    checks={};probe.result['repository_exporter_action_checks']=checks
    def check(name,value,**detail):checks[name]={'passed':bool(value),'execution':'current','detail':detail}
    check('original_ubuntu_appmenu_libraries_absent',not Path('/usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so').exists() and not list(Path('/usr/lib64').glob('libappmenu-gtk3-parser.so*')))
    paths=['/usr/lib64/gtk-3.0/modules/libunity-gtk-module.so','/usr/lib64/libunity-gtk3-parser.so.0']
    owners=[probe.run(['rpm','-qf','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}',p]) for p in paths]
    check('unity_exporter_and_parser_owned_by_actual_Fedora_RPMs',all(p.returncode==0 and p.stdout.endswith('|Fedora Project') for p in owners) and owners[0].stdout.startswith('unity-gtk3-module|') and owners[1].stdout.startswith('libunity-gtk3-parser|'),rpm_owners=[p.stdout for p in owners])
    help_result=probe.run(['thunar','--help']);(probe.out/'actual-native-Thunar-CLI-help.txt').write_text(help_result.stdout+help_result.stderr)
    baseline=probe.thunar_window_ids();app=probe.spawn(['thunar',str(Path.home())],'Fedora-thunar-unity-export');time.sleep(4)
    wins=probe.thunar_window_ids();maps=''
    pids=set()
    for wid in wins-baseline:
        owner=probe.run(['xprop','-id',wid,'_NET_WM_PID'])
        match=re.search(r'=\s*(\d+)',owner.stdout)
        if match:pids.add(match[1])
    for pid in sorted(pids):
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
        focus_thunar(probe)
        probe.global_menu_action()
        state=probe.result.get('global_menu_action',{})
        check('original_globalmenu_New_Window_creates_real_Thunar_window',probe.result.get('tests',{}).get('original_global_menu_creates_real_thunar_window',{}).get('passed') is True,actual_action=state)
        run_visual(probe,allow_restart=not baseline)
        probe.shot('20-original-globalmenu-Fedora-unity','Actual original Desert globalmenu using Fedora unity GTK exporter; accepted only with real action and exact window restoration gates')
    finally:
        for wid in probe.thunar_window_ids()-baseline:probe.run(['wmctrl','-i','-c',wid])
        time.sleep(1)
        check('Thunar_window_state_restored',probe.thunar_window_ids()==baseline,before=sorted(baseline),after=sorted(probe.thunar_window_ids()))

def focus_thunar(probe):
    wins=probe.thunar_window_ids()
    if wins:probe.run(['wmctrl','-i','-a',sorted(wins)[0]]);time.sleep(1)

def run_visual(probe,allow_restart=False):
    """Reversible shell contract, not per-app UI removal or fake screenshot editing."""
    checks={};probe.result['repository_exporter_visual_checks']=checks
    def check(k,v,**details):checks[k]={'passed':bool(v),'execution':'current','detail':details}
    def local_files():return [(r,n,b) for _,r,n,b in probe.widgets() if n.replace('_','')=='File' and r in ['menu item','menu'] and len(b)==4 and b[0]>=0 and b[1]>40 and b[2]>0 and b[3]>0]
    panel_rows=[]
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            maps=(proc/'maps').read_text();command=(proc/'cmdline').read_bytes().split(b'\0')[0].decode(errors='replace')
        except OSError:continue
        if 'libdesertglobalmenu' in maps or Path(command).name=='xfce4-panel':
            panel_rows.append({'pid':int(proc.name),'command':command,'original_globalmenu_plugin_loaded':'libdesertglobalmenu' in maps,'application_exporter_loaded':'libunity-gtk-module.so' in maps})
    check('original_menu_consumer_does_not_self_export',any(x['original_globalmenu_plugin_loaded'] for x in panel_rows) and all(not x['application_exporter_loaded'] for x in panel_rows),actual_processes=panel_rows)
    trace_menu_export(probe,'before-shell-menu-settings')
    props=['/Gtk/ShellShowsMenubar','/Gtk/ShellShowsAppMenu'];before={}
    for prop in props:
        q=probe.run(['xfconf-query','-c','xsettings','-p',prop]);before[prop]={'exists':q.returncode==0,'value':q.stdout.strip()}
        if q.returncode==0 and q.stdout.strip() not in ['true','false']:raise RuntimeError('Unexpected nonboolean shell setting')
    try:
        for prop in props:probe.run(['xfconf-query','-c','xsettings','-p',prop,'--create','-t','bool','-s','false'])
        time.sleep(2);local_before=local_files();check('counterfactual_local_menu_visible_before_shell_export',bool(local_before),actual_local_menu=local_before)
        for prop in props:probe.run(['xfconf-query','-c','xsettings','-p',prop,'-s','true'])
        time.sleep(3)
        transition={'local_menu_after_live_setting_change':local_files()}
        if allow_restart and local_files():
            # Keep the exporter process/DBus connection alive. Killing/restarting
            # reused the same XID with a different bus name and lost panel tracking.
            old_windows=probe.thunar_window_ids()
            # Installed Thunar rejects --new-window. Use its real native Ctrl+N
            # only to prepare a fresh window, never as globalmenu action evidence.
            focus_thunar(probe);probe.key('ctrl+n');time.sleep(3)
            new_windows=probe.thunar_window_ids()-old_windows
            transition.update(before_windows=sorted(old_windows),new_windows=sorted(new_windows))
            if new_windows:
                for wid in old_windows:probe.run(['wmctrl','-i','-c',wid])
                time.sleep(1)
        (probe.out/'shell-menu-window-transition.json').write_text(json.dumps(transition,indent=2))
        code="import gi,json;gi.require_version('Gtk','3.0');from gi.repository import Gtk;s=Gtk.Settings.get_default();print(json.dumps({p:s.get_property(p) for p in ['gtk-shell-shows-menubar','gtk-shell-shows-app-menu']}))"
        q=probe.run(['/usr/bin/python3','-c',code]);(probe.out/'actual-GTK-shell-settings.json').write_text(q.stdout+q.stderr)
        try:settings=json.loads(q.stdout)
        except ValueError:settings={}
        check('actual_shell_shows_menubar_setting_received_by_GTK',q.returncode==0 and settings.get('gtk-shell-shows-menubar') is True and settings.get('gtk-shell-shows-app-menu') is True,settings=settings)
        focus_thunar(probe)
        export_properties=[]
        for wid in probe.thunar_window_ids():
            p=probe.run(['xprop','-id',wid,'_NET_WM_PID','_GTK_UNIQUE_BUS_NAME','_GTK_MENUBAR_OBJECT_PATH']);export_properties.append(p.stdout+p.stderr)
        (probe.out/'shell-menu-export-properties-after-change.txt').write_text('\n'.join(export_properties))
        trace_menu_export(probe,'after-shell-menu-settings')
        local_after=local_files();check('local_Thunar_menubar_hidden_with_global_menu',bool(local_before) and not local_after,actual_local_menu_after=local_after)
        focus_thunar(probe)
        probe.global_menu_action();state=probe.result.get('global_menu_action',{})
        check('global_menu_action_still_works_with_local_menubar_hidden',not local_after and bool(state.get('created_windows')),actual_action=state)
        probe.shot('21-original-globalmenu-shell-contract','Actual Fedora Unity exporter with native XFCE shell menu contract; no reconstructed scene; visual parity still requires original reference comparison')
    finally:
        restored={}
        for prop,state in before.items():
            args=['xfconf-query','-c','xsettings','-p',prop]
            probe.run(args+(['-s',state['value']] if state['exists'] else ['--reset']))
            q=probe.run(args);restored[prop]={'exists':q.returncode==0,'value':q.stdout.strip()}
        check('shell_menu_settings_exactly_restored',restored==before,before=before,after=restored)

def trace_menu_export(probe,label):
    """Observe the actual local DBus menu model, registrar and active X window."""
    rows=[]
    for wid in probe.thunar_window_ids():
        props=probe.run(['xprop','-id',wid,'_GTK_UNIQUE_BUS_NAME','_GTK_MENUBAR_OBJECT_PATH'])
        bus=re.search(r'_GTK_UNIQUE_BUS_NAME.*=\s*"(:[0-9.]+)"',props.stdout)
        path=re.search(r'_GTK_MENUBAR_OBJECT_PATH.*=\s*"(/[A-Za-z0-9_/]+)"',props.stdout)
        row={'window':wid,'actual_properties':props.stdout+props.stderr}
        if bus and path:
            for method,args in [('org.freedesktop.DBus.Introspectable.Introspect',[]),('org.gtk.Menus.Start',['[0]'])]:
                q=probe.run(['gdbus','call','--session','--dest',bus[1],'--object-path',path[1],'--method',method,*args])
                row[method]={'returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr}
        rows.append(row)
    q=probe.run(['gdbus','call','--session','--dest','com.canonical.AppMenu.Registrar','--object-path','/com/canonical/AppMenu/Registrar','--method','com.canonical.AppMenu.Registrar.GetMenus'])
    active=probe.run(['xprop','-root','_NET_ACTIVE_WINDOW'])
    (probe.out/(label+'-actual-menu-protocol.json')).write_text(json.dumps({'windows':rows,'registrar':{'returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr},'actual_active_X_window':active.stdout+active.stderr},indent=2))
