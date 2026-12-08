# SPDX-License-Identifier: GPL-3.0-or-later
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import desert_installer_engine as eng


class GUIEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        uid = patch.object(eng.os, 'getuid', return_value=1000)
        uid.start()
        self.addCleanup(uid.stop)
        self.engine = eng.Engine(home=self.home)
        self.addCleanup(self.engine.close)

    def test_no_flatpak_or_DE_in_curated_app_requests(self):
        for _, _, packages, _ in eng.APPS:
            for name in packages:
                self.assertFalse(eng.forbidden(name), name)
                self.assertFalse(name.startswith(('com.', 'org.', 'io.')))
        self.assertIn('--setopt=install_weak_deps=False', eng.options())
        self.assertTrue(any(o.startswith('--exclude=') for o in eng.options()))

    def test_strict_dependencies_not_only_desktop_metapackages(self):
        for name in ['gnome-network-displays', 'gnome-shell', 'kdeconnectd', 'kdenlive', 'kf6-kio', 'plasma-workspace-common', 'gdm', 'sddm-wayland-plasma']:
            self.assertTrue(eng.forbidden(name), name)
        for name in ['gtk3', 'qt6-qtbase', 'xfce4-panel', 'python3-gobject']:
            self.assertFalse(eng.forbidden(name), name)

    def test_selection_unknown_and_duplicates_rejected(self):
        for ids in [['not-real'], ['wine', 'wine']]:
            with self.assertRaises(ValueError):
                eng.app_selection(ids)
        self.assertEqual(eng.app_selection([]), [])

    def test_missing_mandatory_base_blocks_before_optional_package_commands(self):
        with patch.object(self.engine, 'target'), patch.object(eng.core, 'installed_inventory', side_effect=AssertionError('Must not plan apps without Desert')):
            with self.assertRaises(RuntimeError):
                self.engine.prepare(['firefox'])
        self.assertIsNone(self.engine.prepared)
        self.assertFalse(list(self.engine.journal.directory.glob('*.command.json')))

    def test_user_theme_shadow_preserved_and_rejected(self):
        shadow = self.home / '.themes/DESERT-Dark'
        shadow.mkdir(parents=True)
        (shadow / 'user.txt').write_text('preserve')
        with self.assertRaisesRegex(RuntimeError, 'menutupi'):
            self.engine.validate_theme()
        self.assertEqual((shadow / 'user.txt').read_text(), 'preserve')

    def test_shadow_blocks_even_when_original_RPM_supplied(self):
        (self.home / '.themes/DESERT').mkdir(parents=True)
        with patch.object(self.engine, 'target'), patch.object(eng.core, 'validate_original', side_effect=AssertionError('Must stop before artifact/package commands')):
            with self.assertRaisesRegex(RuntimeError, 'menutupi'):
                self.engine.prepare(['firefox'], self.home / 'candidate.rpm')
        self.assertIsNone(self.engine.prepared)

    def test_plan_schema_and_forbidden_dependency_guard(self):
        root = self.home / 'stored'
        root.mkdir()
        file = root / 'transaction.json'
        file.write_text(json.dumps({'rpms': [{'nevra': 'tree-0:2.2.1-1.fc45.x86_64', 'action': 'Install'}]}))
        self.assertEqual(eng.inspect_transaction(root)[0]['name'], 'tree')
        for nevra, action in [('plasma-workspace-common-0:1-1.fc45.x86_64', 'Install'), ('tree-0:1-1.fc45.x86_64', 'Remove'), ('tree-0:1-1.fc45.x86_64', 'Downgrade')]:
            file.write_text(json.dumps({'rpms': [{'nevra': nevra, 'action': action}]}))
            with self.assertRaises(ValueError):
                eng.inspect_transaction(root)

    def test_unknown_stored_schema_fails_closed(self):
        root = self.home / 'stored'
        root.mkdir()
        for data in [{}, {'rpms': [None]}, {'rpms': [{'action': 'Install'}]}]:
            (root / 'transaction.json').write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                eng.inspect_transaction(root)

    def test_stored_transaction_hash_detects_edits_and_symlinks(self):
        root = self.home / 'stored'
        root.mkdir()
        (root / 'a').write_text('original')
        before = eng.tree_digest(root)
        (root / 'a').write_text('changed')
        self.assertNotEqual(before, eng.tree_digest(root))
        (root / 'link').symlink_to(root / 'a')
        with self.assertRaises(ValueError):
            eng.tree_digest(root)

    def test_apply_without_GUI_consent_not_allowed(self):
        self.engine.prepared = {'before': {}}
        with self.assertRaises(RuntimeError):
            self.engine.install(consent=False)

    def test_inventory_drift_invalidates_approval(self):
        self.engine.prepared = {'before': {}, 'stored': None}
        with patch.object(self.engine, 'target'), patch.object(eng.core, 'installed_inventory', return_value={'changed.x86_64': ['1']}):
            with self.assertRaises(RuntimeError):
                self.engine.install(consent=True)
        self.assertIsNone(self.engine.prepared)

    def test_single_replay_only_after_explicit_consent(self):
        stored = self.home / 'stored'
        stored.mkdir()
        (stored / 'transaction.json').write_text('{"rpms":[]}')
        self.engine.prepared = {'before': {}, 'stored': str(stored), 'stored_hashes': eng.tree_digest(stored), 'selected': []}
        with patch.object(self.engine, 'target'), patch.object(eng.core, 'installed_inventory', return_value={}), patch.object(self.engine, 'apply_theme', return_value={'status': 'unit_test_not_actual_theme'}), patch.object(self.engine, 'command', return_value={'returncode': 0, 'stdout': ''}) as command:
            self.engine.install(consent=True)
        self.assertEqual(command.call_count, 1)
        argv = command.call_args.args[0]
        self.assertEqual(argv[:2], ['/usr/bin/pkexec', '/usr/bin/dnf5'])
        self.assertEqual(argv.count('--assumeyes'), 1)
        self.assertIn('replay', argv)
        self.assertFalse(any(x in argv for x in ['--nogpgcheck', '--allowerasing', '--ignore-installed']))
        self.assertIsNone(self.engine.prepared)
        events = [json.loads(x) for x in (self.engine.journal.directory / 'events.jsonl').read_text().splitlines()]
        self.assertTrue(any(e['event'] == 'explicit_GUI_consent' for e in events))

    def test_desert_theme_applies_and_restores_exact_old_values(self):
        original = {(c, p): 'original-' + str(n) for n, (c, p, _) in enumerate(eng.BASE_SETTINGS)}
        values = dict(original)
        def command(argv, **kwargs):
            key = (argv[argv.index('-c') + 1], argv[argv.index('-p') + 1])
            if '-s' in argv:
                values[key] = argv[-1]
                return {'stdout': '', 'returncode': 0}
            return {'stdout': values[key] + '\n', 'returncode': 0}
        with patch.object(self.engine, 'validate_theme'), patch.object(self.engine, 'command', side_effect=command):
            self.engine.apply_theme()
            self.assertEqual(values, {(c, p): v for c, p, v in eng.BASE_SETTINGS})
            self.assertEqual(self.engine.restore_theme(self.engine.journal.directory), 3)
            self.assertEqual(values, original)
            self.assertEqual(self.engine.restore_theme(self.engine.journal.directory), 0)

    def test_theme_restore_protects_user_edits_before_any_write(self):
        entries = [{'channel': c, 'property': p, 'before': 'old', 'applied': v, 'write_started': True} for c, p, v in eng.BASE_SETTINGS]
        eng.core.write_json(self.engine.journal.directory / 'theme-backup.json', {'entries': entries})
        with patch.object(self.engine, 'command', return_value={'stdout': 'my-new-theme\n'}) as command:
            with self.assertRaises(RuntimeError):
                self.engine.restore_theme(self.engine.journal.directory)
        self.assertFalse(any('-s' in c.args[0] for c in command.call_args_list))

    def test_no_arbitrary_theme_channel_restore(self):
        entries = [{'channel': c, 'property': p, 'before': 'old', 'applied': v} for c, p, v in eng.BASE_SETTINGS]
        entries[0]['channel'] = 'xfce4-keyboard-shortcuts'
        eng.core.write_json(self.engine.journal.directory / 'theme-backup.json', {'entries': entries})
        with self.assertRaises(ValueError):
            self.engine.restore_theme(self.engine.journal.directory)

    def test_log_streams_before_process_exit(self):
        seen = []
        path = self.home / 'stream-journal'
        journal = eng.core.Journal(path, on_output=lambda key, text: seen.append((key, text, (path / '0001.command.json').exists())))
        result = journal.command([sys.executable, '-c', 'import sys,time;print("first",flush=True);time.sleep(0.1);print("last",file=sys.stderr,flush=True)'])
        self.assertEqual(result['returncode'], 0)
        self.assertTrue(any('first' in text for _, text, _ in seen))
        self.assertTrue(all(not finished for _, _, finished in seen))

    def test_GUI_source_bundle_is_reproducible_and_has_no_private_payload(self):
        import build_gui_installer_bundle as bundle
        import zipfile
        a, b = self.home / 'a.zip', self.home / 'b.zip'
        commit = 'd6ebe95c023958710c10dffe40b230cd2e2712b8'
        bundle.build(a, commit, 48110762556)
        bundle.build(b, commit, 48110762556)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as z:
            self.assertTrue(any(n.endswith('desert_installer_gui.py') for n in z.namelist()))
            self.assertFalse(any(n.endswith(('.rpm', '.sealed', '.key')) for n in z.namelist()))
            manifest = json.loads(z.read('desert-gui-installer-0.2.0/MANIFEST.json'))
            self.assertTrue(manifest['mandatory_Desert'])
            self.assertFalse(manifest['private_original_assets_included'])
            unpack = self.home / 'unpacked'
            z.extractall(unpack)
        extracted = unpack / 'desert-gui-installer-0.2.0'
        with patch.object(bundle, 'ROOT', extracted):
            c = self.home / 'rebuilt.zip'
            bundle.build(c, commit, 48110762556)
            self.assertEqual(a.read_bytes(), c.read_bytes())

    def test_GUI_does_not_load_GI_until_main(self):
        # Importing code/policy tests on a headless system is not a GUI proof.
        import desert_installer_gui
        self.assertTrue(callable(desert_installer_gui.main))


if __name__ == '__main__':
    unittest.main()
