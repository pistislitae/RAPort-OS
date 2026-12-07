#!/usr/bin/env python3
"""Bounded disposable-user checks. Never authenticates or accesses personal inputs."""
import configparser
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import time
import xml.etree.ElementTree as E

R = Path(os.environ['PROJECT'])
OUT = R / 'artifacts/addons-evidence'
processes = []
result = {'target':'Fedora45-XFCE-X11', 'environment':'container/Xvfb, not booted VM',
          'rpm_install_and_verify':True, 'clock_plugin_loaded':False,
          'globalmenu_plugin_loaded':False, 'gtk3_menu_registered':False,
          'video_decoding':False, 'visible_video_changes_without_xfdesktop':False,
          'video_with_xfdesktop_verified':False, 'interactive_login_verified':False,
          'video_login_verified':False, 'physical_gpu_verified':False,
          'complete_desertos_parity':False}


def run(*args, **kw):
    return subprocess.run(args, check=True, **kw)


def spawn(args, log):
    f = (OUT/log).open('w')
    p = subprocess.Popen(args, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
    f.close(); processes.append(p); return p


def screenshot(name):
    import gi
    gi.require_version('Gdk', '3.0')
    from gi.repository import Gdk
    Gdk.init([])
    root = Gdk.get_default_root_window()
    p = Gdk.pixbuf_get_from_window(root, 0, 0, 1280, 720)
    assert p is not None
    p.savev(str(OUT/name), 'png', [], [])


def plugin_maps():
    texts = []
    for p in Path('/proc').glob('[0-9]*/maps'):
        try:
            texts.append(p.read_text())
        except (OSError, PermissionError):
            pass
    return '\n'.join(texts)


def ipc(path, prop):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(3); s.connect(str(path))
        s.sendall((json.dumps({'command':['get_property', prop]})+'\n').encode())
        buf=b''
        while b'\n' not in buf:
            buf += s.recv(4096)
        for line in buf.splitlines():
            d=json.loads(line)
            if 'error' in d:
                assert d['error']=='success', d
                return d.get('data')
    raise RuntimeError('mpv returned no property response')


def main():
    for _ in range(50):
        p=subprocess.run(['xdpyinfo'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if p.returncode == 0: break
        time.sleep(.1)
    else: raise RuntimeError('Xvfb did not become ready')
    # Discover the actual installed upstream plugin ID, never assume a renamed ABI.
    appid=None
    for p in Path('/usr/share/xfce4/panel/plugins').glob('*.desktop'):
        if 'appmenu' in p.read_text().lower():
            appid=p.stem; break
    assert appid, 'No appmenu panel metadata installed'
    result['globalmenu_plugin_id']=appid
    out=Path.home()/'.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0">
<property name="configver" type="int" value="2"/>
<property name="panels" type="array"><value type="int" value="1"/>
<property name="panel-1" type="empty">
<property name="position" type="string" value="p=6;x=640;y=16"/>
<property name="position-locked" type="bool" value="true"/>
<property name="size" type="uint" value="32"/>
<property name="length" type="uint" value="100"/>
<property name="plugin-ids" type="array"><value type="int" value="1"/><value type="int" value="2"/></property>
</property></property>
<property name="plugins" type="empty"><property name="plugin-1" type="string" value="'''+appid+'''"/><property name="plugin-2" type="string" value="raport-datetime"/></property>
</channel>''')
    spawn(['xfwm4','--compositor=off'],'xfwm.log')
    os.environ['GTK_MODULES']='appmenu-gtk-module'
    os.environ['UBUNTU_MENUPROXY']='1'
    spawn(['/usr/libexec/vala-panel/appmenu-registrar'],'registrar.log')
    for _ in range(30):
        ready=subprocess.run(['gdbus','call','--session','--dest','com.canonical.AppMenu.Registrar',
            '--object-path','/com/canonical/AppMenu/Registrar','--method','com.canonical.AppMenu.Registrar.GetMenus'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if ready.returncode == 0: break
        time.sleep(.1)
    else: raise RuntimeError('D-Bus menu registrar unavailable')
    spawn(['xfce4-panel','--disable-wm-check'],'panel.log')
    time.sleep(5)
    maps=plugin_maps()
    result['clock_plugin_loaded']='libraportdatetime.so' in maps
    result['globalmenu_plugin_loaded']=any('appmenu' in line and '/xfce4/panel/plugins/' in line for line in maps.splitlines())
    assert result['clock_plugin_loaded'], 'Clock plugin did not load'
    assert result['globalmenu_plugin_loaded'], 'AppMenu panel plugin did not load'
    # The exporter must register a real GTK3 menubar on D-Bus, not merely load an SO.
    app=OUT/'demo-menu.py'
    app.write_text('''import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk
Gtk.Settings.get_default().set_property('gtk-shell-shows-menubar', True)
Gtk.Settings.get_default().set_property('gtk-shell-shows-app-menu', True)
w=Gtk.Window(title='RAPort GTK3 Menu Test');w.set_default_size(480,300)
b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL);m=Gtk.MenuBar();f=Gtk.MenuItem(label='File');sub=Gtk.Menu();sub.append(Gtk.MenuItem(label='Native Fedora menu'));f.set_submenu(sub);m.append(f);b.pack_start(m,False,False,0);b.pack_start(Gtk.Label(label='GTK3 menu export smoke test'),True,True,0);w.add(b);w.connect('destroy',Gtk.main_quit);w.show_all();Gtk.main()
''')
    demo=spawn(['python3',str(app)],'gtk3-demo.log');time.sleep(3)
    windows=subprocess.check_output(['xdotool','search','--name','RAPort GTK3 Menu Test'],text=True).splitlines()
    if windows: subprocess.run(['xdotool','windowactivate','--sync',windows[-1]],check=False)
    time.sleep(1)
    menus=subprocess.check_output(['gdbus','call','--session','--dest','com.canonical.AppMenu.Registrar',
          '--object-path','/com/canonical/AppMenu/Registrar','--method','com.canonical.AppMenu.Registrar.GetMenus'],text=True)
    (OUT/'registered-menus.txt').write_text(menus)
    # GTK3 uses org.gtk.Menus with X11 _GTK_* properties, not necessarily the
    # canonical registrar used by DBusMenu/GTK2. Verify the real exported model.
    import re
    assert windows, 'GTK3 demo has no X window'
    props=subprocess.check_output(['xprop','-id',windows[-1],
        '_GTK_UNIQUE_BUS_NAME','_GTK_MENUBAR_OBJECT_PATH'],text=True)
    (OUT/'gtk3-window-properties.txt').write_text(props)
    bus=re.search(r'_GTK_UNIQUE_BUS_NAME.*?= "([^"]+)"',props)
    model=re.search(r'_GTK_MENUBAR_OBJECT_PATH.*?= "([^"]+)"',props)
    assert bus and model, 'GTK3 exporter did not publish its X11 menu properties'
    exported=subprocess.check_output(['gdbus','call','--session','--dest',bus.group(1),
        '--object-path',model.group(1),'--method','org.gtk.Menus.Start','[0]'],text=True)
    (OUT/'gtk3-exported-menu.txt').write_text(exported)
    result['gtk3_menu_protocol']='org.gtk.Menus via X11 _GTK_* properties'
    result['gtk3_menu_registered']='File' in exported and 'label' in exported
    assert result['gtk3_menu_registered'], 'No File menu in exported GTK3 D-Bus model'
    screenshot('01-globalmenu-clock.png')
    run('xdotool','mousemove','125','16','click','1');time.sleep(.4)
    screenshot('01a-globalmenu-open.png');run('xdotool','key','Escape')
    run('xdotool','mousemove','1200','16','click','1');time.sleep(.4)
    calendar=subprocess.check_output(['xdotool','search','--onlyvisible','--name','^RAPort Calendar$'],text=True).strip()
    assert calendar, 'Calendar popup not visible'
    result['calendar_popup_visible']=True
    screenshot('01b-calendar-open.png');run('xdotool','key','Escape')
    time.sleep(.3)
    run('xdotool','mousemove','1200','16','click','1');time.sleep(.3)
    reopened=subprocess.check_output(['xdotool','search','--onlyvisible','--name','^RAPort Calendar$'],text=True).strip()
    assert reopened, 'Calendar failed to reopen after Escape'
    result['calendar_reopens_after_escape']=True
    run('xdotool','key','Escape')
    os.killpg(demo.pid,signal.SIGTERM)
    # The generated synthetic clip is not copyrighted user media.
    clip=OUT/'synthetic.webm'
    run('gst-launch-1.0','-q','videotestsrc','num-buffers=120','pattern=ball','!',
        'video/x-raw,width=640,height=360,framerate=30/1','!','vp8enc','deadline=1','!',
        'webmmux','!','filesink','location='+str(clip),timeout=40)
    sock=Path(os.environ['XDG_RUNTIME_DIR'])/'mpv.sock'
    video=spawn(['raport-addons','video',str(clip),'--geometry','1280x720+0+0','--ipc',str(sock)],'video.log')
    for _ in range(100):
        if sock.exists(): break
        if video.poll() is not None: raise RuntimeError('Video helper exited before IPC')
        time.sleep(.1)
    else: raise RuntimeError('No player IPC socket')
    time.sleep(1)
    first=ipc(sock,'time-pos');screenshot('02-video-a.png');time.sleep(.8)
    second=ipc(sock,'time-pos');screenshot('03-video-b.png')
    result['video_decoding']=isinstance(first,(int,float)) and isinstance(second,(int,float)) and first!=second
    from PIL import Image,ImageChops,ImageStat
    diff=ImageChops.difference(Image.open(OUT/'02-video-a.png').convert('RGB'),Image.open(OUT/'03-video-b.png').convert('RGB'))
    score=sum(ImageStat.Stat(diff.crop((0,60,1280,720))).mean)
    result['visible_video_changes_without_xfdesktop']=score>0.1
    result['video_frame_difference']=score
    (OUT/'video-player-properties.json').write_text(json.dumps({'time_positions':[first,second], 'width':ipc(sock,'width'), 'height':ipc(sock,'height')},indent=2))
    assert result['video_decoding'], 'No decoding advancement'
    assert result['visible_video_changes_without_xfdesktop'], 'Player advancing but no visible pixel change'
    os.killpg(video.pid,signal.SIGTERM); video.wait(timeout=5)
    desktop=spawn(['xfdesktop'],'xfdesktop.log');time.sleep(3)
    assert desktop.poll() is None, 'xfdesktop exited'
    sock2=Path(os.environ['XDG_RUNTIME_DIR'])/'mpv-desktop.sock'
    video2=spawn(['raport-addons','video',str(clip),'--geometry','1280x720+0+0','--ipc',str(sock2)],'video-desktop.log')
    for _ in range(100):
        if sock2.exists(): break
        if video2.poll() is not None: raise RuntimeError('Video helper with xfdesktop exited')
        time.sleep(.1)
    else: raise RuntimeError('No video IPC with xfdesktop')
    time.sleep(1); first2=ipc(sock2,'time-pos');screenshot('04-xfdesktop-video-a.png')
    time.sleep(.8);second2=ipc(sock2,'time-pos');screenshot('05-xfdesktop-video-b.png')
    diff2=ImageChops.difference(Image.open(OUT/'04-xfdesktop-video-a.png').convert('RGB'),Image.open(OUT/'05-xfdesktop-video-b.png').convert('RGB'))
    score2=sum(ImageStat.Stat(diff2.crop((0,60,1280,720))).mean)
    result['video_with_xfdesktop_verified']=first2!=second2 and score2>0.1
    result['xfdesktop_video_frame_difference']=score2
    assert result['video_with_xfdesktop_verified'], 'Video not visibly advancing with xfdesktop running'
    # Theme loading smoke check is not a screenshot-parity or blur test.
    run('xfconf-query','-c','xsettings','-p','/Net/ThemeName','-n','-t','string','-s','Blur-Glassy-XFCE')
    result['status']='passed-bounded-smoke-tests'


try:
    main()
except Exception as e:
    result['status']='failed';result['failure']=str(e)
    raise
finally:
    import shutil
    for log in Path(os.environ['XDG_RUNTIME_DIR']).glob('mpv*.sock.log'):
        shutil.copy2(log, OUT/log.name)
    for p in reversed(processes):
        if p.poll() is None:
            try: os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError: pass
    (OUT/'runtime-result.json').write_text(json.dumps(result,indent=2))
    for p in [OUT/'synthetic.webm',OUT/'demo-menu.py']:
        p.unlink(missing_ok=True)
