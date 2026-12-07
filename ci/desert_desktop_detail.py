#!/usr/bin/env python3
"""Integrated ORIGINAL DesertOS desktop capture on Fedora, not single-plugin strips.
Unknown original code only runs in the workflow's unprivileged networkless sandbox.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as E

from desert_binary_probe import stage as stage_plugins, PLUGINS

WIDTH, HEIGHT = 1920, 1080
ASSET_ROOTS=('usr/share/themes/','usr/share/icons/','usr/share/fonts/','usr/share/xfdashboard/')


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def stage():
    stage_plugins()
    bases=sorted(Path('work/desert-desktop-full/desktop').glob('filesystem-*'))
    overlay=Path('work/compat-overlay');meta=overlay/'opt/desert-compat'
    profile=meta/'profile';profile.mkdir(exist_ok=True)
    manifest={'source':'locked official DesertOS ISO, not a personal backup','original_files':[],
              'config_adjustments':[],'unresolved_asset_symlinks':[],'helpers_staged':[],
              'core_plugin_modules':[], 'optional_components_not_started':['all original autostarts','theme updater','privileged system helpers','video greeter']}
    total=0
    def copy(src,dest,mode=0o644):
        nonlocal total
        if not src.is_file() or src.is_symlink():return
        total+=src.stat().st_size
        if total>512*1024**2:raise RuntimeError('Integrated asset stage exceeds 512MiB cap; not silently truncated')
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);dest.chmod(mode)
        manifest['original_files'].append({'path':str(dest.relative_to(overlay)),'sha256':sha(src),'bytes':src.stat().st_size})
    config_sources=[]
    for base in bases:
        for prefix in ASSET_ROOTS:
            source=base/prefix
            if source.is_dir():
                for f in sorted(source.rglob('*')):
                    if f.is_file() and not f.is_symlink():copy(f,overlay/f.relative_to(base))
        # These are the exact two reference variants; never generate a replacement wallpaper.
        for name in ['DESERT-v1.jpg','DESERT-default.jpg']:
            f=base/'usr/share/backgrounds'/name
            if f.is_file():copy(f,overlay/'usr/share/backgrounds'/name)
        for sub in ['etc/xdg/xfce4','etc/skel/.config/xfce4','home/desert/.config/xfce4']:
            source=base/sub
            if source.is_dir():
                config_sources.append(sub)
                for f in source.rglob('*'):
                    if f.is_file() and not f.is_symlink() and f.suffix in {'.xml','.rc','.desktop','.css'}:
                        copy(f,profile/'.config/xfce4'/f.relative_to(source))
        for sub in ['etc/skel/.config/gtk-3.0','home/desert/.config/gtk-3.0']:
            source=base/sub
            if source.is_dir():
                for f in source.glob('*'):
                    if f.is_file() and f.suffix in {'.css','.ini'}:copy(f,profile/'.config/gtk-3.0'/f.name)
        # Preserve original overview/tiling/corner configuration, not just panel/GTK themes.
        for home_root in ['etc/skel','home/desert']:
            config=base/home_root/'.config'
            if config.is_dir():
                dirs=[config/n for n in ['xfdashboard','cortile','skippy-xd','desert-hotcorners','desert-wallpapers','desert-settings','desert-dynamic-workspaces']]
                for directory in dirs:
                    if directory.is_dir() and not directory.is_symlink():
                        for f in directory.rglob('*'):
                            if f.is_file() and not f.is_symlink():copy(f,profile/'.config'/f.relative_to(config))
        for sub in ['etc/xdg/skippy-xd.rc','etc/xdg/skippy-xd/skippy-xd.rc']:
            f=base/sub
            if f.is_file():copy(f,profile/'.config/skippy-xd/skippy-xd.rc')
        # Original panel decoration/taskbar modules, in addition to the six custom plugins.
        for module,ident in [('wckbuttons','wckbuttons'),('docklike','docklike')]:
            binary=base/'usr/lib/x86_64-linux-gnu/xfce4/panel/plugins'/('lib'+module+'.so')
            desktop=base/'usr/share/xfce4/panel/plugins'/(ident+'.desktop')
            if binary.is_file() and desktop.is_file():
                copy(binary,overlay/'usr/lib64/xfce4/panel/plugins'/binary.name)
                copy(desktop,overlay/'usr/share/xfce4/panel/plugins'/desktop.name)
                manifest['core_plugin_modules'].append(module)
        # Native Fedora process runs these unchanged original helper ELFs; no updater/autostart.
        for name in ['picom','desert-calendar','desert-calculator']:
            f=base/'usr/local/bin'/name
            if f.is_file():
                copy(f,overlay/'usr/local/bin'/name,0o755);manifest['helpers_staged'].append(name)
        f=base/'usr/local/bin/desert.conf'
        if f.is_file():copy(f,meta/'original-picom.conf')
        # Original GTK menu exporter support, not an alternate global-menu panel plugin.
        lib=base/'usr/lib/x86_64-linux-gnu'
        for f in lib.glob('libappmenu*.so*'):
            if f.is_file() and not f.is_symlink():
                dest=overlay/'usr/lib64'/f.name;copy(f,dest)
                dynamic=subprocess.check_output(['readelf','-d',str(f)],text=True)
                match=re.search(r'\(SONAME\).*?\[(.*?)\]',dynamic)
                if match and re.fullmatch(r'lib[A-Za-z0-9_.+-]+\.so(?:\.[0-9]+)*',match[1]):
                    link=dest.parent/match[1]
                    if link!=dest and not link.exists():link.symlink_to(dest.name)
        source=lib/'gtk-3.0/modules'
        for f in source.glob('*appmenu*.so'):
            copy(f,overlay/'usr/lib64/gtk-3.0/modules'/f.name)
    # Resolve links strictly within the copied icon/font/theme namespace.
    inventory=Path('work/desert-desktop-full/evidence/symlink-inventory.json')
    if inventory.exists():
        pending=[]
        for row in json.loads(inventory.read_text()):
            if ' -> ' not in row['entry']:continue
            name,target=row['entry'].split(' -> ',1)
            if not name.startswith(ASSET_ROOTS):continue
            resolved=posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join(posixpath.dirname(name),target))
            if not resolved.startswith(ASSET_ROOTS):
                manifest['unresolved_asset_symlinks'].append(name);continue
            pending.append((name,resolved))
        for _ in range(8):
            remaining=[]
            for name,target in pending:
                dest=overlay/name;source=overlay/target
                if dest.exists() or dest.is_symlink():continue
                if source.exists():
                    dest.parent.mkdir(parents=True,exist_ok=True);dest.symlink_to(os.path.relpath(source,dest.parent))
                else:remaining.append((name,target))
            if len(remaining)==len(pending):pending=remaining;break
            pending=remaining
        manifest['unresolved_asset_symlinks'] += [n for n,t in pending]
    wallpaper=overlay/'usr/share/backgrounds/DESERT-v1.jpg'
    if not wallpaper.is_file():raise RuntimeError('Exact active reference wallpaper missing; no substitute allowed')
    manifest['wallpaper_sha256']=sha(wallpaper)
    manifest['profile_sources']=config_sources
    for file in (profile/'.config/xfce4/xfconf/xfce-perchannel-xml').glob('*.xml'):
        tree=E.parse(file);channel=tree.getroot()
        for a in ['locked','unlocked']:channel.attrib.pop(a,None)
        for e in channel.iter('property'):
            v=e.get('value')
            if v and '/home/desert' in v:e.set('value',v.replace('/home/desert','/home/compat'))
        tree.write(file,encoding='UTF-8',xml_declaration=True)
    manifest['config_adjustments'].append('Removed admin-lock attributes from disposable-user config; mapped bundled home path to /home/compat')
    # Dependencies are resolved from original ELF headers by the image builder, not by executing it.
    required=set()
    for f in list((overlay/'usr/lib64').rglob('*.so'))+list((overlay/'usr/lib64').glob('libappmenu*.so*'))+list((overlay/'usr/local/bin').glob('*')):
        if f.is_symlink() or not f.is_file():continue
        with f.open('rb') as stream:magic=stream.read(4)
        if magic!=b'\x7fELF':continue
        text=subprocess.check_output(['readelf','-d',str(f)],text=True)
        for soname in re.findall(r'\(NEEDED\).*?\[(.*?)\]',text):
            if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.so(?:\.[0-9]+)*',soname):raise RuntimeError('Invalid SONAME token')
            # Already-staged original parser is support code, not an Ubuntu GTK/glibc replacement.
            if (overlay/'usr/lib64'/soname).exists():continue
            required.add(soname+'()(64bit)')
    (meta/'runtime-provides.txt').write_text('\n'.join(sorted(required))+'\n')
    (meta/'desktop-manifest.json').write_text(json.dumps(manifest,indent=2))


def runtime():
    if os.getuid()==0 or Path('/var/run/docker.sock').exists():raise RuntimeError('Forbidden runtime privileges')
    # --cpus limits time but not CPU discovery; bound native image-loader/llvmpipe thread pools.
    if hasattr(os,'sched_getaffinity'):os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
    os.environ.update(RAYON_NUM_THREADS='2',ASYNC_GLOBAL_EXECUTOR_THREADS='2',TOKIO_WORKER_THREADS='2',LP_NUM_THREADS='2',OMP_NUM_THREADS='2')
    out=Path('/evidence/desktop');out.mkdir(exist_ok=True)
    result={'target':'Fedora45-Spin-XFCE-X11','environment':'integrated original desktop in Fedora container/Xvfb, not boot/login VM',
            'resolution':[WIDTH,HEIGHT],'full_desertos_parity':False,'video_login_verified':False,
            'physical_gpu_verified':False,'network_functions_verified':False,'screenshots':[],
            'interactions':{},'missing_panel_plugins':[],'config_adjustments':[]}
    procs=[]
    def spawn(args,name):
        with (out/name).open('w') as f:p=subprocess.Popen(args,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        procs.append(p);return p
    def run(args,**kw):return subprocess.run(args,check=True,**kw)
    def query(args):return subprocess.check_output(args,text=True,stderr=subprocess.DEVNULL).strip()
    def screen(name,description):
        import gi
        gi.require_version('Gdk','3.0')
        from gi.repository import Gdk
        Gdk.init([]);root=Gdk.get_default_root_window()
        pix=Gdk.pixbuf_get_from_window(root,0,0,WIDTH,HEIGHT)
        if not pix:raise RuntimeError('No visible framebuffer')
        pix.savev(str(out/name),'png',[],[])
        from PIL import Image,ImageStat
        im=Image.open(out/name).convert('RGB')
        mean=ImageStat.Stat(im.crop((100,100,WIDTH-100,HEIGHT-100))).mean
        if sum(mean)<12:raise RuntimeError('Blank/black background rejected; not a final screenshot')
        result['screenshots'].append({'file':name,'description':description,'size':[WIDTH,HEIGHT],'nonblack_check_passed':True,'compositor':('original-picom' if result.get('original_picom_running') else 'XFWM-diagnostic-fallback')})
    def mapped():
        text=[]
        for p in Path('/proc').glob('[0-9]*/maps'):
            try:text.append(p.read_text())
            except (OSError,PermissionError):pass
        s='\n'.join(text)
        return {ident:('lib'+module+'.so') in s for ident,module in PLUGINS.items()}
    try:
        home=Path.home();profile=Path('/opt/desert-compat/profile')
        shutil.copytree(profile,home,dirs_exist_ok=True,symlinks=True)
        run(['fc-cache','-f'],stdout=subprocess.DEVNULL)
        os.environ.update(DISPLAY=':99',XDG_SESSION_TYPE='x11',GDK_BACKEND='x11',LIBGL_ALWAYS_SOFTWARE='1',GTK_MODULES='gail:atk-bridge',NO_AT_BRIDGE='0')
        spawn(['Xvfb',':99','-screen','0',f'{WIDTH}x{HEIGHT}x24','-nolisten','tcp','+extension','COMPOSITE','+extension','RENDER','+extension','GLX'],'xvfb.log')
        for _ in range(70):
            if subprocess.run(['xdpyinfo'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:break
            time.sleep(.1)
        else:raise RuntimeError('No X display')
        manifest=json.loads(Path('/opt/desert-compat/desktop-manifest.json').read_text())
        (out/'desktop-manifest.json').write_text(json.dumps(manifest,indent=2))
        # Verify exact original appearance inputs before launching any desktop component.
        wall=Path('/usr/share/backgrounds/DESERT-v1.jpg')
        result['original_wallpaper_hash_verified']=sha(wall)==manifest['wallpaper_sha256']
        assert result['original_wallpaper_hash_verified']
        for p in ['themes/DESERT-Dark/gtk-3.0/gtk.css','icons/DESERT-Dark/index.theme']:
            if not (Path('/usr/share')/p).is_file():raise RuntimeError('Original appearance asset absent: '+p)
        # Missing stock plugin is disclosed and disabled for evidence, never silently substituted.
        panel_file=home/'.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml'
        tree=E.parse(panel_file);channel=tree.getroot();available=Path('/usr/share/xfce4/panel/plugins')
        ids={}
        for e in channel.findall('./property[@name="plugins"]/property'):
            ident=e.get('value','');index=e.get('name','').replace('plugin-','')
            ids[index]=ident
            if ident and not (available/(ident+'.desktop')).exists():result['missing_panel_plugins'].append(ident)
        for group in channel.findall('.//property[@name="plugin-ids"]'):
            for v in list(group):
                if ids.get(v.get('value')) in result['missing_panel_plugins']:group.remove(v)
        # Reveal all original panels for detailed captures, with the deviation explicitly recorded.
        for p in channel.findall('.//property[@name="autohide-behavior"]'):p.set('value','0')
        for p in channel.findall('./property[@name="panels"]/property[@name="panel-1"]/property[@name="position"]'):p.set('value','p=6;x=960;y=14')
        result['config_adjustments']=['Original panel auto-hide temporarily disabled to show all panels in documentation','Top panel centered at 960,14 for Xvfb monitor geometry']
        tree.write(panel_file,encoding='UTF-8',xml_declaration=True)
        spawn(['xfsettingsd','--no-daemon'],'xfsettingsd.log')
        spawn(['xfwm4','--compositor=off'],'xfwm.log');time.sleep(2)
        compositor=Path('/usr/local/bin/picom');conf=Path('/opt/desert-compat/original-picom.conf')
        if compositor.exists() and conf.exists():
            picom=spawn([str(compositor),'--config',str(conf)],'original-picom.log');time.sleep(3)
            result['original_picom_running']=picom.poll() is None
        else:result['original_picom_running']=False
        if not result['original_picom_running']:
            # Keep a usable capture, but do NOT equate XFWM compositing to original blur/animations.
            subprocess.run(['xfconf-query','-c','xfwm4','-p','/general/use_compositing','-n','-t','bool','-s','true'],check=False)
            result['config_adjustments'].append('Original compositor unavailable; XFWM composition fallback only, not blur parity')
        run(['dbus-update-activation-environment','DISPLAY','XDG_CURRENT_DESKTOP','XDG_SESSION_TYPE'],stdout=subprocess.DEVNULL)
        desktop=spawn(['xfdesktop'],'xfdesktop.log');panel=spawn(['xfce4-panel','--disable-wm-check'],'panel.log')
        time.sleep(8)
        # Resolve all actual Xvfb monitor/workspace wallpaper properties rather than assume connector names.
        props=subprocess.run(['xfconf-query','-c','xfce4-desktop','-l'],capture_output=True,text=True).stdout.splitlines()
        existing=[p for p in props if p.endswith('/last-image')]
        monitors=query(['xrandr','--query'])
        (out/'xrandr.txt').write_text(monitors)
        for name in re.findall(r'^([A-Za-z0-9_-]+) connected',monitors,re.M):
            for workspace in range(4):
                path=f'/backdrop/screen0/monitor{name}/workspace{workspace}/last-image'
                if path not in existing:existing.append(path)
        if not existing:
            existing=['/backdrop/screen0/monitor0/workspace0/last-image']
        for p in existing:
            args=['xfconf-query','-c','xfce4-desktop','-p',p,'-s',str(wall)]
            if p not in props:args+=['-n','-t','string']
            run(args)
            style=p.rsplit('/',1)[0]+'/image-style'
            args=['xfconf-query','-c','xfce4-desktop','-p',style,'-s','3']
            if style not in props:args+=['-n','-t','int']
            run(args)
        subprocess.run(['xfdesktop','--reload'],check=False);time.sleep(3)
        run(['xdotool','mousemove','960','540'])
        try:
            screen('01-desktop-original.png','Original DESERT-Dark theme, icons, fonts, wallpaper and four-panel layout on Fedora')
        except RuntimeError:
            if 'picom' not in locals() or picom.poll() is not None:raise
            os.killpg(picom.pid,signal.SIGTERM);time.sleep(1)
            result['original_picom_running']=False
            adapted=home/'picom-xvfb.conf'
            text=conf.read_text().replace('use-damage = true;','use-damage = false;').replace('glx-no-rebind-pixmap = true;','glx-no-rebind-pixmap = false;').replace('vsync = true;','vsync = false;')
            adapted.write_text(text)
            result['config_adjustments'].append('Original picom config adapted for software Xvfb: vsync/use-damage/glx-no-rebind-pixmap disabled; not physical-GPU parity')
            picom=spawn([str(compositor),'--config',str(adapted)],'picom-xvfb.log');time.sleep(3)
            result['original_picom_running']=picom.poll() is None
            try:
                screen('01-desktop-original.png','Original desktop; original picom ELF with documented software-Xvfb config adaptation')
            except RuntimeError:
                if picom.poll() is None:os.killpg(picom.pid,signal.SIGTERM)
                result['original_picom_running']=False
                result['config_adjustments'].append('Original GLX compositor still black in Xvfb; XFWM compositor enabled for diagnostic capture, no original blur parity')
                subprocess.run(['xfconf-query','-c','xfwm4','-p','/general/use_compositing','-n','-t','bool','-s','true'],check=False)
                subprocess.run(['xfdesktop','--reload'],check=False);time.sleep(3)
                screen('01-desktop-original.png','Original theme/assets/plugins with XFWM composition fallback, not original blur parity')
        result['original_plugins_mapped']=mapped()
        assert all(result['original_plugins_mapped'].values()),'Not all original plugins are loaded together'
        assert desktop.poll() is None and panel.poll() is None
        # AT-SPI discovers real original GtkButtons; avoid guessing coordinates over popup controls.
        import gi
        gi.require_version('Atspi','2.0')
        from gi.repository import Atspi
        Atspi.init()
        if hasattr(Atspi,'set_timeout'):Atspi.set_timeout(500,500)
        def collect():
            roots=[];todo=[Atspi.get_desktop(0)];seen=0
            deadline=time.monotonic()+12
            while todo and seen<1200 and time.monotonic()<deadline:
                obj=todo.pop();seen+=1
                try:
                    role=obj.get_role_name();name=obj.get_name()
                    try:
                        rect=obj.get_component_iface().get_extents(Atspi.CoordType.SCREEN)
                        box=[rect.x,rect.y,rect.width,rect.height]
                    except Exception:box=[]
                    if box and box[2]>0 and box[3]>0:roots.append({'role':role,'name':name[:160],'box':box})
                    todo += [obj.get_child_at_index(i) for i in range(min(obj.get_child_count(),150))]
                except Exception:pass
            return roots
        # Native panel windows are queried to identify the actual positioned plugin widget areas.
        def buttons():
            objs=collect();(out/'accessible-widgets.json').write_text(json.dumps(objs,indent=2));return objs
        objects=buttons()
        def click(x,y):
            run(['xdotool','mousemove',str(int(x)),str(int(y)),'click','1']);time.sleep(1.2)
        def escape():
            run(['xdotool','key','Escape']);time.sleep(.4)
        # Preserve a real widget coordinate inventory for review if a popup is not accessible.
        candidates=[x for x in objects if x['role'] in ['push button','toggle button','menu item']]
        (out/'panel-click-candidates.json').write_text(json.dumps(candidates,indent=2))
        # Original top-left system menu has stable default position in the 1920px reference layout.
        click(26,14);screen('02-original-menu.png','Original Desert menu opened by clicking its panel button');escape()
        result['interactions']['system_menu_click_performed']=True
        # Capture the remaining application content independently of the known GLX/Xvfb paint defect.
        # These diagnostic screenshots NEVER count as original-compositor parity.
        result['original_picom_tested_before_diagnostic_fallback']=result['original_picom_running']
        if 'picom' in locals() and picom.poll() is None:os.killpg(picom.pid,signal.SIGTERM)
        time.sleep(1)
        subprocess.run(['xfconf-query','-c','xfwm4','-p','/general/use_compositing','-n','-t','bool','-s','true'],check=False)
        time.sleep(3)
        result['original_picom_running']=False
        result['config_adjustments'].append('After desktop/menu GLX capture, remaining six application screenshots use XFWM compositor diagnostic fallback due known missing-content GLX/Xvfb bug; NOT original blur/rounding parity')
        # Control center occupies the last non-separator group of the original top panel.
        top=[x for x in candidates if 0<=x['box'][1]<35 and x['box'][0]>WIDTH/2]
        top.sort(key=lambda x:x['box'][0])
        if top:
            box=top[-1]['box'];click(box[0]+box[2]/2,box[1]+box[3]/2)
        else:click(WIDTH-28,14)
        screen('03-original-control-center.png','Actual click on original top-right control widget; inspect popup, no fake GTK replacement');escape()
        result['interactions']['control_center_click_performed']=True
        click(WIDTH-160,HEIGHT-30);screen('06-original-datetime-popup.png','Actual click on original date/time panel; popup capture, not full function proof');escape()
        click(WIDTH-48,HEIGHT-30);screen('07-original-app-launcher.png','Actual original app-launcher popup with installed Fedora app inventory');escape()
        # Calendar is an original native GTK helper, not the earlier RAPort demonstration app.
        cal=Path('/usr/local/bin/desert-calendar')
        if cal.is_file():
            cp=spawn([str(cal)],'original-calendar.log');time.sleep(3)
            win=subprocess.run(['xdotool','search','--onlyvisible','--pid',str(cp.pid)],capture_output=True,text=True)
            result['interactions']['original_calendar_window_visible']=win.returncode==0 and bool(win.stdout.strip())
            screen('04-original-calendar.png','Original Desert calendar helper on Fedora; visibility result recorded separately')
            if cp.poll() is None:os.killpg(cp.pid,signal.SIGTERM)
            time.sleep(.6)
        calc=Path('/usr/local/bin/desert-calculator')
        if calc.is_file():
            cp=spawn([str(calc)],'original-calculator.log');time.sleep(2)
            screen('08-original-calculator.png','Original Desert calculator helper, not a replacement application')
            if cp.poll() is None:os.killpg(cp.pid,signal.SIGTERM)
            time.sleep(.5)
        thunar=spawn(['thunar',str(home)],'thunar.log');time.sleep(3)
        subprocess.run(['wmctrl','-r','Thunar','-e','0,390,170,1050,700'],check=False)
        screen('05-original-theme-files.png','Native Fedora Thunar with original DesertOS GTK/icon/font theme and original panel plugins')
        for channel_name in ['xfce4-panel','xsettings','xfwm4','xfce4-desktop']:
            q=subprocess.run(['xfconf-query','-c',channel_name,'-lv'],capture_output=True,text=True)
            (out/(channel_name+'-effective.txt')).write_text(q.stdout+q.stderr)
        result['core_processes_alive']={name:subprocess.run(['pgrep','-x',name],stdout=subprocess.DEVNULL).returncode==0 for name in ['xfce4-panel','xfwm4','xfdesktop','xfsettingsd']}
        result['status']='integrated-captures-recorded-not-full-parity'
    except Exception as exc:
        result['status']='failed';(out/'capture-error.txt').write_text(type(exc).__name__+': '+str(exc))
    finally:
        if os.environ.get('DISPLAY'):
            for name,args in [('window-tree.txt',['xwininfo','-root','-tree']),('windows.txt',['wmctrl','-lG']),('desktop-effective.txt',['xfconf-query','-c','xfce4-desktop','-lv'])]:
                try:
                    q=subprocess.run(args,capture_output=True,text=True,timeout=6);(out/name).write_text(q.stdout+q.stderr)
                except Exception:pass
        for p in reversed(procs):
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
        (out/'desktop-result.json').write_text(json.dumps(result,indent=2))


if __name__=='__main__':{'stage':stage,'runtime':runtime}[sys.argv[1]]()
