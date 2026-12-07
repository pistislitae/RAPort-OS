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
    def test_unapproved_paths_and_traversal_blocked(self):
        for name in ['.ssh/key','/etc/passwd','.config/xfce4/../../.ssh/key']:
            with self.assertRaises(ValueError):m.safe_destination(Path('/home/example'),name)

if __name__=='__main__':unittest.main()
