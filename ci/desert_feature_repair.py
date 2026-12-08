#!/usr/bin/env python3
"""Original-component repair experiments. No mapped/UI-only test implies full parity."""
import ast,configparser,ctypes,ctypes.util,hashlib,json,os,re,shutil,signal,socket,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
from desert_desktop_detail import stage as stage_desktop,sha
from desert_binary_probe import PLUGINS
from feature_acceptance import assess,retain_validated_passes

HELPERS=('desert-settings','desert-software','desert-theme-daemon','desert-corners',
 'desert-dynamic-workspaces','desert-calendar-notifications','desert-context-menu',
 'desert-timezone','desert-keyboard-layout','desert-cursor','desert-event',
 'desert-templates','desert-picom','xwinwrap','cortile','skippy-xd')
MODES=('picom-glx','picom-xrender','xfwm')

def stage():
    stage_desktop()
    root=Path('work/desert-desktop-full/desktop');overlay=Path('work/compat-overlay')
    meta=overlay/'opt/desert-compat';rows=[];needed=set((meta/'runtime-provides.txt').read_text().splitlines())
    staged=set(HELPERS)|{'picom','desert-calendar','desert-calculator'}
    unpacked=Path('work/unpacked-analysis');unpacked.mkdir(exist_ok=True)
    for base in sorted(root.glob('filesystem-*')):
        for name in HELPERS:
            candidates=[base/d/name for d in ['usr/local/bin','usr/bin','usr/libexec']]
            candidates=[p for p in candidates if p.is_file() and not p.is_symlink()]
            if not candidates:continue
            if len({sha(p) for p in candidates})!=1:raise RuntimeError('Conflicting original helper locations: '+name)
            src=candidates[0]
            dest=overlay/'usr/local/bin'/name;dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,dest);dest.chmod(0o755)
            row={'name':name,'source_path':str(src.relative_to(base)),'sha256':sha(src),'packed':False,'needed':[]}
            analysis=src
            if src.read_bytes().startswith(b'\x7fELF'):
                if b'This file is packed with the UPX' in src.read_bytes():
                    row['packed']=True
                    target=unpacked/name
                    result=subprocess.run(['upx','-d','-o',str(target),str(src)],capture_output=True,text=True,timeout=30)
                    row['static_unpack_ok']=result.returncode==0
                    if result.returncode==0:analysis=target
                symbols=subprocess.run(['readelf','-W','--dyn-syms',str(analysis)],capture_output=True,text=True,timeout=20).stdout
                row['undefined_dynamic_symbols']=[line.strip() for line in symbols.splitlines() if ' UND ' in line]
                row['symbol_version_requirements']=subprocess.run(['readelf','-W','--version-info',str(analysis)],capture_output=True,text=True,timeout=20).stdout
                row['python_runtime_symbols']=[line.strip() for line in symbols.splitlines() if re.search(r'\b_PyRuntime\b',line)]
                text=subprocess.run(['readelf','-d',str(analysis)],capture_output=True,text=True,timeout=20).stdout
                for soname in re.findall(r'\(NEEDED\).*?\[(.*?)\]',text):
                    if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.so(?:\.[0-9]+)*',soname):raise ValueError('Unsafe SONAME')
                    row['needed'].append(soname)
                    if not (overlay/'usr/lib64'/soname).exists() and not (Path('/opt/desert-native-python-abi-probe/lib')/soname).exists():needed.add(soname+'()(64bit)')
            rows.append(row)
        # Original application resources were previously absent from the theme-only stage.
        # Copy explicit data roots, not arbitrary system files or Ubuntu runtime libraries.
        for data_name in ['desert-settings','desert-weather','desert-locale','desert-software']:
            resource=base/'usr/share'/data_name
            if resource.is_dir():
                for src in resource.rglob('*'):
                    if src.is_file() and not src.is_symlink():
                        dest=overlay/'usr/share'/data_name/src.relative_to(resource);dest.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copy2(src,dest);dest.chmod(0o644)
        default_video=base/'usr/share/desert-lightdm/themes/desert/img/video/movie.mp4'
        if default_video.is_file() and not default_video.is_symlink():
            expected='f3c676c8f486c1bc67f2c24ea5518fdf330db2d016b8a19adadac150d724905a'
            if default_video.stat().st_size!=6141570 or sha(default_video)!=expected:raise RuntimeError('Original default video identity changed')
            dest=overlay/'usr/share/desert-lightdm/themes/desert/img/video/movie.mp4';dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(default_video,dest);dest.chmod(0o644)
            (meta/'settings-default-video.json').write_text(json.dumps({'original_iso_path':str(default_video.relative_to(base)),'bytes':6141570,'sha256':expected,'reconstruction':False},indent=2))
        conf=base/'usr/local/bin/desert.conf'
        if conf.exists():shutil.copy2(conf,overlay/'usr/local/bin/desert.conf')
        for src in (base/'usr/share/applications').glob('desert-*.desktop'):
            text=src.read_text(errors='replace')
            match=re.search(r'^Exec=(?:/usr/local/bin/)?([A-Za-z0-9_-]+)(?:\s|$)',text,re.M)
            if match and match[1] in staged:
                dest=overlay/'usr/share/applications'/src.name;dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(src,dest);dest.chmod(0o644)
        for src in (base/'usr/share/glib-2.0/schemas').glob('*appmenu*.xml'):
            dest=overlay/'usr/share/glib-2.0/schemas'/src.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);dest.chmod(0o644)
        # The original GTK exporter library is staged by stage_desktop, not replaced by a panel fork.
        for src in base.rglob('appmenu-registrar'):
            if src.is_file() and not src.is_symlink() and src.read_bytes().startswith(b'\x7fELF'):
                dest=overlay/'usr/libexec/desert-original-appmenu-registrar';dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(src,dest);dest.chmod(0o755)
        # Read-only original greeter source for native dependency review, never install or start PAM here.
        source=base/'usr/lib/desert-lightdm'
        if source.is_dir():
            for src in source.rglob('*'):
                if src.is_file() and not src.is_symlink():
                    dest=meta/'greeter-review'/src.relative_to(source);dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(src,dest);dest.chmod(0o644)
    if not (meta/'settings-default-video.json').is_file():raise RuntimeError('Exact original Settings default movie missing from ISO extraction')
    videos=[p for p in root.rglob('*') if p.is_file() and not p.is_symlink() and p.suffix.lower() in ('.mp4','.webm') and 128000<p.stat().st_size<8*1024**2]
    if videos:
        src=min(videos,key=lambda p:(p.stat().st_size,str(p)))
        dest=overlay/'usr/share/desert-port-test/reference-video.mp4';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);dest.chmod(0o644)
        (meta/'video-reference.json').write_text(json.dumps({'source':str(src.relative_to(root)),'sha256':sha(src),'bytes':src.stat().st_size,'original_asset':True},indent=2))
    abi=[]
    for base in sorted(root.glob('filesystem-*')):
        info={}
        for header in base.glob('usr/include/python3.*/patchlevel.h'):
            text=header.read_text(errors='replace');m=re.search(r'^#define\s+PY_VERSION\s+"([^"]+)"',text,re.M)
            if m:info['original_python_version']=m[1]
        for config in base.glob('usr/lib/python3.*/_sysconfigdata*.py'):
            try:
                tree=ast.parse(config.read_text())
                node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='build_time_vars' for t in n.targets))
                values=ast.literal_eval(node.value)
                info['original_python_config']={k:values[k] for k in ['CONFIG_ARGS','VERSION','LDVERSION','Py_DEBUG','Py_GIL_DISABLED','WITH_PYMALLOC','WITH_MIMALLOC'] if k in values}
            except Exception as e:info['config_parse_error']=type(e).__name__
        for lib in base.glob('usr/lib/x86_64-linux-gnu/libpython*.so.*'):
            text=subprocess.run(['readelf','-W','--dyn-syms',str(lib)],capture_output=True,text=True,timeout=20).stdout
            info['original_runtime_symbol_rows']=[line.strip() for line in text.splitlines() if re.search(r'\b_PyRuntime\b',line)]
            versions=subprocess.run(['strings',str(lib)],capture_output=True,text=True,timeout=20).stdout
            info['original_runtime_version_strings']=re.findall(r'^3\.(?:13|14|15)\.\d+[^\n]{0,120}',versions,re.M)[:10]
            info['source_library_used_only_for_static_analysis']=True
        if info:abi.append(info)
    (meta/'python-abi-reference.json').write_text(json.dumps(abi,indent=2))
    (meta/'helper-manifest.json').write_text(json.dumps(rows,indent=2))
    (meta/'runtime-provides.txt').write_text('\n'.join(sorted(needed))+'\n')


