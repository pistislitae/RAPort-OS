#!/usr/bin/env python3
"""Static staging + isolated Fedora loader probe for six ORIGINAL DesertOS plugins.
This is a binary compatibility experiment, never a native-source rebuild claim.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

PLUGINS = {'desert-app':'desertapp', 'desert-control-center':'desertcontrolcenter',
           'desert-datetime':'desertdatetime', 'desert-global-menu':'desertglobalmenu',
           'desert-menu':'desertmenu', 'desert-weather':'desertweather'}


def stage():
    root=Path('work/desert-desktop-full/desktop')
    output=Path('work/compat-overlay');output.mkdir(parents=True,exist_ok=True)
    rows=[]
    for ident,module in PLUGINS.items():
        candidates=list(root.glob('filesystem-*/usr/lib/x86_64-linux-gnu/xfce4/panel/plugins/lib'+module+'.so'))
        if len(candidates)!=1: raise RuntimeError('Original plugin missing or ambiguous: '+ident)
        binary=candidates[0];base=binary.parents[6]
        desktop=base/'usr/share/xfce4/panel/plugins'/f'{ident}.desktop'
        if not desktop.is_file(): raise RuntimeError('Missing original plugin metadata')
        for src,dest in [(binary,output/'usr/lib64/xfce4/panel/plugins'/binary.name),
                         (desktop,output/'usr/share/xfce4/panel/plugins'/desktop.name)]:
            if src.is_symlink(): raise RuntimeError('Refusing symlink as plugin payload')
            dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);dest.chmod(0o644)
        rows.append({'plugin':ident,'module':module,'sha256':hashlib.sha256(binary.read_bytes()).hexdigest()})
    # Only original plugin support data, not Ubuntu libraries, autostarts, greeter,
    # package manager helpers or system configuration. All runtime libs stay Fedora.
    total=0
    for fs in root.glob('filesystem-*'):
        share=fs/'usr/share'
        for source in sorted(share.glob('desert*')):
            if not source.is_dir() or source.name.startswith('desert-lightdm'):continue
            for f in source.rglob('*'):
                if not f.is_file() or f.is_symlink():continue
                total+=f.stat().st_size
                if total>128*1024**2: raise RuntimeError('Plugin support data exceeds bounded probe scope')
                dest=output/'usr/share'/f.relative_to(share);dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(f,dest);dest.chmod(0o644)
        for f in (share/'glib-2.0/schemas').glob('*desert*.xml'):
            dest=output/'usr/share/glib-2.0/schemas'/f.name
            dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest);dest.chmod(0o644)
    target=output/'opt/desert-compat';target.mkdir(parents=True,exist_ok=True)
    (target/'original-hashes.json').write_text(json.dumps(rows,indent=2))


def runtime():
    if os.getuid()==0: raise RuntimeError('Original code must never run as root')
    if Path('/var/run/docker.sock').exists(): raise RuntimeError('Forbidden host socket')
    ident=os.environ['DESERT_PLUGIN'];module=PLUGINS[ident]
    out=Path('/evidence')/ident;out.mkdir(exist_ok=True)
    result={'plugin':ident,'target':'Fedora45-XFCE-X11','original_ubuntu_elf':True,
            'native_source_rebuilt':False,'network_enabled':False,'plugin_mapped':False,
            'complete_functionality_verified':False,'desktop_parity_verified':False}
    procs=[]
    def spawn(args,name):
        with (out/name).open('w') as f:
            p=subprocess.Popen(args,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        procs.append(p);return p
    try:
        binary=Path('/usr/lib64/xfce4/panel/plugins')/('lib'+module+'.so')
        expected=next(x for x in json.loads(Path('/opt/desert-compat/original-hashes.json').read_text()) if x['plugin']==ident)['sha256']
        result['original_hash_preserved']=hashlib.sha256(binary.read_bytes()).hexdigest()==expected
        assert result['original_hash_preserved']
        loader=subprocess.run(['ldd','-r',str(binary)],capture_output=True,text=True,timeout=15)
        (out/'loader.txt').write_text(loader.stdout+loader.stderr)
        result['loader_dependencies_resolved']=loader.returncode==0 and 'not found' not in loader.stdout+loader.stderr and 'undefined symbol:' not in loader.stdout+loader.stderr
        spawn(['Xvfb',':99','-screen','0','1280x720x24','-nolisten','tcp'],'xvfb.log')
        os.environ.update(DISPLAY=':99',XDG_SESSION_TYPE='x11',GDK_BACKEND='x11')
        for _ in range(50):
            if subprocess.run(['xdpyinfo'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:break
            time.sleep(.1)
        else: raise RuntimeError('Display startup failed')
        cfg=Path.home()/'.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml'
        cfg.parent.mkdir(parents=True,exist_ok=True)
        cfg.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0"><property name="configver" type="int" value="2"/>
<property name="panels" type="array"><value type="int" value="1"/>
<property name="panel-1" type="empty"><property name="position" type="string" value="p=6;x=640;y=16"/>
<property name="position-locked" type="bool" value="true"/><property name="size" type="uint" value="32"/>
<property name="length" type="uint" value="100"/><property name="plugin-ids" type="array"><value type="int" value="1"/></property></property></property>
<property name="plugins" type="empty"><property name="plugin-1" type="string" value="'''+ident+'''"/></property></channel>''')
        spawn(['xfwm4','--compositor=off'],'xfwm.log');time.sleep(1)
        panel=spawn(['xfce4-panel','--disable-wm-check'],'panel.log');time.sleep(8)
        mapped=[]
        for p in Path('/proc').glob('[0-9]*/maps'):
            try:
                if str(binary) in p.read_text(): mapped.append(int(p.parent.name))
            except (OSError,PermissionError):pass
        result['plugin_mapped']=bool(mapped);result['panel_alive']=panel.poll() is None
        # Screenshot records the real original plugin; still not a feature PASS.
        import gi
        gi.require_version('Gdk','3.0')
        from gi.repository import Gdk
        Gdk.init([]);window=Gdk.get_default_root_window()
        pixbuf=Gdk.pixbuf_get_from_window(window,0,0,1280,720)
        if pixbuf:pixbuf.savev(str(out/'original-plugin.png'),'png',[],[])
        result['probe_completed']=True
    except Exception as exc:
        result['probe_completed']=False
        # Failure detail stays in encrypted evidence, never published raw.
        (out/'probe-error.txt').write_text(type(exc).__name__+': '+str(exc))
    finally:
        for p in reversed(procs):
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
        (out/'result.json').write_text(json.dumps(result,indent=2))


if __name__=='__main__':
    {'stage':stage,'runtime':runtime}[sys.argv[1]]()
