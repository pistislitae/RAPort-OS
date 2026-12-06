import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'audit_desertos_live.py'
SPEC = importlib.util.spec_from_file_location('live_audit', SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LiveAuditSafetyTests(unittest.TestCase):
    def test_redaction(self):
        text = '/home/sample/Desktop api_key=private-value\n' + 'gh' + 'p_' + 'z' * 32
        clean = MODULE.clean_text(text, home='/home/sample')
        self.assertNotIn('private-value', clean)
        self.assertNotIn('z' * 32, clean)
        self.assertNotIn('/home/sample', clean)
        self.assertIn('[REDACTED]', clean)

    def test_json_redaction(self):
        self.assertNotIn('private-value', MODULE.clean_text('{"api_key": "private-value"}'))

    def test_user_history_and_clipboard_excluded(self):
        self.assertFalse(MODULE.permitted_user_file(Path('/home/test/.config/xfce4/clipman/history.xml')))
        self.assertFalse(MODULE.permitted_user_file(Path('/home/test/.config/xfce4/recent-items.json')))
        self.assertTrue(MODULE.permitted_user_file(Path('/home/test/.config/xfce4/panel/config.xml')))

    def test_symlink_never_copied(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            secret = root / 'sensitive.txt'
            secret.write_text('must not copy')
            alias = root / 'plugin.so'
            alias.symlink_to(secret)
            audit = MODULE.Audit(root / 'out')
            audit.add(alias, 'helpers')
            self.assertEqual(audit.files[0]['status'], 'symlink_inventory_only')
            self.assertEqual(audit.total, 0)

    def test_credential_file_excluded(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'keys.conf'
            p.write_text('private')
            audit = MODULE.Audit(Path(temp) / 'out')
            audit.add(p, 'config')
            self.assertEqual(audit.files[0]['status'], 'excluded_credential_file')

    def test_media_inventory_only(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'wallpaper.mp4'
            p.write_bytes(b'not-a-video')
            audit = MODULE.Audit(Path(temp) / 'out', assets=True)
            audit.add(p, 'wallpapers')
            self.assertEqual(audit.files[0]['status'], 'inventory_only_media')
            self.assertEqual(audit.total, 0)

    def test_copy_removes_executable_permission(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'helper.sh'
            p.write_text('#!/bin/sh\nprintf example\n')
            p.chmod(0o755)
            audit = MODULE.Audit(Path(temp) / 'out')
            audit.add(p, 'helpers')
            result = audit.root / audit.files[0]['archive_path']
            self.assertEqual(result.stat().st_mode & 0o111, 0)
            self.assertEqual(audit.files[0]['status'], 'collected')

    def test_missing_probe_does_not_install(self):
        with patch.object(MODULE, 'executable', return_value=None):
            result = MODULE.probe(['glxinfo', '-B'])
            self.assertEqual(result['status'], 'unavailable')

    def test_collected_helper_cannot_be_probed(self):
        result = MODULE.probe(['desert-theme-update'])
        self.assertEqual(result['status'], 'blocked')

    def test_budget_respected(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'config.ini'
            p.write_text('a' * 100)
            audit = MODULE.Audit(Path(temp) / 'out')
            audit.budget = 50
            audit.add(p, 'config')
            self.assertEqual(audit.files[0]['status'], 'inventory_only_total_budget')

    def test_no_implicit_feature_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            audit = MODULE.Audit(temp)
            report = MODULE.build_summary(audit, {}, {'status': 'not_requested'})
            self.assertFalse(report['fedora_test_performed'])
            self.assertFalse(report['upstream_helpers_executed'])
            self.assertEqual(report['features']['global_menu']['matching_files'], 0)


if __name__ == '__main__':
    unittest.main()
