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
    def test_original_overview_data_is_packaged_but_system_files_are_not(self):
        self.assertTrue(rpm.selected('usr/share/xfdashboard/themes/original/xfdashboard.css'))
        self.assertFalse(rpm.selected('usr/share/unknown/arbitrary.conf'))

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
                # This test isolates helper byte preservation; resource identity has a separate runtime gate.
                (meta/'settings-default-video.json').write_text('{}')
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

class AccessibilityFreshness(unittest.TestCase):
    def test_widget_scan_drains_events_and_invalidates_desktop_cache(self):
        import types
        calls=[]
        class Root:
            def clear_cache(self):calls.append('clear')
            def get_role_name(self):return 'desktop frame'
            def get_name(self):return 'test desktop'
            def get_component_iface(self):raise RuntimeError('no geometry')
            def get_child_count(self):return 0
        root=Root()
        class Context:
            def pending(self):return 'event' not in calls
            def iteration(self,block):self.assert_not_blocking=not block;calls.append('event')
        context=Context()
        atspi=types.SimpleNamespace(get_desktop=lambda _:root)
        glib=types.SimpleNamespace(MainContext=types.SimpleNamespace(default=lambda:context))
        repo=types.ModuleType('gi.repository');repo.Atspi=atspi;repo.GLib=glib
        with patch.dict(sys.modules,{'gi':types.ModuleType('gi'),'gi.repository':repo}):
            widgets=repair.Probe.__new__(repair.Probe).widgets()
        self.assertEqual(calls,['event','clear'])
        self.assertEqual(widgets[0][2],'test desktop')
    def test_native_runtime_never_accepts_original_python_libraries(self):
        for name in ['usr/lib64/libpython3.14.so.1.0','usr/lib/x86_64-linux-gnu/libpython3.14.so.1.0','usr/lib/python3.14/os.py']:
            self.assertFalse(rpm.selected(name))

class RealOriginalActions(unittest.TestCase):
    def test_button_role_is_supported_and_clicked_at_its_real_geometry(self):
        p=repair.Probe.__new__(repair.Probe);p.result={};clicks=[]
        p.widgets=lambda:[(None,'button','2',[899,595,59,56])]
        p.click=lambda x,y:clicks.append((x,y))
        self.assertTrue(p.click_named('2'));self.assertEqual(clicks,[(928.5,623)])
    def test_digit_button_never_counts_as_calculator_result(self):
        frame=(None,'frame','DESERT Calculator',[825,297,270,450])
        key=(None,'button','5',[899,534,59,56])
        display=(None,'label','0',[835,347,250,54])
        self.assertFalse(repair.calculator_display_is([frame,key,display],'5'))
        self.assertTrue(repair.calculator_display_is([frame,key,(None,'label','5',[835,347,250,54])],'5'))
        self.assertFalse(repair.calculator_display_is([key,(None,'label','5',[835,347,250,54])],'5'))

class ActualGlobalMenuAction(unittest.TestCase):
    def probe(self,tmp,action=True):
        p=repair.Probe.__new__(repair.Probe);p.out=Path(tmp);p.result={};p.test={};p.key=lambda _:None;p.click=lambda *args:None
        p.run=lambda *args,**kwargs:None
        widgets=[(None,'menu','File',[237,0,40,28])]
        if action:widgets.append((None,'menu item','New _Window',[230,35,170,28]))
        p.widgets=lambda:widgets
        return p
    def test_requires_actual_new_native_window_not_just_menu_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=self.probe(tmp)
            with patch.object(p,'thunar_window_ids',side_effect=[{'0x100'},{'0x100','0x200'}]),patch.object(repair.time,'sleep'):p.global_menu_action()
            self.assertTrue(p.test['original_global_menu_creates_real_thunar_window']['passed'])
            self.assertEqual(p.result['global_menu_action']['created_windows'],['0x200'])
        with tempfile.TemporaryDirectory() as tmp:
            p=self.probe(tmp)
            with patch.object(p,'thunar_window_ids',side_effect=[{'0x100'},{'0x100'}]),patch.object(repair.time,'sleep'):p.global_menu_action()
            self.assertFalse(p.test['original_global_menu_creates_real_thunar_window']['passed'])
    def test_missing_real_menu_action_is_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=self.probe(tmp,action=False);p.thunar_window_ids=lambda:{'0x100'}
            with patch.object(repair.time,'sleep'):p.global_menu_action()
            self.assertFalse(p.test['original_global_menu_creates_real_thunar_window']['passed'])
