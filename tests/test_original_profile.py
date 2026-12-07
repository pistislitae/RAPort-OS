import importlib.util,os,stat,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('original_profile',ROOT/'scripts/original_profile.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class ProfileRollback(unittest.TestCase):
    def fixture(self,tmp):
        home=Path(tmp)/'home';home.mkdir();source=Path(tmp)/'source';source.mkdir()
        rel='.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml'
        dst=home/rel;dst.parent.mkdir(parents=True);dst.write_text('original Fedora user profile');dst.chmod(0o640)
        src=source/rel;src.parent.mkdir(parents=True);src.write_text('<channel><property value="/home/compat/Desktop"/></channel>')
        css=source/'.config/gtk-3.0/gtk.css';css.parent.mkdir(parents=True);css.write_text('/* original Desert CSS */')
        return home,source,dst
    def test_apply_and_rollback_preserve_original_user_bytes_permissions_and_unrelated_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            home,source,dst=self.fixture(tmp);other=home/'Documents';other.mkdir();note=other/'keep.txt';note.write_text('untouched')
            result=m.apply(home,source);self.assertEqual(result['applied_files'],2)
            self.assertIn(str(home)+'/Desktop',dst.read_text())
            m.rollback(home)
            self.assertEqual(dst.read_text(),'original Fedora user profile')
            self.assertEqual(stat.S_IMODE(dst.stat().st_mode),0o640)
            self.assertFalse((home/'.config/gtk-3.0/gtk.css').exists());self.assertEqual(note.read_text(),'untouched')
    def test_changed_profile_is_not_silently_overwritten_during_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            home,source,dst=self.fixture(tmp);m.apply(home,source);dst.write_text('user made edits')
            with self.assertRaises(RuntimeError):m.rollback(home)
            self.assertEqual(dst.read_text(),'user made edits')
            m.rollback(home,force=True);self.assertEqual(dst.read_text(),'original Fedora user profile')
    def test_external_symlink_destination_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            home,source,dst=self.fixture(tmp);outside=Path(tmp)/'private';outside.write_text('never touched');dst.unlink();dst.symlink_to(outside)
            with self.assertRaises(ValueError):m.apply(home,source)
            self.assertEqual(outside.read_text(),'never touched')
    def test_second_apply_does_not_overwrite_first_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            home,source,dst=self.fixture(tmp);m.apply(home,source)
            with self.assertRaises(RuntimeError):m.apply(home,source)
            m.rollback(home);self.assertEqual(dst.read_text(),'original Fedora user profile')
    def test_state_symlinks_are_refused_even_if_target_does_not_exist(self):
        for name in ['active.json','transactions']:
            with self.subTest(name=name),tempfile.TemporaryDirectory() as tmp:
                home,source,dst=self.fixture(tmp)
                state=m.state_dir(home);outside=Path(tmp)/'must-not-be-created'
                (state/name).symlink_to(outside)
                with self.assertRaises(ValueError):m.apply(home,source)
                self.assertFalse(outside.exists());self.assertEqual(dst.read_text(),'original Fedora user profile')
    def test_force_rollback_refuses_directory_target_before_restoring_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            home,source,dst=self.fixture(tmp);m.apply(home,source)
            css=home/'.config/gtk-3.0/gtk.css';css.unlink();css.mkdir()
            with self.assertRaises(ValueError):m.rollback(home,force=True)
            self.assertIn(str(home)+'/Desktop',dst.read_text())

    def test_original_overview_tiling_corner_profiles_apply_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            home,source,dst=self.fixture(tmp)
            for name in ['xfdashboard','cortile','skippy-xd','desert-hotcorners']:
                f=source/'.config'/name/'original.rc';f.parent.mkdir(parents=True);f.write_text('unaltered original config')
            r=m.apply(home,source);self.assertEqual(r['applied_files'],6)
            for name in ['xfdashboard','cortile','skippy-xd','desert-hotcorners']:
                self.assertEqual((home/'.config'/name/'original.rc').read_text(),'unaltered original config')
            m.rollback(home)
            self.assertFalse((home/'.config/cortile/original.rc').exists())

    def test_unapproved_paths_and_traversal_blocked(self):
        for name in ['.ssh/key','/etc/passwd','.config/xfce4/../../.ssh/key','.config/desert-unknown/key','.config/cortile-backup/key']:
            with self.assertRaises(ValueError):m.safe_destination(Path('/home/example'),name)

if __name__=='__main__':unittest.main()