def calculator_display_is(widgets,value):
    # A digit key named '5' is NOT evidence of the calculation result.
    # The original display is a wide GtkLabel above its button grid.
    frames=[b for _,role,name,b in widgets if role=='frame' and name=='DESERT Calculator' and len(b)==4]
    return any(role=='label' and name.strip()==value and len(b)==4 and b[2]>150 and b[3]>=30
        and f[0]<=b[0] and b[0]+b[2]<=f[0]+f[2] and f[1]+35<=b[1]<f[1]+f[3]/3
        for _,role,name,b in widgets for f in frames)


def compositor_owner():
    x=ctypes.CDLL(ctypes.util.find_library('X11'))
    x.XOpenDisplay.argtypes=[ctypes.c_char_p];x.XOpenDisplay.restype=ctypes.c_void_p
    x.XInternAtom.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int];x.XInternAtom.restype=ctypes.c_ulong
    x.XGetSelectionOwner.argtypes=[ctypes.c_void_p,ctypes.c_ulong];x.XGetSelectionOwner.restype=ctypes.c_ulong
    x.XCloseDisplay.argtypes=[ctypes.c_void_p]
    d=x.XOpenDisplay(None)
    if not d:return 0
    atom=x.XInternAtom(d,b'_NET_WM_CM_S0',0);owner=x.XGetSelectionOwner(d,atom);x.XCloseDisplay(d);return owner

