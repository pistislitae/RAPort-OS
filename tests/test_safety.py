import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as E

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from import_assets import mapped, allowed_file, import_tar
from generate_config import generate

class ImportSafety(unittest.TestCase):
    def test_personal_data_not_mapped(self):
        for name in ['etc/shadow', 'etc/NetworkManager/system-connections/wifi.nmconnection',
                     'home/user/.config/chromium/Default/History', 'usr/local/bin/desert-picom']:
            self.assertIsNone(mapped(name))

    def test_traversal_rejected(self):
        self.assertIsNone(mapped('usr/share/themes/DESERT/../../../../tmp/evil'))
        self.assertIsNone(mapped('/usr/share/themes/DESERT/gtk.css'))

    def test_prefix_boundary(self):
        self.assertIsNone(mapped('usr/share/themes/DESERT-Evil/gtk.css'))

    def test_asset_map(self):
        self.assertEqual(mapped('usr/share/themes/DESERT-Dark/gtk-3.0/gtk.css')[0],
                         '.themes/DESERT-Dark/gtk-3.0/gtk.css')

    def test_executable_rejected(self):
        for name in ['.themes/DESERT/install.sh', '.themes/DESERT/main.py', '.themes/DESERT/plugin.so']:
            self.assertFalse(allowed_file(name))

    def test_nested_import_and_external_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); nested = io.BytesIO()
            with tarfile.open(fileobj=nested, mode='w:gz') as t:
                names = ['usr/share/themes/DESERT-Dark/gtk-3.0/gtk.css',
                         'usr/share/themes/DESERT-Dark/xfwm4/themerc',
                         'usr/share/icons/DESERT-Dark/index.theme',
                         'etc/shadow']
                for name in names:
                    data = b'/* fixture */'
                    info = tarfile.TarInfo(name); info.size = len(data)
                    t.addfile(info, io.BytesIO(data))
                info = tarfile.TarInfo('usr/share/themes/DESERT-Dark/outside.png')
                info.type = tarfile.SYMTYPE; info.linkname = '/etc/shadow'; t.addfile(info)
            archive = root / 'source.tar.gz'
            with tarfile.open(archive, 'w:gz') as t:
                data = nested.getvalue(); info = tarfile.TarInfo('backup-sistem-modif.tar.gz')
                info.size = len(data); t.addfile(info, io.BytesIO(data))
            report = import_tar(archive, root / 'payload')
            self.assertEqual(report['regular_files'], 3)
            self.assertFalse((root / 'payload/etc').exists())
            self.assertFalse((root / 'payload/.themes/DESERT-Dark/outside.png').is_symlink())

class Configuration(unittest.TestCase):
    def test_four_unlocked_panels_and_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            generate(Path(tmp), 1366, 768, 'native')
            directory = Path(tmp) / '.config/xfce4/xfconf/xfce-perchannel-xml'
            panel = E.parse(directory / 'xfce4-panel.xml').getroot()
            self.assertNotIn('locked', panel.attrib)
            values = panel.find("property[@name='panels']").findall('value')
            self.assertEqual([v.get('value') for v in values], ['1', '2', '3', '4'])
            text = (directory / 'xfce4-panel.xml').read_text()
            self.assertNotIn('desert-global-menu', text)
            self.assertNotIn('1047', text)
            wm = E.parse(directory / 'xfwm4.xml')
            self.assertEqual(wm.find(".//property[@name='use_compositing']").get('value'), 'true')

    def test_glass_is_separate_and_css_append_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            generate(home, 1920, 1080, 'glass')
            generate(home, 1920, 1080, 'glass')
            self.assertIn('dual_kawase', (home / '.config/picom/raport.conf').read_text())
            self.assertEqual((home / '.config/gtk-3.0/gtk.css').read_text().count('@import'), 1)

if __name__ == '__main__':
    unittest.main()
