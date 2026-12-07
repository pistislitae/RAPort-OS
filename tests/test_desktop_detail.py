import importlib.util,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ci'))
import desert_desktop_detail as m

class IntegratedStaging(unittest.TestCase):
    def test_original_assets_and_links_preserved_no_ubuntu_core_libs(self):
        old=Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                fs=Path('work/desert-desktop-full/desktop/filesystem-0')
                def put(name,data):
                    p=fs/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return p
                for ident,module in m.PLUGINS.items():
                    put('usr/lib/x86_64-linux-gnu/xfce4/panel/plugins/lib'+module+'.so',b'\x7fELF'+module.encode())
                    put('usr/share/xfce4/panel/plugins/'+ident+'.desktop',b'[Desktop Entry]\n')
                for name in ['DESERT-v1.jpg','DESERT-default.jpg']:put('usr/share/backgrounds/'+name,b'exact-original-jpeg')
                put('usr/share/icons/DESERT-Dark/index.theme',b'[Icon Theme]\nName=DESERT-Dark\n')
                put('usr/share/icons/DESERT-Dark/apps/original.svg',b'<svg/>')
                put('usr/share/themes/DESERT-Dark/gtk-3.0/gtk.css',b'/* exact original */')
                put('usr/lib/x86_64-linux-gnu/libc.so.6',b'forbidden-core')
                put('etc/xdg/autostart/unsafe.desktop',b'never run')
                put('etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml',b'<channel name="xfce4-panel" locked="*"><property name="path" value="/home/desert/a"/></channel>')
                evidence=Path('work/desert-desktop-full/evidence');evidence.mkdir()
                (evidence/'symlink-inventory.json').write_text(json.dumps([
                    {'filesystem':0,'entry':'usr/share/icons/DESERT-Dark/apps/link.svg -> original.svg'},
                    {'filesystem':0,'entry':'usr/share/icons/DESERT-Dark/escape -> /etc/passwd'}]))
                with patch.object(m.subprocess,'check_output',return_value=' (NEEDED) Shared library: [libgtk-3.so.0]'):
                    m.stage()
                out=Path('work/compat-overlay')
                self.assertEqual((out/'usr/share/backgrounds/DESERT-v1.jpg').read_bytes(),b'exact-original-jpeg')
                self.assertTrue((out/'usr/share/icons/DESERT-Dark/apps/link.svg').is_symlink())
                self.assertFalse((out/'usr/share/icons/DESERT-Dark/escape').exists())
                self.assertFalse((out/'usr/lib/x86_64-linux-gnu/libc.so.6').exists())
                self.assertFalse((out/'etc/xdg/autostart/unsafe.desktop').exists())
                xml=(out/'opt/desert-compat/profile/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml').read_text()
                self.assertNotIn('locked=',xml);self.assertIn('/home/compat/a',xml)
                provides=(out/'opt/desert-compat/runtime-provides.txt').read_text()
                self.assertIn('libgtk-3.so.0()(64bit)',provides)
            finally:os.chdir(old)

if __name__=='__main__':unittest.main()
