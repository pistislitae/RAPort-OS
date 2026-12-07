import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('binary_probe',root/'ci/desert_binary_probe.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class ProbeStaging(unittest.TestCase):
    def test_exact_module_bytes_without_ubuntu_runtime_or_autostart(self):
        previous=Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                fs=Path('work/desert-desktop-full/desktop/filesystem-0')
                for ident,module in m.PLUGINS.items():
                    binary=fs/'usr/lib/x86_64-linux-gnu/xfce4/panel/plugins'/('lib'+module+'.so')
                    binary.parent.mkdir(parents=True,exist_ok=True);binary.write_bytes(b'\x7fELF'+module.encode())
                    desktop=fs/'usr/share/xfce4/panel/plugins'/(ident+'.desktop')
                    desktop.parent.mkdir(parents=True,exist_ok=True);desktop.write_text('[Xfce Panel]\nX-XFCE-Module='+module+'\n')
                for name in ['usr/local/bin/desert-helper','usr/lib/x86_64-linux-gnu/libc.so.6','etc/xdg/autostart/desert.desktop','usr/share/desert-lightdm/theme.js']:
                    p=fs/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('not executed')
                m.stage()
                overlay=Path('work/compat-overlay')
                self.assertEqual(len(list((overlay/'usr/lib64/xfce4/panel/plugins').glob('*.so'))),6)
                self.assertFalse((overlay/'usr/lib/x86_64-linux-gnu/libc.so.6').exists())
                self.assertFalse((overlay/'usr/local/bin/desert-helper').exists())
                self.assertFalse((overlay/'etc/xdg/autostart/desert.desktop').exists())
                self.assertFalse((overlay/'usr/share/desert-lightdm').exists())
                for ident,module in m.PLUGINS.items():
                    self.assertEqual((overlay/'usr/lib64/xfce4/panel/plugins'/('lib'+module+'.so')).read_bytes(),b'\x7fELF'+module.encode())
            finally:os.chdir(previous)


if __name__=='__main__':unittest.main()
