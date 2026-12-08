# SPDX-License-Identifier: GPL-3.0-or-later
import argparse
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import laptop_installer as li


class FakeJournal:
    def __init__(self, directory, answers=None):
        self.directory = Path(directory)
        self.directory.mkdir(exist_ok=True)
        self.calls = []
        self.events = []
        self.answers = answers or {}

    def event(self, kind, **data):
        self.events.append((kind, data))

    def command(self, argv, **kwargs):
        self.calls.append(argv)
        key = tuple(argv)
        rc, out = self.answers.get(key, (0, ''))
        return {'id': str(len(self.calls)), 'returncode': rc, 'stdout': out}


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.uid_patch = patch.object(li.os, 'getuid', return_value=1000)
        self.uid_patch.start()
        self.addCleanup(self.uid_patch.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.home = self.root / 'home'
        self.home.mkdir()
        self.journal = FakeJournal(self.root / 'logs')

    def tearDown(self):
        self.temp.cleanup()

    def test_root_invocation_rejected_before_state_changes(self):
        args = argparse.Namespace(action='install')
        with patch.object(li.os, 'getuid', return_value=0):
            with self.assertRaises(RuntimeError):
                li.run(args, self.home)
        self.assertFalse((self.home / '.local').exists())

    def test_catalogue_names_valid_and_split(self):
        for row in li.features():
            rpms, fps = li.packages_for(row)
            self.assertEqual(len(rpms) + len(fps), len(row.get('packages', [])))
        self.assertIn('com.usebottles.bottles', li.packages_for(next(x for x in li.features() if x['id'] == 'bottles'))[1])

    def test_selection_all_is_complete_not_silent_subset(self):
        self.assertEqual(len(li.selected_ids('all')), 33)
        self.assertEqual(li.selected_ids('wine,wine'), ['wine'])
        for value in ['bad', 'wine,', '--allowerasing']:
            with self.assertRaises(ValueError):
                li.selected_ids(value)

    def test_unsafe_catalogue_name(self):
        for name in ['--nogpgcheck', 'a;rm', '../a', 'a b', 'a\n']:
            with self.assertRaises(ValueError):
                li.packages_for({'packages': [name]})

    def test_path_traversal_and_symlink_rejected(self):
        for path in ['../a', '/etc/passwd']:
            with self.assertRaises(ValueError):
                li.safe_path(self.home, path)
        (self.home / '.local').symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            li.safe_path(self.home, '.local/share/a')

    def test_rpm_multilib_inventory_and_delta(self):
        before = li.rpm_rows('a|x86_64|0:1-1\na|i686|0:1-1\nkernel|x86_64|0:1\nkernel|x86_64|0:2\n')
        after = li.rpm_rows('a|x86_64|0:2-1\nb|noarch|0:1\n')
        delta = li.inventory_delta(before, after)
        self.assertEqual(before['kernel.x86_64'], ['0:1', '0:2'])
        self.assertIn('a.i686', delta['removed'])
        self.assertIn('b.noarch', delta['added'])
        self.assertIn('a.x86_64', delta['changed'])

    def test_installed_rpm_does_not_need_network(self):
        row = li.probe_rpm(self.journal, 'wine', {'wine.x86_64': ['0:1']})
        self.assertEqual(row['status'], 'already_installed')
        self.assertEqual(self.journal.calls, [])
        self.assertFalse(row['functional_acceptance'])

    def test_exact_available_provider_not_near_match_or_other_arch(self):
        def answer(argv, **kwargs):
            return {'id': '1', 'returncode': 0, 'stdout': 'wine-devel|1|x86_64|fedora\nwine|1|aarch64|fedora\nwine|2|x86_64|updates\n'}
        self.journal.command = answer
        row = li.probe_rpm(self.journal, 'wine', {})
        self.assertEqual(row['status'], 'available')
        self.assertEqual(len(row['providers']), 1)
        self.assertEqual(row['providers'][0]['repo'], 'updates')

    def test_DNF5_queryformat_explicit_record_separator(self):
        li.probe_rpm(self.journal, 'firefox', {})
        argv = self.journal.calls[0]
        self.assertTrue(argv[argv.index('--queryformat') + 1].endswith(r'\n'))

    def test_empty_success_query_not_available(self):
        self.assertEqual(li.probe_rpm(self.journal, 'wine', {})['status'], 'unavailable')

    def test_query_error_not_missing_package(self):
        self.journal.command = lambda *a, **kw: {'id': '1', 'returncode': 1, 'stdout': ''}
        self.assertEqual(li.probe_rpm(self.journal, 'wine', {})['status'], 'query_failed')

    def test_inventory_failure_refuses_changes(self):
        self.journal.command = lambda *a, **kw: {'returncode': 1, 'stdout': ''}
        with self.assertRaises(RuntimeError):
            li.installed_inventory(self.journal)

    def test_flatpak_requires_trusted_remote(self):
        row = li.probe_flatpak(self.journal, 'com.usebottles.bottles', False, set())
        self.assertEqual(row['status'], 'blocked_no_verified_user_flathub')
        self.assertEqual(self.journal.calls, [])

    def test_flatpak_already_installed_is_not_functional_acceptance(self):
        row = li.probe_flatpak(self.journal, 'com.usebottles.bottles', False, {'com.usebottles.bottles'})
        self.assertEqual(row['status'], 'already_installed')
        self.assertFalse(row['functional_acceptance'])

    def test_wrong_remote_url_never_trusted(self):
        def command(argv, **kwargs):
            return {'returncode': 0, 'stdout': 'flathub\thttps://evil.invalid/repo/\n' if 'remotes' in argv else ''}
        self.journal.command = command
        with patch.object(li.shutil, 'which', return_value='/usr/bin/flatpak'):
            trusted, installed = li.flatpak_environment(self.journal)
        self.assertFalse(trusted)

    def test_service_shell_and_storage_packs_blocked_before_query(self):
        with patch.object(li, 'probe_rpm', side_effect=AssertionError('Unexpected query')):
            rows = li.build_plan(self.journal, list(li.BLOCKED), {}, include_addon=False)
        for row in rows:
            if row['selected']:
                self.assertEqual(row['status'], 'blocked_preserve_desktop_or_admin_review')
                self.assertFalse(row['functional_acceptance'])
        self.assertEqual(len(rows), 33)

    def test_plan_reports_every_entry_and_does_not_install(self):
        with patch.object(li, 'probe_rpm', return_value={'status': 'available', 'ecosystem': 'rpm', 'package': 'wine'}):
            rows = li.build_plan(self.journal, ['wine'], {}, include_addon=False)
        self.assertEqual(len(rows), 33)
        self.assertEqual(sum(row['selected'] for row in rows), 1)
        self.assertFalse(any('install' in a for a in self.journal.calls))

    def test_addon_runtime_is_explicit_native_dependency(self):
        with patch.object(li, 'probe_rpm', side_effect=lambda j, n, i: {'package': n, 'status': 'available', 'ecosystem': 'rpm'}):
            rows = li.build_plan(self.journal, [], {})
        addon = rows[-1]
        self.assertEqual(addon['id'], 'addon-runtime')
        self.assertTrue(addon['selected'])
        self.assertEqual([p['package'] for p in addon['packages']], ['python3-gobject', 'gtk3'])

    def test_empty_or_partial_feature_not_complete(self):
        self.assertEqual(li.feature_status({'status': 'planned', 'packages': []}), 'unavailable_or_blocked')
        self.assertEqual(li.feature_status({'status': 'planned', 'packages': [{'status': 'installed'}, {'status': 'unavailable'}]}), 'partial')
        self.assertEqual(li.feature_status({'status': 'planned', 'packages': [{'status': 'already_installed'}]}), 'providers_installed')

    def test_addon_install_backup_and_exact_restore(self):
        rel = '.local/share/applications/desert-power-tools.desktop'
        target = self.home / rel
        target.parent.mkdir(parents=True)
        target.write_bytes(b'old desktop\n')
        target.chmod(0o640)
        result = li.install_addon(self.journal, self.home)
        self.assertEqual(result['status'], 'installed')
        self.assertIn(b'candidate', target.read_bytes())
        backup = json.loads((self.journal.directory / 'local-backup.json').read_text())
        self.assertTrue(backup['complete'])
        other = FakeJournal(self.root / 'rollback')
        result = li.rollback_local(other, self.home, self.journal.directory)
        self.assertEqual(result['status'], 'local_files_restored')
        self.assertEqual(target.read_bytes(), b'old desktop\n')
        self.assertEqual(target.stat().st_mode & 0o777, 0o640)
        self.assertFalse(result['packages_removed'])
        self.assertEqual(li.rollback_local(other, self.home, self.journal.directory)['files'], 0)

    def test_addon_missing_GI_no_writes(self):
        self.journal.command = lambda *a, **kw: {'id': '1', 'returncode': 1, 'stdout': ''}
        result = li.install_addon(self.journal, self.home)
        self.assertEqual(result['status'], 'failed_missing_native_GI_GTK3')
        self.assertFalse((self.home / '.local').exists())

    def test_user_edit_blocks_entire_rollback(self):
        li.install_addon(self.journal, self.home)
        target = self.home / '.local/share/applications/desert-power-tools.desktop'
        target.write_text('user edit')
        with self.assertRaises(RuntimeError):
            li.rollback_local(FakeJournal(self.root / 'rollback'), self.home, self.journal.directory)
        self.assertTrue((self.home / li.local_destinations()[0]).exists())
        self.assertEqual(target.read_text(), 'user edit')

    def test_bad_backup_hash_blocks_entire_rollback(self):
        target = self.home / li.local_destinations()[-1]
        target.parent.mkdir(parents=True)
        target.write_text('original')
        li.install_addon(self.journal, self.home)
        backup = next(self.journal.directory.glob('*.backup'))
        backup.write_text('corrupt')
        with self.assertRaises(ValueError):
            li.rollback_local(FakeJournal(self.root / 'rollback'), self.home, self.journal.directory)
        self.assertIn('candidate', target.read_text())

    def test_destination_symlink_no_writes(self):
        (self.home / '.local').symlink_to(self.root)
        with self.assertRaises(ValueError):
            li.install_addon(self.journal, self.home)
        self.assertFalse((self.root / 'share').exists())

    def test_desktop_exec_escapes_special_characters(self):
        quoted = li.desktop_quote('/home/a b/"$`%/test')
        self.assertIn('%%', quoted)
        self.assertIn('\\"', quoted)
        self.assertIn('\\$', quoted)
        with self.assertRaises(ValueError):
            li.desktop_quote('/home/a\nb')

    def test_original_absent_reported_not_installed(self):
        r = li.install_original(self.journal, None, {})
        self.assertEqual(r['status'], 'not_supplied_private_artifact')
        self.assertFalse(r['desktop_transformation_performed'])

    def test_wrong_original_hash_no_command_or_privilege(self):
        p = self.root / 'fake.rpm'
        p.write_text('not an rpm')
        with self.assertRaises(ValueError):
            li.install_original(self.journal, p, {})
        self.assertEqual(self.journal.calls, [])

    def test_install_exit0_without_actual_package_is_failure(self):
        report = {'status': 'installing', 'features': [{'id': 'wine', 'status': 'planned', 'packages': [{'ecosystem': 'rpm', 'package': 'wine', 'status': 'available'}]}]}
        with patch.object(li, 'installed_inventory', return_value={}), patch.object(li.Path, 'is_file', return_value=True):
            li.install_providers(self.journal, report, self.home, False)
        pkg = report['features'][0]['packages'][0]
        self.assertEqual(pkg['status'], 'failed_or_cancelled')
        self.assertFalse(pkg['package_present_after'])
        call = self.journal.calls[0]
        self.assertEqual(call[:2], ['/usr/bin/pkexec', '/usr/bin/dnf'])
        self.assertFalse(any(v in call for v in ['-y', '--nogpgcheck', '--allowerasing', '--allow-downgrade']))

    def test_install_real_inventory_verification_and_delta(self):
        report = {'status': 'installing', 'features': [{'id': 'wine', 'status': 'planned', 'packages': [{'ecosystem': 'rpm', 'package': 'wine', 'status': 'available'}]}]}
        with patch.object(li, 'installed_inventory', side_effect=[{}, {'wine.x86_64': ['0:1'], 'dep.noarch': ['0:2']}]), patch.object(li.Path, 'is_file', return_value=True):
            li.install_providers(self.journal, report, self.home, False)
        self.assertEqual(report['features'][0]['status'], 'providers_installed')
        delta = json.loads((self.journal.directory / '1.rpm-delta.json').read_text())
        self.assertIn('dep.noarch', delta['added'])
        self.assertFalse(report['features'][0]['packages'][0]['functional_acceptance'])

    def test_cancelled_transaction_even_if_package_present_not_success(self):
        self.journal.command = lambda *a, **kw: {'id': '1', 'returncode': 126, 'stdout': ''}
        report = {'status': 'installing', 'features': [{'id': 'wine', 'status': 'planned', 'packages': [{'ecosystem': 'rpm', 'package': 'wine', 'status': 'available'}]}]}
        with patch.object(li, 'installed_inventory', return_value={'wine.x86_64': ['1']}), patch.object(li.Path, 'is_file', return_value=True):
            li.install_providers(self.journal, report, self.home, False)
        self.assertEqual(report['features'][0]['packages'][0]['status'], 'failed_or_cancelled')

    def test_journal_actual_subprocess_stdout_stderr_and_failure(self):
        j = li.Journal(self.root / 'actual-journal')
        result = j.command([sys.executable, '-c', 'import sys;print("out");print("err",file=sys.stderr);sys.exit(7)'])
        self.assertEqual(result['returncode'], 7)
        self.assertEqual(result['stdout'].strip(), 'out')
        self.assertEqual((j.directory / result['stderr_file']).read_text().strip(), 'err')
        events = [json.loads(line) for line in (j.directory / 'events.jsonl').read_text().splitlines()]
        self.assertEqual(events[-1]['event'], 'command_finished')
        self.assertEqual(events[-1]['returncode'], 7)

    def test_journal_missing_command_logged(self):
        j = li.Journal(self.root / 'missing-journal')
        result = j.command(['/definitely/missing/command'])
        self.assertIn('error', result)
        self.assertIsNone(result['returncode'])
        self.assertTrue((j.directory / '0001.command.json').exists())

    def test_journal_timeout_logged(self):
        j = li.Journal(self.root / 'timeout-journal')
        result = j.command([sys.executable, '-c', 'import time;time.sleep(5)'], timeout=0.01)
        self.assertIn('error', result)
        self.assertIsNotNone(result['returncode'])

    def test_target_mismatch_fails_with_report_before_package_commands(self):
        args = argparse.Namespace(action='install', features='wine', flatpak=False, skip_addon=True, original_rpm=None, run=None)
        with patch.object(li, 'collect', return_value={'all_candidate_target_facts_match': False}), contextlib.redirect_stdout(io.StringIO()):
            path, code = li.run(args, self.home)
        self.assertEqual(code, 2)
        report = json.loads((path / 'report.json').read_text())
        self.assertEqual(report['status'], 'failed')
        self.assertEqual(list(path.glob('*.command.json')), [])
        self.assertFalse(report['logs_uploaded'])

    def test_selinux_not_enforcing_stops_before_package_commands(self):
        args = argparse.Namespace(action='install', features='wine', flatpak=False, skip_addon=True, original_rpm=None, run=None)
        with patch.object(li, 'collect', return_value={'all_candidate_target_facts_match': True, 'SELinux_mode': 'Permissive'}), contextlib.redirect_stdout(io.StringIO()):
            path, code = li.run(args, self.home)
        self.assertEqual(code, 2)
        self.assertIn('Enforcing', json.loads((path / 'report.json').read_text())['error'])
        self.assertFalse(list(path.glob('*.command.json')))

    def test_cancellation_persists_report_no_package_install(self):
        args = argparse.Namespace(action='install', features='wine', flatpak=False, skip_addon=True, original_rpm=None, run=None)
        with patch.object(li, 'collect', return_value={'all_candidate_target_facts_match': True, 'SELinux_mode': 'Enforcing'}), patch.object(li, 'installed_inventory', return_value={}), patch.object(li, 'build_plan', return_value=[]), patch('builtins.input', return_value='no'), patch.object(li, 'install_providers', side_effect=AssertionError('Must not install')), contextlib.redirect_stdout(io.StringIO()):
            path, code = li.run(args, self.home)
        self.assertEqual(code, 2)
        self.assertEqual(json.loads((path / 'report.json').read_text())['status'], 'cancelled_no_installation')
        self.assertTrue((path / 'rpm-delta.json').exists())

    def test_package_failure_does_not_hide_later_results(self):
        def command(argv, **kw):
            self.journal.calls.append(argv)
            return {'id': str(len(self.journal.calls)), 'returncode': 1 if argv[-1] == 'wine' else 0, 'stdout': ''}
        self.journal.command = command
        report = {'status': 'installing', 'features': [{'id': 'wine', 'status': 'planned', 'packages': [
            {'ecosystem': 'rpm', 'package': 'wine', 'status': 'available'},
            {'ecosystem': 'rpm', 'package': 'cabextract', 'status': 'available'}]}]}
        with patch.object(li, 'installed_inventory', side_effect=[{}, {}, {}, {'cabextract.x86_64': ['1']}]), patch.object(li.Path, 'is_file', return_value=True):
            li.install_providers(self.journal, report, self.home, False)
        self.assertEqual([p['status'] for p in report['features'][0]['packages']], ['failed_or_cancelled', 'installed'])
        self.assertEqual(report['features'][0]['status'], 'partial')

    def test_transaction_uncertainty_stops_further_changes(self):
        self.journal.command = lambda *a, **kw: {'id': '1', 'returncode': None, 'stdout': '', 'error': 'timeout', 'process_termination_unconfirmed': True}
        report = {'status': 'installing', 'features': [{'id': 'wine', 'status': 'planned', 'packages': [
            {'ecosystem': 'rpm', 'package': 'wine', 'status': 'available'},
            {'ecosystem': 'rpm', 'package': 'cabextract', 'status': 'available'}]}]}
        with patch.object(li, 'installed_inventory', return_value={}), patch.object(li.Path, 'is_file', return_value=True):
            with self.assertRaises(RuntimeError):
                li.install_providers(self.journal, report, self.home, False)
        self.assertEqual(report['features'][0]['packages'][0]['status'], 'transaction_uncertain_inspect_before_retry')
        self.assertEqual(report['features'][0]['packages'][1]['status'], 'available')

    def test_interrupted_local_write_can_be_rolled_back(self):
        actual_atomic = li.atomic
        def interrupted(path, data, mode=0o600):
            if str(path).startswith(str(self.home)) and str(path).endswith('features.json'):
                raise OSError('simulated disk error before this file')
            return actual_atomic(path, data, mode)
        with patch.object(li, 'atomic', side_effect=interrupted):
            with self.assertRaises(OSError):
                li.install_addon(self.journal, self.home)
        manifest = json.loads((self.journal.directory / 'local-backup.json').read_text())
        self.assertFalse(manifest['complete'])
        result = li.rollback_local(FakeJournal(self.root / 'rollback'), self.home, self.journal.directory)
        self.assertEqual(result['files'], 1)
        self.assertFalse((self.home / li.local_destinations()[0]).exists())

    def test_concurrent_run_lock_refuses_second_installer(self):
        base = self.home / '.local/state/desert-laptop-installer'
        base.mkdir(parents=True)
        with (base / 'installer.lock').open('a') as handle:
            li.fcntl.flock(handle, li.fcntl.LOCK_EX | li.fcntl.LOCK_NB)
            with self.assertRaises(BlockingIOError):
                li.run(argparse.Namespace(action='plan'), self.home)
        self.assertEqual(list(base.glob('*/report.json')), [])

    def test_corrupt_manifest_cannot_restore_outside_addon(self):
        li.write_json(self.journal.directory / 'local-backup.json', {'version': li.VERSION, 'files': [{'path': '.ssh/authorized_keys'}]})
        with self.assertRaises(ValueError):
            li.rollback_local(FakeJournal(self.root / 'rollback'), self.home, self.journal.directory)
        self.assertFalse((self.home / '.ssh').exists())

    def test_main_returns_failure_when_final_inventory_failed(self):
        out = self.root / 'run'
        out.mkdir()
        li.write_json(out / 'report.json', {'status': 'selected_providers_complete_not_full_desktop', 'final_inventory_error': 'RPM query failed'})
        with patch.object(sys, 'argv', ['installer', 'install']), patch.object(li, 'run', return_value=(out, 0)):
            self.assertEqual(li.main(), 2)

    def test_source_has_no_security_bypass_or_shell_execution(self):
        code = (ROOT / 'scripts/laptop_installer.py').read_text()
        self.assertNotIn('shell=True', code)
        self.assertNotIn('setenforce', code)
        self.assertNotIn('remote-add', '\n'.join(line for line in code.splitlines() if not line.lstrip().startswith('#') and 'help=' not in line))
        self.assertNotIn('sudo ', code)


if __name__ == '__main__':
    unittest.main()
