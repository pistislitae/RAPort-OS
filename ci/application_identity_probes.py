"""Actual X11 window identity + active XDG launcher/icon agreement, not all apps/GPU."""
import json,os,re,time
from pathlib import Path

def observe(probe,pid,label):
    import gi
    gi.require_version('Gtk','3.0');from gi.repository import Gio,Gtk,GdkPixbuf
    q=probe.run(['/usr/bin/desert-application-identity']);plan=json.loads(q.stdout) if q.returncode==0 else {};apps=plan.get('applications',[])
    wins=probe.run(['xdotool','search','--onlyvisible','--pid',str(pid)]).stdout.splitlines();observed=[]
    for wid in wins:
        p=probe.run(['xprop','-id',wid,'WM_CLASS','_GTK_APPLICATION_ID']);text=p.stdout
        classes=[];appids=[]
        for line in text.splitlines():
            if line.startswith('WM_CLASS'):classes=[x.casefold() for x in re.findall(r'"([^"\n]+)"',line)]
            if line.startswith('_GTK_APPLICATION_ID'):appids=re.findall(r'"([^"\n]+)"',line)
        if not classes:continue
        candidates=[]
        for field in ['StartupWMClass','desktop_id','exec_identity']:
            if field=='desktop_id':candidates=[a for a in apps if a['desktop_id'].removesuffix('.desktop').casefold() in classes or a['desktop_id'].removesuffix('.desktop') in appids]
            else:candidates=[a for a in apps if a.get(field,'').casefold() in classes and a.get(field)]
            canonical={str(Path(a['source']).resolve()):a for a in candidates};candidates=list(canonical.values())
            if candidates:break
        match=candidates[0] if len(candidates)==1 else None;valid=False;actual_icon=None;icon_file=None
        if match:
            app=Gio.DesktopAppInfo.new(match['desktop_id']);actual_icon=app.get_string('Icon') if app else None;value=match.get('selected_icon')
            if value:
                if Path(value).is_absolute():icon_file=value
                else:
                    info=Gtk.IconTheme.get_default().lookup_icon(value,54,Gtk.IconLookupFlags.FORCE_SIZE)
                    icon_file=info.get_filename() if info else None
                if icon_file:
                    try:pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(icon_file,54,54,True);valid=pix.get_width()>0 and pix.get_height()>0 and actual_icon==value and value not in {'application-x-executable','image-missing','unknown'}
                    except Exception:pass
        observed.append({'window':wid,'actual_WM_CLASS':classes,'actual_GTK_application_id':appids,'unique_application_match':bool(match),'desktop_id':match['desktop_id'] if match else None,'desktop_Icon':actual_icon,'resolved_image_file':icon_file,'actual_icon_load_and_active_launcher_agree':valid,'arbitrary_manual_mapping_used':False})
    passed=bool(observed) and all(x['actual_icon_load_and_active_launcher_agree'] for x in observed)
    probe.result.setdefault('application_identity_observations',{})[label]=observed
    probe.check('active_launcher_and_actual_window_icon_identity_'+label,passed)
    (probe.out/'actual-application-identity-observations.json').write_text(json.dumps(probe.result['application_identity_observations'],indent=2))
    return passed

def run_additive_tools(probe):
    before={c:probe.run(['xfconf-query','-c',c,'-lv']).stdout for c in ['xsettings','xfwm4','xfce4-panel']}
    q=probe.run(['/usr/local/bin/desert-power-tools','--state']);state=json.loads(q.stdout) if q.returncode==0 else {};probe.check('additive_Power_Tools_33_catalogue_not_false_feature_acceptance',len(state.get('features',[]))==33 and all(x.get('functional_acceptance') is False for x in state.get('features',[])) and state.get('original_Desert_UI_replaced') is False)
    p=probe.spawn(['/usr/local/bin/desert-power-tools'],'additive-power-tools');time.sleep(4)
    windows=probe.run(['xdotool','search','--onlyvisible','--pid',str(p.pid)]).stdout.splitlines();probe.check('actual_additive_Power_Tools_window_visible',p.poll() is None and bool(windows))
    if windows:probe.shot('24-additive-power-tools','Actual additive Power Tools under original Desert theme. Catalogue/installed-app launch surface only, not all features installed or accepted.')
    after={c:probe.run(['xfconf-query','-c',c,'-lv']).stdout for c in before};probe.check('Power_Tools_does_not_replace_original_theme_layout_or_panel',before==after)
    (probe.out/'additive-power-tools-state.json').write_text(json.dumps(state,indent=2))
    if p.poll() is None:
        import signal
        os.killpg(p.pid,signal.SIGTERM)

REQUIRED_FOCUS_CHECKS={'automatic_application_identity_plan_applied','active_launcher_and_actual_window_icon_identity_original_Software','active_launcher_and_actual_window_icon_identity_original_Settings','additive_Power_Tools_33_catalogue_not_false_feature_acceptance','actual_additive_Power_Tools_window_visible','Power_Tools_does_not_replace_original_theme_layout_or_panel'}
def assess_identity(result):
    tests=result.get('tests',{})
    return {'all_application_identity_and_additive_tools_scoped_checks_passed':result.get('status')=='repository-packaged-launchers-recorded' and REQUIRED_FOCUS_CHECKS<=set(tests) and all(tests[x].get('passed') is True for x in REQUIRED_FOCUS_CHECKS),'application_identity_scope':'Observed original Software/Settings X11 windows and active XDG metadata; not all apps, dock pixel equality, login persistence, Qt/Electron/Flatpak or all hardware. Power Tools catalogue/GUI preservation only, not all listed features.'}
