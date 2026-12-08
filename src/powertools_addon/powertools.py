#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Additive Power Tools: native theme, real installed-app launch, explicit query plans.
No desktop/theme replacement, hidden installer, auto-authorization or success stub.
"""
import argparse,json,os,re,shutil,subprocess
from pathlib import Path
CATALOG=Path(__file__).with_name('features.json')
BLOCKED={'shell','layouts'}
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9+_.-]{0,180}\Z')

def features():
    data=json.loads(CATALOG.read_text());rows=data['features'];ids=[r['id'] for r in rows]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate feature identity')
    for row in rows:
        if not NAME.fullmatch(row['id']) or any(not NAME.fullmatch(p) for p in row.get('packages',[])):raise ValueError('Unsafe package or feature name')
    return rows

def state():
    return {'purpose':'Add-on only; preserve all original DesertOS shell/settings/themes','features':[{'id':f['id'],'name':f['name'],'binary_available':bool(shutil.which(f.get('check',''))),'functional_acceptance':False,'policy':'blocked-desktop-replacement' if f['id'] in BLOCKED else 'query-and-installed-app-launch-only'} for f in features()],'automatic_installation':False,'original_Desert_UI_replaced':False,'all_Zorin_Winux_Pro_features_implemented':False,'full_parity':False}

def query_plan(ident):
    row=next((r for r in features() if r['id']==ident),None)
    if not row:raise ValueError('Unknown feature')
    if ident in BLOCKED:raise ValueError('Desktop/layout replacement blocked: keep DesertOS unchanged')
    requests=[]
    for package in row.get('packages',[]):
        if package.startswith(('com.','org.','io.','net.')):
            requests.append({'ecosystem':'Flatpak','package':package,'query':['flatpak','remote-info','flathub',package],'available':None,'note':'Requires existing trusted remote; no automatic remote-add'})
        else:
            requests.extend([{'ecosystem':'DNF-search','package':package,'query':['dnf','search',package],'available':None},{'ecosystem':'DNF-exact-provider','package':package,'query':['dnf','repoquery','--available','--queryformat','%{name}|%{evr}|%{repoid}',package],'available':None}])
    return {'feature':ident,'requests':requests,'unverified_package_names_from_catalogue':True,'read_only':True,'installation_executed':False,'functional_acceptance':False}

def execute_queries(plan):
    for row in plan['requests']:
        try:
            p=subprocess.run(row['query'],capture_output=True,text=True,timeout=45,check=False)
            row.update(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)
            # Search exit0 is not proof of exact availability or feature functionality.
            if row['ecosystem']=='DNF-exact-provider':row['available']=p.returncode==0 and any(x.split('|')[0]==row['package'] for x in p.stdout.splitlines())
            elif row['ecosystem']=='Flatpak':row['available']=p.returncode==0 and bool(p.stdout.strip())
        except (OSError,subprocess.TimeoutExpired) as e:row.update(error=str(e),available=False)
    return plan

def gui():
    import gi
    gi.require_version('Gtk','3.0');from gi.repository import Gtk,Gio,GLib
    GLib.set_prgname('desert-power-tools')
    win=Gtk.Window(title='Power Tools — add-on DesertOS');win.set_default_size(1000,700)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);box.set_border_width(18);win.add(box)
    label=Gtk.Label(label='Tambahan fitur, bukan pengganti DesertOS. Paket tersedia ≠ fitur sudah lulus.',xalign=0);label.set_line_wrap(True);box.pack_start(label,False,False,0)
    scroll=Gtk.ScrolledWindow();box.pack_start(scroll,True,True,0);listing=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);scroll.add(listing)
    apps=list(Gio.AppInfo.get_all())
    for f in features():
        row=Gtk.Box(spacing=12);name=Gtk.Label(label=f['name'],xalign=0);name.set_line_wrap(True);row.pack_start(name,True,True,0)
        matched=[a for a in apps if a.get_executable() and Path(a.get_executable()).name==f.get('check') and a.should_show()]
        unique={a.get_id():a for a in matched};app=next(iter(unique.values())) if len(unique)==1 else None
        status=Gtk.Label(label='Layout/shell diblokir' if f['id'] in BLOCKED else 'Aplikasi terpasang' if app else 'Belum ada launcher unik');row.pack_start(status,False,False,0)
        button=Gtk.Button(label='Buka aplikasi');button.set_sensitive(app is not None and f['id'] not in BLOCKED)
        if app:
            icon=app.get_icon()
            if icon is not None:row.pack_start(Gtk.Image.new_from_gicon(icon,Gtk.IconSize.BUTTON),False,False,0)
            def open_app(_button,a=app):
                try:a.launch([],None)
                except Exception as e:
                    dialog=Gtk.MessageDialog(transient_for=win,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=str(e));dialog.run();dialog.destroy()
            button.connect('clicked',open_app)
        row.pack_end(button,False,False,0);listing.pack_start(row,False,False,0)
    note=Gtk.Label(label='Periksa rencana: desert-power-tools --plan <id> | Jalankan kueri hanya-baca: --query <id>',xalign=0);note.set_selectable(True);box.pack_start(note,False,False,0)
    win.connect('destroy',Gtk.main_quit);win.show_all();Gtk.main()

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group();g.add_argument('--state',action='store_true');g.add_argument('--plan');g.add_argument('--query');a=p.parse_args()
    if a.state:print(json.dumps(state(),indent=2))
    elif a.plan:print(json.dumps(query_plan(a.plan),indent=2))
    elif a.query:print(json.dumps(execute_queries(query_plan(a.query)),indent=2))
    else:
        if os.getuid()==0:raise SystemExit('Run GUI as ordinary user, not root')
        gui()
if __name__=='__main__':main()
