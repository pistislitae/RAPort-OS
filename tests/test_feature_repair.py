import hashlib,importlib.util,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ci'))
import desert_feature_repair as repair
import build_original_eval_rpm as rpm

class PrivatePackageSafety(unittest.TestCase):
    def test_never_packages_fedora_core_runtime_or_native_themes(self):
        for name in ['usr/lib64/libc.so.6','usr/lib64/libgtk-3.so.0','usr/bin/thunar','etc/pam.d/lightdm','etc/lightdm/lightdm.conf','usr/share/icons/Adwaita/index.theme','usr/share/fonts/truetype/ubuntu/Ubuntu.ttf']:
            self.assertFalse(rpm.selected(name),name)
        for name in ['usr/local/bin/desert-settings','usr/share/icons/DESERT-Dark/index.theme','usr/share/themes/DESERT-Dark/gtk-3.0/gtk.css','usr/share/fonts/truetype/DESERT/DESERT-Regular.ttf']:
            self.assertTrue(rpm.selected(name),name)
        self.assertFalse(rpm.selected('usr/share/icons/DESERT-Dark/icon-theme.cache'))
    def test_aliases_only_target_native_desktop_ids_not_shell_commands(self):
        for key,values in rpm.ALIASES.items():
            self.assertTrue(key.endswith('.desktop'))
            self.assertTrue(all(v.endswith('.desktop') and '/' not in v and ';' not in v for v in values))
    def test_privileged_original_helpers_not_enabled_by_default(self):
        for name in ['desert-disk-manager','desert-user-admin','desert-cleaner','desert-deb-installer','desert-builder','desert-installer']:
            self.assertNotIn(name,repair.HELPERS)
    def test_packed_helper_static_analysis_preserves_original_runtime_bytes(self):
        old=Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                meta=Path('work/compat-overlay/opt/desert-compat');meta.mkdir(parents=True)
                (meta/'runtime-provides.txt').write_text('')
                fs=Path('work/desert-desktop-full/desktop/filesystem-0');helper=fs/'usr/local/bin/desert-settings'
                helper.parent.mkdir(parents=True);original=b'\x7fELF This file is packed with the UPX executable packer';helper.write_bytes(original)
                apps=fs/'usr/share/applications';apps.mkdir(parents=True)
                (apps/'desert-settings.desktop').write_text('[Desktop Entry]\nExec=desert-settings\n')
                (apps/'desert-disk-manager.desktop').write_text('[Desktop Entry]\nExec=desert-disk-manager\n')
                def run(args,**kw):
                    if args[0]=='upx':Path(args[3]).write_bytes(b'\x7fELF UNPACKED FOR STATIC ANALYSIS ONLY')
                    class R:returncode=0;stdout=' (NEEDED) Shared library: [libgtk-3.so.0]'
                    return R()
                with patch.object(repair,'stage_desktop'),patch.object(repair.subprocess,'run',side_effect=run):repair.stage()
                runtime=Path('work/compat-overlay/usr/local/bin/desert-settings')
                self.assertEqual(runtime.read_bytes(),original)
                self.assertTrue((Path('work/compat-overlay/usr/share/applications/desert-settings.desktop')).exists())
                self.assertFalse((Path('work/compat-overlay/usr/share/applications/desert-disk-manager.desktop')).exists())
                row=json.loads((meta/'helper-manifest.json').read_text())[0]
                self.assertEqual(row['sha256'],hashlib.sha256(original).hexdigest())
                self.assertTrue(row['static_unpack_ok'])
                self.assertIn('libgtk-3.so.0()(64bit)',(meta/'runtime-provides.txt').read_text())
            finally:os.chdir(old)

if __name__=='__main__':unittest.main()