class Probe:
    def __init__(self):
        if os.getuid()==0 or Path('/var/run/docker.sock').exists():raise RuntimeError('Unsafe execution privileges')
        self.mode=os.environ['DESERT_RENDER_MODE'];assert self.mode in MODES
        self.out=Path('/evidence')/self.mode;self.out.mkdir(exist_ok=True)
        self.ps=[];self.test={};self.shots=[];self.accessible=[]
        self.result={'mode':self.mode,'target':'Fedora45-XFCE-X11','full_parity':False,'tests':self.test,'screenshots':self.shots,
          'environment':'networkless unprivileged Fedora container/Xvfb, not hardware or login VM','config_adjustments':[],
          'unverified':['physical GPU','real audio/wifi/bluetooth','weather network','video login/PAM/SELinux','all Qt/Electron global menus','production redistribution rights']}
    def spawn(self,args,name,env=None):
        with (self.out/(name+'.log')).open('w') as f:p=subprocess.Popen(args,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env=env)
        self.ps.append(p);return p
    def run(self,args,**kw):return subprocess.run(args,capture_output=True,text=True,timeout=kw.pop('timeout',12),**kw)
    def check(self,name,passed,detail=None):
        self.test[name]={'passed':bool(passed),'execution':'current'}
        if detail is not None:self.test[name]['detail']=detail
    def widgets(self):
        from gi.repository import Atspi,GLib
        # Process registry events between synchronous tests: newly started apps must not
        # disappear behind libatspi's cached desktop-child list. Never fake widget names.
        context=GLib.MainContext.default()
        for _ in range(150):
            if not context.pending():break
            context.iteration(False)
        desktop=Atspi.get_desktop(0);desktop.clear_cache()
        todo=[desktop];items=[];deadline=time.monotonic()+8
        while todo and len(items)<2500 and time.monotonic()<deadline:
            obj=todo.pop()
            try:
                if obj is not desktop:obj.clear_cache()
                role=obj.get_role_name();name=obj.get_name() or ''
                try:
                    rect=obj.get_component_iface().get_extents(Atspi.CoordType.SCREEN);box=[rect.x,rect.y,rect.width,rect.height]
                except Exception:box=[]
                items.append((obj,role,name,box))
                todo.extend(obj.get_child_at_index(i) for i in range(min(obj.get_child_count(),100)))
            except Exception:pass
        return items
    def names(self):return [x[2] for x in self.widgets()]
    def click(self,x,y):
        self.run(['xdotool','mousemove',str(int(x)),str(int(y)),'click','1']);time.sleep(1.5)
    def key(self,text):self.run(['xdotool','key',text]);time.sleep(.4)
    def click_named(self,name,roles=('button','push button','toggle button','menu item')):
        for obj,role,n,box in self.widgets():
            if n==name and role in roles and len(box)==4 and box[2]>0 and box[3]>0 and box[0]>=0:
                self.result.setdefault('named_clicks',[]).append({'name':name,'found':True,'role':role,'box':box})
                self.click(box[0]+box[2]/2,box[1]+box[3]/2);return True
        self.result.setdefault('named_clicks',[]).append({'name':name,'found':False})
        return False
    def activate_named(self,name):
        for obj,role,n,box in self.widgets():
            if n==name and role in ['button','push button'] and len(box)==4 and box[0]>=0 and box[2]>0:
                try:
                    activated=obj.get_action_iface().do_action(0)
                    self.result.setdefault('accessible_actions',[]).append({'name':name,'activated':bool(activated)})
                    time.sleep(1.5)
                    if activated:return True
                except Exception:pass
                self.click(box[0]+box[2]/2,box[1]+box[3]/2);return True
        return False
    def shot(self,name,description,box=None):
        from gi.repository import Gdk
        from PIL import Image,ImageFilter,ImageStat
        root=Gdk.get_default_root_window();pix=Gdk.pixbuf_get_from_window(root,0,0,1920,1080)
        pix.savev(str(self.out/(name+'.png')),'png',[],[])
        im=Image.open(self.out/(name+'.png')).convert('RGB')
        acquisition={'source':'actual-X11-root-window','image_reconstruction':False,'reference_substitution':False}
        mean=ImageStat.Stat(im.crop((100,100,1820,980))).mean
        if sum(mean)<12 and self.mode=='picom-glx':
            from x11_capture_diagnostics import read_compositor_overlay
            acquisition['root_window_black']=True
            try:
                pixels,overlay_info=read_compositor_overlay(1920,1080)
                pixels.savev(str(self.out/(name+'.png')),'png',[],[])
                im=Image.open(self.out/(name+'.png')).convert('RGB')
                mean=ImageStat.Stat(im.crop((100,100,1820,980))).mean
                acquisition.update(overlay_info)
            except Exception as e:acquisition['overlay_capture_error']=type(e).__name__+': '+str(e)
        (self.out/(name+'-capture-source.json')).write_text(json.dumps(acquisition,indent=2))
        if sum(mean)<12:raise RuntimeError('Black capture rejected; actual root and compositor overlay diagnostics recorded')
        row={'file':name+'.png','description':description,'resolution':[1920,1080],'mode':self.mode,'acquisition':acquisition}
        if box:
            crop=im.crop(box).convert('L');edge=crop.filter(ImageFilter.FIND_EDGES)
            hist=edge.histogram();row['foreground_edge_pixels']=sum(hist[100:])
        self.shots.append(row);return row
    def setup(self):
        if hasattr(os,'sched_getaffinity'):os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
        os.environ.update(DISPLAY=':99',XDG_SESSION_TYPE='x11',XDG_CURRENT_DESKTOP='XFCE',GDK_BACKEND='x11',
          LIBGL_ALWAYS_SOFTWARE='1',GDK_GL='disable',GSK_RENDERER='cairo',RAYON_NUM_THREADS='2',
          ASYNC_GLOBAL_EXECUTOR_THREADS='2',TOKIO_WORKER_THREADS='2',LP_NUM_THREADS='2',OMP_NUM_THREADS='2',
          NO_AT_BRIDGE='0',GTK_MODULES='gail:atk-bridge',UBUNTU_MENUPROXY='1')
        if os.environ.get('DESERT_TEST_FOCUS') in ['repository-exporter-actions-only','repository-python-actions-only','repository-settings-actions-only','repository-packaged-launchers-only']:
            module=Path('/usr/lib64/gtk-3.0/modules/libunity-gtk-module.so')
            self.check('repository_gtk_exporter_module_present',module.exists())
            if module.exists():os.environ['GTK_MODULES']+=':unity-gtk-module'
        else:
            module=Path('/usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so')
            self.check('original_gtk_exporter_module_present',module.exists())
            schema='org.appmenu.gtk-module' in self.run(['gsettings','list-schemas']).stdout.splitlines()
            self.check('original_gtk_exporter_schema_present',schema)
            if module.exists() and schema:os.environ['GTK_MODULES']+=':appmenu-gtk-module'
        home=Path.home();shutil.copytree('/opt/desert-compat/profile',home,dirs_exist_ok=True,symlinks=True)
        for name in ['Desktop','Documents','Downloads','Music','Pictures','Videos']:(home/name).mkdir(exist_ok=True)
        panel=home/'.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml';tree=ET.parse(panel);root=tree.getroot()
        for key in ['locked','unlocked']:root.attrib.pop(key,None)
        plugins=root.findall('./property[@name="plugins"]/property');missing=[];ids={}
        for e in plugins:
            ident=e.get('value','');ids[e.get('name','').replace('plugin-','')]=ident
            if ident and not Path('/usr/share/xfce4/panel/plugins',ident+'.desktop').exists():missing.append(ident)
        for group in root.findall('.//property[@name="plugin-ids"]'):
            for e in list(group):
                if ids.get(e.get('value')) in missing:group.remove(e)
        self.result['missing_panel_plugins']=missing
        for e in root.findall('.//property[@name="autohide-behavior"]'):e.set('value','0')
        for e in root.findall('./property[@name="panels"]/property[@name="panel-1"]/property[@name="position"]'):e.set('value','p=6;x=960;y=14')
        tree.write(panel,encoding='UTF-8',xml_declaration=True)
        self.result['config_adjustments']+=['Reveal panels for evidence; top panel centered for Xvfb','GDK_GL disabled; native Fedora GTK software drawing requested']
        self.run(['fc-cache','-f'],timeout=40)
        self.result['os_release']=Path('/etc/os-release').read_text()
        self.result['native_desktop_packages']=self.run(['rpm','-q','fedora-release','xfce4-panel','xfwm4','thunar']).stdout
        fbdir=home/'xvfb-framebuffer';fbdir.mkdir(exist_ok=True)
        self.spawn(['Xvfb',':99','-screen','0','1920x1080x24','-nolisten','tcp','+extension','GLX','-fbdir',str(fbdir)],'xvfb')
        for _ in range(70):
            if self.run(['xdpyinfo']).returncode==0:break
            time.sleep(.1)
        self.run(['dbus-update-activation-environment','DISPLAY','XDG_CURRENT_DESKTOP','XDG_SESSION_TYPE','GTK_MODULES','UBUNTU_MENUPROXY','GDK_GL','GSK_RENDERER'])
        # CLI is selected at initial WM launch, not an ineffective xfconf toggle over --compositor=off.
        wm_file=home/'.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml'
        if wm_file.exists():
            wt=ET.parse(wm_file)
            for prop in wt.getroot().findall('.//property[@name="use_compositing"]'):prop.set('value','true' if self.mode=='xfwm' else 'false')
            wt.write(wm_file,encoding='UTF-8',xml_declaration=True)
        self.spawn(['xfsettingsd','--no-daemon'],'xfsettingsd')
        self.wm=self.spawn(['xfwm4','--compositor='+('on' if self.mode=='xfwm' else 'off')],'xfwm')
        time.sleep(2)
        self.compositor=None
        if self.mode!='xfwm':
            text=Path('/opt/desert-compat/original-picom.conf').read_text()
            text=text.replace('vsync = true;','vsync = false;').replace('use-damage = true;','use-damage = false;').replace('glx-no-rebind-pixmap = true;','glx-no-rebind-pixmap = false;')
            if self.mode=='picom-xrender':
                text=text.replace('backend = "glx";','backend = "xrender";').replace('method = "dual_kawase";','method = "kernel";')
                self.result['config_adjustments'].append('Original picom ELF uses XRender/kernel diagnostic backend, not original dual-Kawase parity')
            else:self.result['config_adjustments'].append('Original picom GLX: vsync/use-damage/glx-no-rebind-pixmap disabled for Xvfb')
            conf=home/'picom-evaluation.conf';conf.write_text(text)
            if self.mode=='picom-glx':
                for tag,args in [('glxinfo',['glxinfo','-B']),('picom-version',['/usr/local/bin/picom','--version']),('picom-diagnostics',['/usr/local/bin/picom','--config',str(conf),'--diagnostics'])]:
                    q=self.run(args,timeout=15);(self.out/(tag+'.txt')).write_text(q.stdout+q.stderr)
                (self.out/'actual-tested-picom.conf').write_text(text)
            self.compositor=self.spawn(['/usr/local/bin/picom','--config',str(conf)],'picom',env={**os.environ,'LIBGL_DEBUG':'verbose','MESA_DEBUG':'context'})
            time.sleep(3)
        owner=compositor_owner();self.check('compositor_selection_owned',owner!=0)
        self.check('requested_compositor_alive',self.wm.poll() is None if self.mode=='xfwm' else self.compositor.poll() is None)
        self.spawn(['pipewire'],'pipewire');time.sleep(.8)
        self.spawn(['wireplumber'],'wireplumber');self.spawn(['pipewire-pulse'],'pipewire-pulse');time.sleep(1)
        self.audio=self.run(['pactl','load-module','module-null-sink','sink_name=desert_eval','sink_properties=device.description=DesertEval'])
        self.check('isolated_virtual_audio_sink_available',self.audio.returncode==0)
        self.spawn(['xfdesktop'],'xfdesktop')
        if os.environ.get('DESERT_TEST_FOCUS')=='repository-packaged-launchers-only':
            identity=self.run(['/usr/bin/desert-application-identity','--apply','--output',str(self.out/'application-identity-plan.json')],timeout=90)
            self.check('automatic_application_identity_plan_applied',identity.returncode==0,detail=identity.stderr)
        panel_env=None
        if os.environ.get('DESERT_TEST_FOCUS') in ['repository-exporter-actions-only','repository-python-actions-only','repository-settings-actions-only','repository-packaged-launchers-only']:
            # The panel CONSUMES exported menus. Do not load the application
            # exporter into the panel/wrappers themselves: shell menu settings
            # can otherwise hide/export the original global-menu GtkMenuBar.
            panel_env={**os.environ,'GTK_MODULES':'gail:atk-bridge'}
            self.result['config_adjustments'].append('Unity exporter scoped to applications, excluded from original panel/menu-consumer wrappers; no plugin ELF replacement')
        self.panel=self.spawn(['xfce4-panel','--disable-wm-check'],'panel',env=panel_env);time.sleep(7)
        props=self.run(['xfconf-query','-c','xfce4-desktop','-l']).stdout.splitlines()
        paths={p for p in props if p.endswith('/last-image')}
        monitors=self.run(['xrandr','--query']).stdout
        for m in re.findall(r'^([A-Za-z0-9_-]+) connected',monitors,re.M):
            paths.update(f'/backdrop/screen0/monitor{m}/workspace{w}/last-image' for w in range(4))
        for p in sorted(paths):
            for key,value,typ in [(p,'/usr/share/backgrounds/DESERT-v1.jpg','string'),(p.rsplit('/',1)[0]+'/image-style','3','int')]:
                args=['xfconf-query','-c','xfce4-desktop','-p',key,'-s',value]
                if key not in props:args+=['-n','-t',typ]
                self.run(args)
        self.run(['xfdesktop','--reload']);time.sleep(3)
        import gi
        gi.require_version('Gdk','3.0');gi.require_version('Atspi','2.0')
        from gi.repository import Gdk,Atspi
        Gdk.init([]);Atspi.init();Atspi.set_timeout(500,500)
        expected=json.loads(Path('/opt/desert-compat/original-hashes.json').read_text())
        self.check('six_original_plugin_hashes_preserved',all(sha(Path('/usr/lib64/xfce4/panel/plugins')/('lib'+row['module']+'.so'))==row['sha256'] for row in expected))
        mappings=''
        for p in Path('/proc').glob('[0-9]*/maps'):
            try:mappings+=p.read_text()
            except OSError:pass
        self.check('six_original_plugins_loaded_together',all(('lib'+module+'.so') in mappings for module in PLUGINS.values()))
        helpers=json.loads(Path('/opt/desert-compat/helper-manifest.json').read_text())
        self.check('original_helper_hashes_preserved',all(sha(Path(row.get('runtime_binary','/usr/local/bin/'+row['name'])))==row['sha256'] for row in helpers))
        import gi
        gi.require_version('Gtk','3.0')
        from gi.repository import Gtk
        pins=home/'.config/xfce4/panel/docklike-19.rc';pin_checks=[]
        if pins.exists():
            cfg=configparser.ConfigParser();cfg.read(pins)
            for pin in cfg.get('user','pinned',fallback='').split(';'):
                if not pin:continue
                from gi.repository import Gio
                app=Gio.DesktopAppInfo.new(pin if pin.endswith('.desktop') else pin+'.desktop')
                desktop=Path(app.get_filename()) if app else Path('/missing-application-identity')
                ok=desktop.is_file();icon=''
                if ok:
                    d=configparser.ConfigParser(interpolation=None,strict=False);d.read(desktop)
                    icon=d.get('Desktop Entry','Icon',fallback='')
                    ok=bool(icon) and (Path(icon).is_file() if icon.startswith('/') else Gtk.IconTheme.get_default().has_icon(icon))
                pin_checks.append({'pin':pin,'entry_and_icon_resolve':bool(ok),'icon':icon})
        self.result['dock_pin_checks']=pin_checks
        self.check('all_original_dock_pins_have_native_entry_and_original_icon',bool(pin_checks) and all(p['entry_and_icon_resolve'] for p in pin_checks))
        if self.mode=='picom-glx':
            # The isolated matrix showed GLX can render after the desktop root pixmap
            # exists. Retry SAME configuration/ELF after initialization, no effect removal.
            conf=home/'picom-evaluation.conf';unchanged=sha(conf);initial_pid=self.compositor.pid
            os.killpg(initial_pid,signal.SIGTERM);self.compositor.wait(timeout=8)
            self.compositor=self.spawn(['/usr/local/bin/picom','--config',str(conf)],'picom-after-desktop',env={**os.environ,'LIBGL_DEBUG':'verbose','MESA_DEBUG':'context'});time.sleep(3)
            if sha(conf)!=unchanged:raise RuntimeError('GLX startup retry modified configuration')
            self.result['glx_startup_order_recovery']={'reason':'Initialize desktop root pixmap before final GLX compositor launch','initial_pid':initial_pid,'final_pid':self.compositor.pid,'configuration_sha256':unchanged,'configuration_changed_for_retry':False,'original_effects_removed_for_retry':False}
            self.result['config_adjustments'].append('Original GLX compositor relaunched AFTER desktop/wallpaper initialization with identical tested config; no XRender replacement or removal of GLX blur/corners/animation')
            self.check('compositor_selection_owned',compositor_owner()!=0)
            self.check('requested_compositor_alive',self.compositor.poll() is None)
        self.shot('01-desktop','Original desktop with documented per-mode compositor configuration')
    def calendar_and_calculator(self):
        cal=self.spawn(['/usr/local/bin/desert-calendar'],'calendar');time.sleep(2)
        names=self.names();(self.out/'calendar-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in self.widgets()],indent=2));self.check('original_calendar_visible',any('DESERT Calendar' in x for x in names))
        self.shot('06-calendar','Original calendar, not replacement software')
        # Original custom calendar exposes GtkButtons for year navigation.
        year=time.localtime().tm_year
        clicked=self.click_named('>')
        self.check('calendar_next_year',clicked and str(year+1) in self.names())
        if clicked:self.click_named('<')
        # Click the first January date using actual original calendar window geometry.
        windows=self.run(['xdotool','search','--onlyvisible','--pid',str(cal.pid)]).stdout.splitlines()
        event_open=False
        if windows:
            geo=self.run(['xdotool','getwindowgeometry','--shell',windows[0]]).stdout
            g={k:int(v) for k,v in re.findall(r'^(X|Y|WIDTH|HEIGHT)=(\d+)$',geo,re.M)}
            if all(k in g for k in ['X','Y','WIDTH','HEIGHT']):
                self.click(g['X']+g['WIDTH']*.13,g['Y']+g['HEIGHT']*.2)
                event_open=any('Event for ' in n for n in self.names())
        self.check('calendar_event_dialog_open',event_open)
        saved_ok=False
        if event_open:
            (self.out/'calendar-event-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in self.widgets()],indent=2))
            event_widgets=self.widgets()
            event_label=next((b for _,role,name,b in event_widgets if role=='label' and name=='Event Name:' and b and b[0]>=0),None)
            candidates=[x for x in event_widgets if x[1] in ('text','entry') and x[3] and x[3][2]>40 and event_label and x[3][0]==event_label[0] and x[3][1]>=event_label[1]+event_label[3]]
            entry=min(candidates,key=lambda x:x[3][1],default=None)
            if entry:
                obj,_,_,b=entry;self.click(b[0]+b[2]/2,b[1]+b[3]/2)
                self.run(['xdotool','type','--clearmodifiers','RAPort isolated original calendar test'])
                saved=self.click_named('Close')  # Original dialog saves on Close; it has no Save button.
                path=Path.home()/'.desert-calendar/events.json'
                saved_ok=saved and path.exists() and 'RAPort isolated original calendar test' in path.read_text()
                if path.exists():(self.out/'calendar-events-after-test.json').write_bytes(path.read_bytes())
            self.key('Escape')
        self.check('calendar_event_saved_to_original_store',saved_ok)
        self.result['calendar_action_state']={'year_click_found':clicked,'event_dialog_open':event_open,'store_marker_verified':saved_ok}
        if cal.poll() is None:os.killpg(cal.pid,signal.SIGTERM)
        calc=self.spawn(['/usr/local/bin/desert-calculator'],'calculator');time.sleep(2)
        pressed=[self.click_named(n) for n in ['2','+','3','=']]
        names=self.names()
        self.result['calculator_buttons_found']=dict(zip(['2','+','3','='],pressed))
        self.check('calculator_2_plus_3_equals_5',all(pressed) and calculator_display_is(self.widgets(),'5'))
        (self.out/'calculator-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in self.widgets()],indent=2))
        self.shot('07-calculator','Original calculator after real 2 + 3 action test; result checked separately')
        if calc.poll() is None:os.killpg(calc.pid,signal.SIGTERM)
    def test_apps(self):
        self.click(26,14);r=self.shot('02-menu','Original system menu',box=(0,28,250,390));self.check('system_menu_foreground_rendered',r['foreground_edge_pixels']>300);self.key('Escape')
        self.click(1892,14);r=self.shot('03-control-center','Original control center',box=(1620,32,1915,365));self.check('control_center_foreground_rendered',r['foreground_edge_pixels']>350)
        sliders=[x for x in self.widgets() if x[1]=='slider' and x[3] and x[3][0]>1600 and 70<x[3][1]<300]
        sliders.sort(key=lambda x:x[3][1])
        if sliders and self.audio.returncode==0:
            before=self.run(['pactl','get-sink-volume','@DEFAULT_SINK@']).stdout
            _,_,_,box=sliders[-1];self.click(box[0]+box[2]*.27,box[1]+box[3]/2)
            after=self.run(['pactl','get-sink-volume','@DEFAULT_SINK@']).stdout
            self.check('original_control_center_changes_virtual_sink_volume',before!=after and bool(re.search(r'\d+%',after)))
        else:self.check('original_control_center_changes_virtual_sink_volume',False,'No usable original slider or virtual sink')
        self.key('Escape')
        self.click(1760,1050);self.shot('04-date-popup','Original datetime popup');self.check('date_popup_accessible',any('Monday' in n or 'Tuesday' in n or 'December' in n for n in self.names()));self.key('Escape')
        self.click(1872,1050);r=self.shot('05-app-launcher','Original application launcher',box=(40,70,1880,900));self.check('app_launcher_foreground_rendered',r['foreground_edge_pixels']>2000)
        self.run(['xdotool','type','--clearmodifiers','Calculator']);time.sleep(1)
        self.check('app_launcher_search_matches_original_calculator',any('Calculator' in n for n in self.names()))
        self.key('Escape')
        self.calendar_and_calculator()
        thunar=self.spawn(['thunar',str(Path.home())],'thunar');time.sleep(3)
        wins=self.run(['xdotool','search','--onlyvisible','--class','Thunar']).stdout.splitlines()
        if wins:self.run(['wmctrl','-i','-r',wins[0],'-e','0,390,170,1050,700'])
        time.sleep(2);r=self.shot('08-thunar','Native Fedora Thunar with original theme after resize',box=(400,205,1400,820));self.check('thunar_foreground_rendered',r['foreground_edge_pixels']>600)
        # Query real X11 GTK menu export properties and the original plugin registrar.
        if wins:
            p=self.run(['xprop','-id',wins[0],'_GTK_UNIQUE_BUS_NAME','_GTK_MENUBAR_OBJECT_PATH','_GTK_APP_MENU_OBJECT_PATH'])
            (self.out/'gtk-menu-export.txt').write_text(p.stdout+p.stderr)
            self.check('gtk_menu_exported',bool(re.search(r'_GTK_MENUBAR_OBJECT_PATH.*=\s*"/',p.stdout)))
        registrar=self.run(['gdbus','call','--session','--dest','com.canonical.AppMenu.Registrar','--object-path','/com/canonical/AppMenu/Registrar','--method','com.canonical.AppMenu.Registrar.GetMenus'])
        (self.out/'registrar.txt').write_text(registrar.stdout+registrar.stderr)
        self.check('original_global_menu_registrar_reachable',registrar.returncode==0)
        top_names=[name for _,role,name,b in self.widgets() if b and 0<=b[1]<35]
        self.check('original_global_menu_file_item_visible',any(n in ['File','_File'] for n in top_names))
        self.global_menu_action()
        settings=self.spawn(['/usr/local/bin/desert-settings'],'original-settings',env={**os.environ,'DESERT_SETTINGS_DIAGNOSTICS':'1','GST_DEBUG':'3','GST_DEBUG_FILE':str(self.out/'settings-gstreamer.log'),'GST_GL_WINDOW':'x11','GST_GL_PLATFORM':'glx','GST_GL_API':'opengl'});time.sleep(5)
        wins=self.run(['xdotool','search','--onlyvisible','--pid',str(settings.pid)]).stdout.splitlines()
        self.result['original_settings_exit_code']=settings.poll()
        self.check('original_settings_window_visible',settings.poll() is None and bool(wins))
        try:settings_maps=Path('/proc')/str(settings.pid)/'maps';maps=settings_maps.read_text()
        except OSError:maps=''
        self.result['settings_python_library_maps']=[line for line in maps.splitlines() if 'libpython' in line]
        self.check('original_settings_uses_fedora_built_python',settings.poll() is None and '/opt/desert-native-python-abi-probe/lib/libpython3.14.so.1.0' in maps)
        prefix='/opt/desert-native-python-abi-probe'
        probe_env={**os.environ,'PYTHONHOME':prefix,'LD_LIBRARY_PATH':prefix+'/lib','PYTHONPATH':prefix+'/lib/python3.14/site-packages:'+prefix+'/lib64/python3.14/site-packages'}
        config=self.run([prefix+'/bin/python3.14','-c','import json,sysconfig;print(json.dumps({k:sysconfig.get_config_var(k) for k in ["CONFIG_ARGS","Py_DEBUG","Py_GIL_DISABLED","WITH_PYMALLOC","WITH_MIMALLOC"]}))'],env=probe_env)
        self.result['native_python_config']=config.stdout
        self.result['native_python_314_version']=self.run([prefix+'/bin/python3.14','-VV'],env=probe_env).stdout
        for f in ['helper-manifest.json','python-abi-reference.json','native-desktop-aliases.json','native-python-abi-report.json']:
            path=Path('/opt/desert-compat')/f
            if path.exists():(self.out/f).write_bytes(path.read_bytes())
        native=Path('/usr/lib64/libpython3.14.so.1.0')
        if native.exists():
            text=self.run(['readelf','-W','--dyn-syms',str(native)]).stdout
            self.result['native_python_runtime_symbol']=[line.strip() for line in text.splitlines() if re.search(r'\b_PyRuntime\b',line)]
        (self.out/'settings-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in self.widgets()],indent=2))
        if wins:
            self.shot('09-original-settings','Original settings helper; no RAPort replacement')
            self.settings_actions(settings)
        if settings.poll() is None:os.killpg(settings.pid,signal.SIGTERM)
        self.desktop_actions()
        self.result['accessible_snapshot']=[{'role':role,'name':name[:120],'box':box} for _,role,name,box in self.widgets()]
    def settings_actions(self,process):
        pages={'Home':'Device Information','Wallpapers':'Desktop Wallpapers',
               'Themes':'Theme Selection','Display':'Resolution:','Fonts':'Font Settings','Sound':'Sound Settings',
               'Hot Corners':'Additional Settings','Panel':'Panel Settings','Tweaks':'System Tweaks'}
        self.result['settings_pages']={}
        for page,expected in pages.items():
            clicked=self.activate_named(page);widgets=self.widgets()
            labels={n for _,role,n,b in widgets if role=='label' and len(b)==4 and b[0]>=0 and b[1]>=0 and b[2]>0 and b[3]>0}
            passed=clicked and expected in labels
            key='original_settings_page_'+page.lower().replace(' ','_')
            self.check(key,passed);self.result['settings_pages'][page]={'clicked':clicked,'expected_label':expected,'label_visible':expected in labels,'process_exit_code':process.poll()}
            (self.out/('settings-page-'+page.lower().replace(' ','-')+'.json')).write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in widgets],indent=2))
        self.activate_named('Panel')
        property='/panels/panel-1/size'
        def read_size():
            r=self.run(['xfconf-query','-c','xfce4-panel','-p',property]);return r.stdout.strip()
        before=read_size();changed=False;restored=False;state={'before':before}
        try:
            spins=[x for x in self.widgets() if x[1]=='spin button' and len(x[3])==4 and x[3][0]>800 and x[3][1]>250 and x[3][2]>0]
            spins.sort(key=lambda x:(x[3][1],x[3][0]));state['visible_spin_buttons']=len(spins)
            if before.isdigit() and spins:
                target=str(int(before)+1);obj=spins[0][0];value=obj.get_value_iface()
                state['ui_value_interface_accepted']=bool(value.set_current_value(float(target)));time.sleep(2)
                after=read_size();state['requested']=target;state['after']=after;changed=after==target and after!=before
                state['ui_restore_interface_accepted']=bool(value.set_current_value(float(before)));time.sleep(2)
                state['after_ui_restore']=read_size();restored=state['after_ui_restore']==before
            if process.poll() is None and self.test.get('original_settings_page_panel',{}).get('passed'):
                self.shot('10-original-settings-panel','Original Settings Panel page after real UI height-change/restore attempt')
        except Exception as e:state['error']=type(e).__name__+': '+str(e)
        finally:
            if read_size()!=before and before.isdigit():
                self.run(['xfconf-query','-c','xfce4-panel','-p',property,'-s',before]);state['cleanup_used_direct_restore']=True
            state['process_exit_code_after_actions']=process.poll()
            self.result['settings_panel_action']=state
            self.check('original_settings_panel_height_changes_real_xfconf',changed)
            self.check('original_settings_panel_height_restores_through_ui',changed and restored)
        video_clicked=self.activate_named('Video Wallpapers');time.sleep(1)
        video_widgets=self.widgets()
        visible=any(role=='label' and n=='Video Wallpapers' and len(b)==4 and b[0]>=800 and b[2]>0 for _,role,n,b in video_widgets)
        self.result['settings_pages']['Video Wallpapers']={'clicked':video_clicked,'expected_label':'Video Wallpapers','label_visible':visible,'process_exit_code':process.poll()}
        self.check('original_settings_page_video_wallpapers',video_clicked and visible and process.poll() is None)
        (self.out/'settings-page-video-wallpapers.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in video_widgets],indent=2))
    def thunar_window_ids(self):
        return {line.split()[0] for line in self.run(['wmctrl','-lx']).stdout.splitlines() if 'thunar' in line.lower()}
    def global_menu_action(self,keep_created=False,record=True):
        passed=False;state={};created=set()
        try:
            before=self.thunar_window_ids();state['before_windows']=sorted(before)
            item=next((x for x in self.widgets() if x[2].replace('_','')=='File' and len(x[3])==4 and 0<=x[3][1]<35 and x[3][0]>=0),None)
            if item:
                b=item[3];self.click(b[0]+b[2]/2,b[1]+b[3]/2)
                menu=self.widgets()
                (self.out/'global-menu-open-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in menu],indent=2))
                action=next((x for x in menu if x[2].replace('_','')=='New Window' and x[1] in ['menu item','menu','button'] and len(x[3])==4 and x[3][0]>=0 and 28<=x[3][1]<1080),None)
                state['new_window_item_found']=bool(action)
                if action:
                    b=action[3];self.click(b[0]+b[2]/2,b[1]+b[3]/2);time.sleep(1)
                    created=self.thunar_window_ids()-before
                    passed=bool(created)
            state['created_windows']=sorted(created)
        except Exception as e:state['error']=type(e).__name__+': '+str(e)
        finally:
            self.key('Escape')
            if not keep_created:
                for wid in created:self.run(['wmctrl','-i','-c',wid])
            if record:
                self.check('original_global_menu_creates_real_thunar_window',passed)
                self.result['global_menu_action']=state
        return created
    def desktop_actions(self):
        def launcher_open():
            widgets=self.widgets()
            names={n for _,_,n,b in widgets if len(b)==4 and b[0]>=0 and b[1]>=0 and b[2]>0}
            search=any(r in ['text','entry'] and len(b)==4 and 600<b[0]<1250 and 30<b[1]<200 and b[2]>100 for _,r,_,b in widgets)
            return 'DESERT Calculator' in names and 'DESERT Calendar' in names and search
        corner=None;corner_pass=False;corner_state={}
        try:
            self.key('Escape');self.run(['xdotool','mousemove','1919','1079']);time.sleep(.7)
            baseline=launcher_open();self.run(['xdotool','mousemove','960','540'])
            corner=self.spawn(['/usr/local/bin/desert-corners','--daemon'],'original-hotcorners');time.sleep(1)
            self.run(['xdotool','mousemove','1919','1079']);time.sleep(2)
            corner_config=Path.home()/'.config/desert-hotcorners/desert-hotcornersrc'
            if corner_config.exists():(self.out/'original-hotcorner-config.ini').write_bytes(corner_config.read_bytes())
            visible=launcher_open();corner_pass=not baseline and visible and corner.poll() is None
            corner_state={'popup_without_daemon':baseline,'popup_after_corner_motion':visible,'daemon_alive':corner.poll() is None}
            (self.out/'hotcorner-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in self.widgets()],indent=2))
            self.key('Escape');self.run(['xdotool','mousemove','960','540']);time.sleep(.5)
            menu_baseline=self.run(['xdotool','search','--onlyvisible','--class','desert-menu|Desert-menu']).stdout.splitlines()
            self.run(['xdotool','mousemove','0','0']);time.sleep(2)
            corner_state['cursor_at_top_left']=self.run(['xdotool','getmouselocation','--shell']).stdout
            corner_state['xrandr']=self.run(['xrandr','--query']).stdout
            overview=self.run(['xdotool','search','--onlyvisible','--class','skippy|Skippy']).stdout.splitlines()
            menu_windows=self.run(['xdotool','search','--onlyvisible','--class','desert-menu|Desert-menu']).stdout.splitlines()
            corner_state['top_left_menu_baseline_visible']=menu_baseline
            corner_state['top_left_menu_after_corner_visible']=menu_windows
            self.check('original_top_left_hotcorner_opens_original_system_menu',not menu_baseline and bool(menu_windows) and corner.poll() is None)
            self.key('Escape');self.run(['xdotool','mousemove','960','540']);time.sleep(.5)
            self.run(['xdotool','mousemove','1919','0']);time.sleep(2)
            overview=self.run(['xdotool','search','--onlyvisible','--class','skippy|Skippy']).stdout.splitlines()
            corner_state['top_right_overview_window_ids']=overview
            self.check('original_top_right_hotcorner_shows_original_overview',bool(overview) and corner.poll() is None)
            if overview:self.shot('11-original-overview','Original skippy-xd overview activated by original top-right hotcorner')
            self.key('Escape')
        except Exception as e:corner_state['error']=type(e).__name__+': '+str(e)
        finally:
            if corner and corner.poll() is None:os.killpg(corner.pid,signal.SIGINT)
            self.run(['xdotool','mousemove','960','540']);self.key('Escape')
            self.check('original_bottom_right_hotcorner_opens_original_launcher',corner_pass)
            self.result['hotcorner_action']=corner_state
        daemon=None;added=False;trimmed=False;state={};extra_windows=set();fixture_windows=set()
        original_count=len(self.run(['wmctrl','-d']).stdout.splitlines())
        try:
            self.run(['wmctrl','-n','2']);self.run(['wmctrl','-s','0']);time.sleep(.5)
            daemon_env=dict(os.environ)
            args=['/usr/local/bin/desert-dynamic-workspaces','--debug','--no-notify']
            daemon=self.spawn(['strace','-f','-e','trace=process','-s','256','-o',str(self.out/'workspace-exec.trace'),*args],'original-dynamic-workspaces',env=daemon_env);time.sleep(1)
            if daemon.poll() is not None:
                state['strace_unavailable_exit_code']=daemon.poll();daemon=self.spawn(args,'original-dynamic-workspaces-untraced',env=daemon_env);time.sleep(1)
            state['wmctrl_resolution_in_daemon_env']=self.run(['which','wmctrl'],env=daemon_env).stdout
            wins=sorted(self.thunar_window_ids())
            if len(wins)<2:
                if wins:self.run(['wmctrl','-i','-a',wins[0]])
                time.sleep(.7);fixture_windows=self.global_menu_action(keep_created=True,record=False);time.sleep(1)
                wins=sorted(self.thunar_window_ids())
            for wid in wins:self.run(['wmctrl','-i','-r',wid,'-t','0'])
            time.sleep(1)
            state['fixture_windows']=wins
            state['fixture_actual_desktops']=self.run(['wmctrl','-lx']).stdout
            state['workspace_zero_anchor_window']=wins[0] if wins else None
            before=len(self.run(['wmctrl','-d']).stdout.splitlines())
            state['before_count']=before
            if before and len(wins)>=2:
                wins=[wins[-1]] # Leave a real normal window on workspace0; authentic daemon compacts empty middle workspaces.
                state['window_id']=wins[0]
                move=self.run(['wmctrl','-i','-r',wins[0],'-t',str(before-1)]);time.sleep(1)
                state['move_exit_code']=move.returncode
                state['windows_after_move']=self.run(['wmctrl','-lx']).stdout
                self.run(['wmctrl','-s',str(before-1)]);time.sleep(3)
                after=len(self.run(['wmctrl','-d']).stdout.splitlines());added=after>before and daemon.poll() is None
                state['after_last_workspace_occupied']=after
                state['desktops_after_switch']=self.run(['wmctrl','-d']).stdout
                if not added:
                    existing=self.thunar_window_ids()
                    self.run(['wmctrl','-i','-a',wins[0]]);time.sleep(1)
                    extra_windows=self.global_menu_action(keep_created=True,record=False);time.sleep(2)
                    after=len(self.run(['wmctrl','-d']).stdout.splitlines())
                    state['new_window_trigger']={'created_windows':sorted(extra_windows),'workspace_count':after}
                    added=bool(extra_windows) and after>before and daemon.poll() is None
                for wid in extra_windows:self.run(['wmctrl','-i','-c',wid])
                time.sleep(1)
                self.run(['wmctrl','-i','-r',wins[0],'-t','0']);time.sleep(1)
                self.run(['wmctrl','-s','0']);time.sleep(3)
                final=len(self.run(['wmctrl','-d']).stdout.splitlines());trimmed=added and final<after and final>=1
                state['after_window_moved_back']=final
        except Exception as e:state['error']=type(e).__name__+': '+str(e)
        finally:
            for wid in extra_windows|fixture_windows:self.run(['wmctrl','-i','-c',wid])
            if daemon and daemon.poll() is None:os.killpg(daemon.pid,signal.SIGINT)
            self.run(['wmctrl','-s','0'])
            if original_count:self.run(['wmctrl','-n',str(original_count)])
            self.check('original_dynamic_workspaces_adds_empty_workspace',added)
            self.check('original_dynamic_workspaces_removes_unused_trailing_workspace',trimmed)
            self.result['dynamic_workspace_action']=state
    def video_test(self):
        video=Path('/usr/share/desert-port-test/reference-video.mp4')
        if not video.exists():self.check('original_video_wallpaper_playback',False,'No bounded original sample');return
        self.run(['wmctrl','-k','on']);time.sleep(.5)
        path=Path.home()/'mpv-test.sock'
        player=self.spawn(['/usr/local/bin/xwinwrap','-g','1920x1080','-ov','-ni','-nf','-fdt','--','mpv','--no-config','--no-audio','--loop=inf','--hwdec=no','--vo=x11','--input-ipc-server='+str(path),'-wid','WID',str(video)],'original-video')
        for _ in range(30):
            if path.exists() or player.poll() is not None:break
            time.sleep(.2)
        def position():
            if not path.exists():return None
            with socket.socket(socket.AF_UNIX) as conn:
                conn.settimeout(3);conn.connect(str(path));conn.sendall(b'{"command":["get_property","time-pos"],"request_id":1}\n')
                stream=conn.makefile('rb')
                for _ in range(20):
                    row=json.loads(stream.readline())
                    if row.get('request_id')==1:return row.get('data')
        try:
            first=None
            for _ in range(20):
                first=position()
                if isinstance(first,(int,float)):break
                time.sleep(.2)
            time.sleep(1.3);second=position()
            self.result['video_playback_positions']={'first':first,'second':second}
            self.check('original_video_wallpaper_playback',isinstance(first,(int,float)) and isinstance(second,(int,float)) and first!=second and player.poll() is None)
        except Exception as e:self.check('original_video_wallpaper_playback',False,type(e).__name__)
        if player.poll() is None:os.killpg(player.pid,signal.SIGTERM)
        self.run(['wmctrl','-k','off'])
    def isolate_black_glx(self):
        # Diagnostic matrix only. Never turns failed original-config checks green.
        original=(Path.home()/'picom-evaluation.conf').read_text()
        trials=[('no-compositor',None),('original-unchanged-restart',original),('minimal-glx','backend = "glx"; vsync = false; use-damage = false; shadow = false; fading = false;'),('original-with-stencil',original.replace('glx-no-stencil = true;','glx-no-stencil = false;')),('original-no-frame-pacing',original+'\nno-frame-pacing = true;\n')]
        records=[]
        for label,config in trials:
            if self.compositor is not None and self.compositor.poll() is None:
                os.killpg(self.compositor.pid,signal.SIGTERM);self.compositor.wait(timeout=8)
            self.compositor=None;time.sleep(1)
            if config is not None:
                conf=Path.home()/('glx-isolation-'+label+'.conf');conf.write_text(config)
                (self.out/conf.name).write_text(config)
                self.compositor=self.spawn(['/usr/local/bin/picom','--config',str(conf)],'isolation-'+label,env={**os.environ,'LIBGL_DEBUG':'verbose','MESA_DEBUG':'context'});time.sleep(3)
            item={'trial':label,'diagnostic_only':True,'original_config_parity_claim':False,'compositor_exit_code':self.compositor.poll() if self.compositor else None}
            try:
                capture=self.shot('glx-diagnostic-'+label,'DIAGNOSTIC ONLY: '+label+'; not accepted original effects or functional parity')
                item['nonblack_capture_obtained']=True;item['capture']=capture
            except Exception as e:item.update(nonblack_capture_obtained=False,error=type(e).__name__+': '+str(e))
            records.append(item)
            (self.out/'glx-isolation-matrix.json').write_text(json.dumps(records,indent=2))
        self.result['glx_isolation_diagnostic_only']=records
    def failed_only_settings_video(self):
        helpers=json.loads(Path('/opt/desert-compat/helper-manifest.json').read_text())
        retain_validated_passes(self.result,Path(__file__).with_name('validated-baseline.json'),helpers)
        self.result['execution_mode']='failed-only; prior passes retained with source run, not re-executed'
        movie=Path('/usr/share/desert-lightdm/themes/desert/img/video/movie.mp4')
        valid=movie.is_file() and movie.stat().st_size==6141570 and sha(movie)=='f3c676c8f486c1bc67f2c24ea5518fdf330db2d016b8a19adadac150d724905a'
        self.result['original_default_movie_hash_verified']=valid
        codecs=self.run(['rpm','-q','openh264','gstreamer1-plugin-openh264','gstreamer1-plugins-bad-free'])
        (self.out/'native-h264-packages.txt').write_text(codecs.stdout+codecs.stderr)
        decode=self.run(['gst-launch-1.0','-q','filesrc','location='+str(movie),'!','decodebin','!','video/x-raw','!','fakesink','sync=false'],timeout=90)
        (self.out/'exact-original-movie-native-decode.log').write_text(decode.stdout+decode.stderr)
        self.result['exact_original_movie_native_decode']={'exit_code':decode.returncode,'codec_packages_installed':codecs.returncode==0,'asset_sha256':sha(movie) if movie.is_file() else None}
        valid=valid and codecs.returncode==0 and decode.returncode==0
        settings=self.spawn(['/usr/local/bin/desert-settings'],'original-settings',env={**os.environ,'GST_DEBUG':'3','GST_DEBUG_FILE':str(self.out/'settings-gstreamer.log'),'GST_GL_WINDOW':'x11','GST_GL_PLATFORM':'glx','GST_GL_API':'opengl'});time.sleep(4)
        activated=self.activate_named('Video Wallpapers');time.sleep(2)
        widgets=self.widgets()
        labels=[n for _,role,n,b in widgets if role=='label' and len(b)==4 and b[0]>=800 and b[2]>0 and b[3]>0]
        passed=valid and activated and 'Video Wallpapers' in labels and settings.poll() is None
        self.result['settings_video_focused']={'button_activated':activated,'content_label_visible':'Video Wallpapers' in labels,'process_exit_code':settings.poll(),'exact_original_movie_present':self.result['original_default_movie_hash_verified'],'native_decode_passed':decode.returncode==0}
        self.check('original_settings_page_video_wallpapers',passed)
        (self.out/'settings-video-accessibility.json').write_text(json.dumps([{'role':r,'name':n,'box':b} for _,r,n,b in widgets],indent=2))
        if passed:
            self.shot('12-original-settings-video','Original Settings Video Wallpapers page; only formerly failed feature retested')
            time.sleep(1.3)
            self.shot('13-original-settings-video-later','Same original video preview1.3seconds later, no mocked frames')
        if settings.poll() is None:os.killpg(settings.pid,signal.SIGTERM)
    def finish(self):
        try:
            manifest=Path('/opt/desert-compat/helper-manifest.json')
            if manifest.is_file():(self.out/'original-helper-static-requirements.json').write_bytes(manifest.read_bytes())
            from native_dependency_audit import audit
            closure=audit(self.out/'native-dependency-closure.json')
            self.result['native_dependency_summary']={k:v for k,v in closure.items() if k not in ['original_ELF_inventory','actual_loaded_libraries_for_this_test_only']}
        except Exception as e:
            self.result['native_dependency_summary']={'audit_incomplete':True,'error':type(e).__name__+': '+str(e),'all_original_upstream_libraries_replaced_with_native_Fedora':False}
        self.result['passed_checks']=sum(v['passed'] for v in self.test.values());self.result['checks']=len(self.test)
        self.result.update(assess(self.result))
        self.result['full_parity']=False
        for channel in ['xfce4-panel','xsettings','xfwm4']:
            p=self.run(['xfconf-query','-c',channel,'-lv']);(self.out/(channel+'.txt')).write_text(p.stdout+p.stderr)
        self.result['compositor_selection_owner_at_end']=compositor_owner()
        for p in reversed(self.ps):
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
        (self.out/'result.json').write_text(json.dumps(self.result,indent=2))


def runtime():
    p=Probe()
    try:
        p.setup()
        if os.environ.get('DESERT_TEST_FOCUS')=='failed-only':p.failed_only_settings_video()
        elif os.environ.get('DESERT_TEST_FOCUS')=='repository-packaged-launchers-only':
            from repository_python_original_actions import run_original_actions
            from repository_settings_original_actions import run_settings
            p.result['execution_mode']='Installed RPM DEFAULT Software/Settings/theme launchers; actual official Fedora45-signed prefix; JPEG8 legacy remains unaccepted'
            run_original_actions(p,packaged=True)
            from application_identity_probes import observe,run_additive_tools
            observe(p,p.result.get('software_original_process_pid'),'original_Software')
            pid=p.result.get('software_original_process_pid')
            if pid:
                try:os.killpg(pid,signal.SIGTERM)
                except ProcessLookupError:pass
            run_settings(p,packaged=True)
            run_additive_tools(p)
        elif os.environ.get('DESERT_TEST_FOCUS')=='repository-settings-actions-only':
            from repository_settings_original_actions import run_settings
            p.result['execution_mode']='Original Settings and theme one-shot on actual signed Fedora RPM prefix; NOT automatic-theme/current45-only/hardware parity'
            run_settings(p)
        elif os.environ.get('DESERT_TEST_FOCUS')=='repository-python-actions-only':
            from repository_python_original_actions import run_original_actions
            p.result['execution_mode']='Actual signed Fedora RPM Python/bindings with original Software UI actions; historicalFedora44 not currentFedora45-only or security acceptance'
            run_original_actions(p)
        elif os.environ.get('DESERT_TEST_FOCUS')=='repository-exporter-actions-only':
            from repository_exporter_actions import run_exporter
            p.result['execution_mode']='Actual Fedora unity exporter with original Desert globalmenu action; other dependencies not repo-only accepted'
            run_exporter(p)
        elif os.environ.get('DESERT_TEST_FOCUS')=='software-fedora-only':
            from software_fedora_probes import run_software
            p.result['execution_mode']='software-fedora-only; real RPM/DNF backend and original Software search; no UI package mutation acceptance'
            run_software(p)
        elif os.environ.get('DESERT_TEST_FOCUS')=='theme-native-actions-only':
            from theme_native_actions import run_theme_actions
            p.result['execution_mode']='Original one-shot native theme actions only; no solar/location or scheduler acceptance; previous liveness failure unchanged'
            run_theme_actions(p)
        elif os.environ.get('DESERT_TEST_FOCUS') in ['native-extra-apps-only','theme-daemon-failed-only']:
            from native_extra_apps import run_extra
            p.result['execution_mode']='native-extra-apps-only; accepted scopes not rerun; Software backend NOT accepted'
            run_extra(p,failed_theme_only=os.environ.get('DESERT_TEST_FOCUS')=='theme-daemon-failed-only')
        elif os.environ.get('DESERT_TEST_FOCUS')=='glx-visual-only':
            from glx_visual_probes import run_visual
            p.result['execution_mode']='glx-visual-only; functional45checks not rerun'
            run_visual(p)
        elif os.environ.get('DESERT_TEST_FOCUS') in ['remaining-only','tiling-failed-only']:
            from remaining_original_probes import run_remaining
            p.result['execution_mode']='remaining-only; previous45behavior scope not rerun'
            run_remaining(p,failed_only=os.environ.get('DESERT_TEST_FOCUS')=='tiling-failed-only')
        else:
            p.test_apps();p.video_test()
            if os.environ.get('DESERT_TEST_FOCUS')=='glx-only':
                from glx_visual_probes import run_visual
                run_visual(p)
        p.result['status']={'remaining-only':'remaining-tests-recorded','tiling-failed-only':'remaining-tests-recorded','glx-visual-only':'glx-visual-tests-recorded','native-extra-apps-only':'extra-app-tests-recorded','theme-daemon-failed-only':'theme-daemon-tests-recorded','repository-packaged-launchers-only':'repository-packaged-launchers-recorded','repository-settings-actions-only':'repository-settings-original-actions-recorded','repository-python-actions-only':'repository-python-original-actions-recorded','repository-exporter-actions-only':'repository-exporter-actions-recorded','software-fedora-only':'software-fedora-tests-recorded','theme-native-actions-only':'native-theme-action-tests-recorded'}.get(os.environ.get('DESERT_TEST_FOCUS'),'scoped-functional-tests-recorded')
    except Exception as e:
        p.result['status']='failed';(p.out/'error.txt').write_text(type(e).__name__+': '+str(e))
        if p.mode=='picom-glx' and 'Black capture rejected' in str(e):
            try:p.isolate_black_glx()
            except Exception as diagnostic_error:(p.out/'glx-isolation-error.txt').write_text(type(diagnostic_error).__name__+': '+str(diagnostic_error))
    finally:p.finish()

if __name__=='__main__':{'stage':stage,'runtime':runtime}[sys.argv[1]]()
