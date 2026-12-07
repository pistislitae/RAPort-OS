import importlib.util,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('verify_original_rpm',ROOT/'ci/verify_original_rpm.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class NativeSharedRollback(unittest.TestCase):
    def test_preserves_identical_preexisting_native_file_but_requires_new_file_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            native=Path(tmp)/'native';native.write_text('unchanged Fedora bytes');new=Path(tmp)/'new'
            before={str(native):m.fingerprint(native)}
            self.assertEqual(m.assert_rollback_inventory([str(native),str(new)],before),1)
            new.write_text('left behind')
            with self.assertRaises(AssertionError):m.assert_rollback_inventory([str(native),str(new)],before)
    def test_deleting_or_modifying_native_file_never_counts_as_rollback_success(self):
        for action in ['modify','delete']:
            with self.subTest(action=action),tempfile.TemporaryDirectory() as tmp:
                native=Path(tmp)/'native';native.write_text('native original');before={str(native):m.fingerprint(native)}
                if action=='modify':native.write_text('changed')
                else:native.unlink()
                with self.assertRaises(AssertionError):m.assert_rollback_inventory([str(native)],before)
    def test_dangling_new_symlink_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            link=Path(tmp)/'newlink';link.symlink_to('absent')
            with self.assertRaises(AssertionError):m.assert_rollback_inventory([str(link)],{})
