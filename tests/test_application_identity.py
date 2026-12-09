import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('application_identity',Path(__file__).resolve().parents[1]/'scripts/application_identity.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ApplicationIdentity(unittest.TestCase):
    def fixture(self,base):
        home=base/'home';apps=base/'apps';icons=base/'icons';apps.mkdir();home.mkdir();(icons/'RAPort-Dark/scalable/apps').mkdir(parents=True);(icons/'hicolor/scalable/apps').mkdir(parents=True)
        (icons/'RAPort-Dark/scalable/apps/com.example.Editor.svg').write_text('<svg/>');(icons/'hicolor/scalable/apps/native-other.svg').write_text('<svg/>')
        (apps/'com.example.Editor.desktop').write_text('[Desktop Entry]\nType=Application\nName=Editor\nExec=example-editor %U\nIcon=native-editor\nStartupWMClass=ExampleEditor\nActions=New;\n[Desktop Action New]\nName=New window\nExec=example-editor --new\n')
        (apps/'other.desktop').write_text('[Desktop Entry]\nType=Application\nName=Other\nExec=other\nIcon=native-other\n')
        pin=home/'.config/xfce4/panel/docklike-1.rc';pin.parent.mkdir(parents=True);pin.write_bytes(b'[user]\r\npinned=example-editor;other;\r\niconSize=54\r\n')
        return home,apps,icons,pin
    def test_custom_identity_then_native_app_icon_never_arbitrary_generic(self):
        with tempfile.TemporaryDirectory() as t:
            home,apps,icons,pin=self.fixture(Path(t));p=m.make_plan(home,[apps],[icons]);rows={x['desktop_id']:x for x in p['applications']}
            self.assertEqual(rows['com.example.Editor.desktop']['icon_source'],'custom-theme-exact-application-identity')
            self.assertEqual(rows['com.example.Editor.desktop']['selected_icon'],'com.example.Editor')
            self.assertTrue(rows['com.example.Editor.desktop']['resolved_icon_path'].endswith('com.example.Editor.svg'))
            self.assertIn('Icon=com.example.Editor\n',p['changes']['.local/share/applications/com.example.Editor.desktop'])
            self.assertNotIn('Icon=/',p['changes']['.local/share/applications/com.example.Editor.desktop'])
            self.assertEqual(rows['other.desktop']['selected_icon'],'native-other');self.assertEqual(rows['other.desktop']['icon_source'],'native-application-icon')
            self.assertTrue(p['all_pins_resolved']);self.assertFalse(p['manual_per_app_mapping']);self.assertIn('[Desktop Action New]',p['changes']['.local/share/applications/com.example.Editor.desktop'])
    def test_missing_or_ambiguous_identity_never_chooses_first_or_generic(self):
        entries={'a.desktop':{'exec':'shared'},'b.desktop':{'exec':'shared'}}
        with patch.object(m.shutil,'which',return_value=None):self.assertIsNone(m.resolve_pin('shared',entries))
        self.assertEqual(m.choose_icon({'id':'unknown.desktop','icon':'application-x-executable'},{},{}),(None,'unresolved-no-generic-substitution'))
    def test_XDG_hidden_masks_system_and_user_wins(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);user=p/'user';system=p/'system';user.mkdir();system.mkdir()
            for d in [user,system]:(d/'a.desktop').write_text('[Desktop Entry]\nType=Application\nExec=a\nIcon=a\n')
            (user/'a.desktop').write_text('[Desktop Entry]\nType=Application\nHidden=true\n');self.assertNotIn('a.desktop',m.catalog([user,system]))
    def test_transaction_is_reversible_bytes_modes_and_actions_preserved(self):
        with tempfile.TemporaryDirectory() as t:
            home,apps,icons,pin=self.fixture(Path(t));old=pin.read_bytes();pin.chmod(0o640);p=m.make_plan(home,[apps],[icons]);m.apply(home,p)
            self.assertIn('com.example.Editor',pin.read_text());self.assertTrue((home/'.local/share/applications/com.example.Editor.desktop').exists())
            m.rollback(home);self.assertEqual(pin.read_bytes(),old);self.assertEqual(pin.stat().st_mode&0o777,0o640);self.assertFalse((home/'.local/share/applications/com.example.Editor.desktop').exists())
    def test_user_edits_and_symlink_destinations_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as t:
            home,apps,icons,pin=self.fixture(Path(t));p=m.make_plan(home,[apps],[icons]);m.apply(home,p);pin.write_text('user edit')
            with self.assertRaises(RuntimeError):m.rollback(home)
            m.rollback(home,True);p=m.make_plan(home,[apps],[icons]);dest=home/'.local/share/applications';dest.mkdir(parents=True,exist_ok=True);(dest/'com.example.Editor.desktop').symlink_to(apps/'com.example.Editor.desktop')
            with self.assertRaises(ValueError):m.apply(home,p)
    def test_shell_and_interpreter_exec_do_not_merge_unrelated_apps(self):
        for v in ['python3 /app/a.py','bash -c app','env -S python3 app','flatpak run com.example.App']:
            self.assertEqual(m.command_identity(v),'')
        self.assertEqual(m.command_identity('env FOO=bar "/opt/Example App/bin/editor" %U'),'editor')

    def test_runtime_gate_missing_identity_or_Power_Tools_check_is_never_green(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
        from application_identity_probes import REQUIRED_FOCUS_CHECKS,assess_identity
        r={'status':'repository-packaged-launchers-recorded','tests':{k:{'passed':True} for k in REQUIRED_FOCUS_CHECKS}}
        self.assertTrue(assess_identity(r)['all_application_identity_and_additive_tools_scoped_checks_passed'])
        for key in REQUIRED_FOCUS_CHECKS:
            v=r['tests'].pop(key);self.assertFalse(assess_identity(r)['all_application_identity_and_additive_tools_scoped_checks_passed']);r['tests'][key]=v

    def test_theme_inheritance_resolves_custom_parent_and_avoids_cycles(self):
        with tempfile.TemporaryDirectory() as t:
            home,apps,icons,pin=self.fixture(Path(t))
            (icons/'RAPort-Dark/index.theme').write_text('[Icon Theme]\nInherits=ParentTheme\n')
            (icons/'ParentTheme/scalable/apps').mkdir(parents=True)
            (icons/'ParentTheme/index.theme').write_text('[Icon Theme]\nInherits=RAPort-Dark,hicolor\n')
            (icons/'ParentTheme/scalable/apps/native-editor.svg').write_text('<svg/>')
            # Remove active icon so only the declared parent can satisfy the request.
            (icons/'RAPort-Dark/scalable/apps/com.example.Editor.svg').unlink()
            plan=m.make_plan(home,[apps],[icons]);row=next(x for x in plan['applications'] if x['desktop_id']=='com.example.Editor.desktop')
            self.assertIn('ParentTheme',plan['theme_inheritance']);self.assertIn('/ParentTheme/',row['resolved_icon_path']);self.assertEqual(row['selected_icon'],'native-editor')
            self.assertEqual(len(plan['theme_inheritance']),len(set(plan['theme_inheritance'])))
    def test_active_icon_precedes_inherited_higher_resolution_and_alias_is_real(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);child=root/'child';parent=root/'parent';child.mkdir();parent.mkdir();(child/'app.png').write_bytes(b'active');(parent/'app.svg').write_text('<svg/>')
            self.assertEqual(m.icon_index([child,parent])['app'],str(child/'app.png'))
            row={'id':'com.example.App.desktop','icon':'native-app','exec':'app-executable','startup_wm_class':'','identity_aliases':['legacy-app']}
            self.assertEqual(m.choose_icon(row,{'legacy-app':'/verified/theme/legacy-app.svg'},{}),('/verified/theme/legacy-app.svg','custom-theme-exact-application-identity'))
