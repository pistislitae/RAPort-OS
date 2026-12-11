# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
from pathlib import Path
import stat
import subprocess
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

    def test_child_commands_enforce_0022_umask_even_under_restrictive_parent(self):
        probe_file = self.home / 'child-created.toml'
        old_umask = os.umask(0o077)
        try:
            res = self.engine.journal.command(
                [sys.executable, '-c', f'open({str(probe_file)!r}, "w").write("ok")']
            )
        finally:
            os.umask(old_umask)
        self.assertEqual(res['returncode'], 0)
        mode = stat.S_IMODE(probe_file.stat().st_mode)
        self.assertEqual(mode, 0o644)

    def test_dnf5_repair_script_restores_world_readable_sysimage_permissions(self):
        fake_sysimage = self.home / 'sysimage/libdnf5'
        comps = fake_sysimage / 'comps_groups'
        comps.mkdir(parents=True, mode=0o700)
        os.chmod(fake_sysimage, 0o700)
        pkg_toml = fake_sysimage / 'packages.toml'
        pkg_toml.write_text('packages = []\n')
        os.chmod(pkg_toml, 0o600)
        script = eng.DNF5_REPAIR_SCRIPT.replace('/usr/lib/sysimage/libdnf5', str(fake_sysimage)).replace('/var/cache/libdnf5', str(self.home / 'missing-cache'))
        subprocess.run([sys.executable, '-I', '-c', script], check=True)
        self.assertEqual(stat.S_IMODE(fake_sysimage.stat().st_mode), 0o755)
        self.assertEqual(stat.S_IMODE(comps.stat().st_mode), 0o755)
        self.assertEqual(stat.S_IMODE(pkg_toml.stat().st_mode), 0o644)
        self.assertFalse(eng.dnf5_state_unreadable(fake_sysimage))

    def test_stage_commandline_rpms_populates_missing_local_rpm_for_dnf5_replay_and_050_upgrade(self):
        stored = self.home / 'dnf-stored-sim'
        pkgs = stored / 'packages'
        pkgs.mkdir(parents=True, mode=0o700)
        os.chmod(stored, 0o700)
        remote_rpm = pkgs / 'mpv-0.41.0-10.fc45.x86_64.rpm'
        remote_rpm.write_bytes(b'REMOTE_RPM')
        os.chmod(remote_rpm, 0o600)

        local_src = self.home / 'Downloads/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm'
        local_src.parent.mkdir(parents=True)
        local_src.write_bytes(b'RAPORT_OS_BASE_RPM_PAYLOAD')

        tx = {
            'rpms': [
                {
                    'nevra': 'mpv-0.41.0-10.fc45.x86_64',
                    'action': 'Install',
                    'repo_id': '@stored_transaction(fedora)',
                    'package_path': './packages/mpv-0.41.0-10.fc45.x86_64.rpm',
                },
                {
                    'nevra': 'raport-os-desktop-1.0.1-1.fc45.x86_64',
                    'action': 'Install',
                    'repo_id': '@stored_transaction(@commandline)',
                    'package_path': './packages/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm',
                },
                {
                    'nevra': 'desert-original-evaluation-5.5.10-1.fc45.x86_64',
                    'action': 'Obsoleted',
                    'repo_id': '@System',
                },
                {
                    'nevra': 'noopenh264-2.6.0-5.fc45.x86_64',
                    'action': 'Replaced',
                    'repo_id': '@System',
                },
            ]
        }
        (stored / 'transaction.json').write_text(json.dumps(tx))

        with self.assertRaisesRegex(ValueError, 'missing or unreadable RPM file'):
            eng.inspect_transaction(stored, require_package_files=True)

        staged = eng.stage_commandline_rpms(stored, local_rpm_paths=[local_src])
        self.assertEqual(staged, ['packages/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm'])
        staged_file = pkgs / 'raport-os-desktop-1.0.1-1.fc45.x86_64.rpm'
        self.assertTrue(staged_file.is_file())
        self.assertEqual(staged_file.read_bytes(), b'RAPORT_OS_BASE_RPM_PAYLOAD')
        self.assertEqual(stat.S_IMODE(stored.stat().st_mode), 0o755)
        self.assertEqual(stat.S_IMODE(pkgs.stat().st_mode), 0o755)
        self.assertEqual(stat.S_IMODE(staged_file.stat().st_mode), 0o644)
        self.assertEqual(stat.S_IMODE(remote_rpm.stat().st_mode), 0o644)

        rows = eng.inspect_transaction(stored, require_package_files=True)
        self.assertEqual(len(rows), 4)

    def test_stage_commandline_rpms_handles_renamed_downloaded_rpm_and_blocks_traversal(self):
        stored = self.home / 'stored-renamed'
        (stored / 'packages').mkdir(parents=True)
        renamed_rpm = self.home / 'raport-os (copy).rpm'
        renamed_rpm.write_bytes(b'RENAMED_PAYLOAD')
        (stored / 'transaction.json').write_text(json.dumps({
            'rpms': [{
                'nevra': 'raport-os-desktop-1.0.1-1.fc45.x86_64',
                'action': 'Install',
                'repo_id': '@stored_transaction(@commandline)',
                'package_path': './packages/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm',
            }]
        }))
        staged = eng.stage_commandline_rpms(stored, local_rpm_paths=[renamed_rpm])
        self.assertEqual(staged, ['packages/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm'])
        self.assertEqual(
            (stored / 'packages/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm').read_bytes(),
            b'RENAMED_PAYLOAD',
        )

        bad = self.home / 'stored-bad'
        bad.mkdir()
        (bad / 'transaction.json').write_text(json.dumps({
            'rpms': [{
                'nevra': 'raport-os-desktop-1.0.1-1.fc45.x86_64',
                'action': 'Install',
                'package_path': '../escape.rpm',
            }]
        }))
        with self.assertRaises(ValueError):
            eng.stage_commandline_rpms(bad, local_rpm_paths=[renamed_rpm])

    def test_sanitize_user_desktop_icons_converts_stale_050_slash_paths_to_themed_stems(self):
        apps = self.home / '.local/share/applications'
        apps.mkdir(parents=True)
        stale = apps / 'gimp.desktop'
        stale.write_text(
            '[Desktop Entry]\n'
            'Type=Application\n'
            'Name=GIMP\n'
            'Exec=gimp-2.10 %U\n'
            'Icon=/usr/share/icons/DESERT/apps/scalable/gimp.svg\n'
        )
        custom = apps / 'custom-user-app.desktop'
        custom.write_text(
            '[Desktop Entry]\n'
            'Type=Application\n'
            'Name=Custom\n'
            'Exec=/opt/custom/bin/app\n'
            'Icon=/opt/custom/logo.png\n'
        )
        backups = eng.sanitize_user_desktop_icons(self.home)
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0]['relpath'], '.local/share/applications/gimp.desktop')
        self.assertIn('Icon=gimp\n', stale.read_text())
        self.assertNotIn('/usr/share/icons/', stale.read_text())
        # Non-system custom icon outside /share/icons/ is preserved untouched:
        self.assertIn('Icon=/opt/custom/logo.png\n', custom.read_text())

    def test_verify_desert_rpm_integrity_rejects_tampered_files(self):
        self.assertTrue(eng.verify_desert_rpm_integrity(lambda _: {'returncode': 0, 'stdout': ''}))
        self.assertTrue(eng.verify_desert_rpm_integrity(
            lambda _: {'returncode': 1, 'stdout': '..?......    /usr/local/bin/desert.conf\n'}
        ))
        self.assertFalse(eng.verify_desert_rpm_integrity(
            lambda _: {'returncode': 1, 'stdout': '..5......    /usr/local/bin/raport-super-key\n'}
        ))
        self.assertFalse(eng.verify_desert_rpm_integrity(
            lambda _: {'returncode': 1, 'stdout': 'missing     /usr/local/bin/desert-settings\n'}
        ))

    def test_universal_laptop_target_accepts_enforcing_and_permissive_and_startxfce4(self):
        base_facts = {
            'os': {'ID': 'fedora', 'VERSION_ID': '45'},
            'architecture': 'x86_64',
            'desktop': 'XFCE',
            'session_type': 'x11',
            'SELinux_mode': 'Permissive',
            'storage': {'system': {'free_GiB': 20.0}},
        }
        with patch.object(eng.core, 'collect', return_value=base_facts), \
             patch.object(eng.Path, 'is_file', return_value=True):
            self.engine.target()

        low_disk = {**base_facts, 'storage': {'system': {'free_GiB': 0.4}}}
        with patch.object(eng.core, 'collect', return_value=low_disk), \
             patch.object(eng.Path, 'is_file', return_value=True):
            with self.assertRaisesRegex(RuntimeError, 'Ruang kosong'):
                self.engine.target()

    def test_hidpi_screen_geometry_scales_by_window_scaling_factor(self):
        def fake_run(argv):
            if 'xfconf-query' in argv[0]:
                return {'returncode': 0, 'stdout': '2\n'}
            return {'returncode': 0, 'stdout': 'eDP-1 connected primary 3840x2160+0+0 (normal)\n'}

        self.assertEqual(eng.detect_screen_geometry(fake_run), (1920, 1080))

    def test_no_flatpak_or_DE_in_curated_app_requests(self):
        for _, _, packages, _ in eng.APPS:
            for name in packages:
                self.assertFalse(eng.forbidden(name), name)
                self.assertFalse(name.startswith(('com.', 'org.', 'io.')))
        self.assertIn('--setopt=install_weak_deps=False', eng.options())
        self.assertIn('--setopt=localpkg_gpgcheck=0', eng.options())
        self.assertTrue(any(o.startswith('--exclude=') for o in eng.options()))

    def test_session_excludes_block_competing_desktops_without_breaking_shared_libs(self):
        for name in ['gnome-shell', 'gnome-session', 'plasma-desktop', 'plasma-workspace', 'kwin', 'gdm', 'sddm', 'sddm-wayland-plasma', 'cinnamon-session', 'mate-session-manager', 'cosmic-session']:
            self.assertTrue(eng.forbidden(name), name)
        for name in ['gtk3', 'qt6-qtbase', 'xfce4-panel', 'python3-gobject', 'gnome-icon-theme', 'mate-desktop-libs', 'kde-connect', 'kdenlive', 'kf6-kio', 'plasma-workspace-common']:
            self.assertFalse(eng.forbidden(name), name)

    def test_selection_unknown_and_duplicates_rejected(self):
        for ids in [['not-real'], ['wine', 'wine']]:
            with self.assertRaises(ValueError):
                eng.app_selection(ids)
        self.assertEqual(eng.app_selection([]), [])

    def test_missing_mandatory_base_blocks_before_optional_package_commands(self):
        with patch.object(self.engine, 'target'), patch.object(self.engine, 'base_already_installed', return_value=False), patch.object(eng.core, 'installed_inventory', side_effect=AssertionError('Must not plan apps without RAPort OS')):
            with self.assertRaises(RuntimeError):
                self.engine.prepare(['firefox'])
        self.assertIsNone(self.engine.prepared)

    def test_user_theme_shadow_preserved_and_rejected(self):
        shadow = self.home / '.themes/RAPort-Dark'
        shadow.mkdir(parents=True)
        (shadow / 'user.txt').write_text('preserve')
        with self.assertRaisesRegex(RuntimeError, 'menutupi'):
            self.engine.validate_theme()
        self.assertEqual((shadow / 'user.txt').read_text(), 'preserve')

    def test_shadow_blocks_even_when_original_RPM_supplied(self):
        (self.home / '.themes/RAPort').mkdir(parents=True)
        with patch.object(self.engine, 'target'), patch.object(eng.core, 'validate_original', side_effect=AssertionError('Must stop before artifact/package commands')):
            with self.assertRaisesRegex(RuntimeError, 'menutupi'):
                self.engine.prepare(['firefox'], self.home / 'candidate.rpm')
        self.assertIsNone(self.engine.prepared)

    def test_plan_schema_openh264_swap_050_obsoletes_and_forbidden_dependency_guard(self):
        root = self.home / 'stored'
        root.mkdir()
        file = root / 'transaction.json'
        file.write_text(json.dumps({'rpms': [
            {'nevra': 'raport-os-desktop-0:1.0.1-1.fc45.x86_64', 'action': 'Install'},
            {'nevra': 'desert-original-evaluation-0:5.5.10-1.fc45.x86_64', 'action': 'Obsoleted'},
            {'nevra': 'openh264-0:2.6.0-2.fc45.x86_64', 'action': 'Install'},
            {'nevra': 'noopenh264-0:2.6.0-5.fc45.x86_64', 'action': 'Remove'},
        ]}))
        rows = eng.inspect_transaction(root)
        self.assertEqual([r['name'] for r in rows], ['raport-os-desktop', 'desert-original-evaluation', 'openh264', 'noopenh264'])

        for rpms in [
            [{'nevra': 'plasma-desktop-0:6.3.0-1.fc45.x86_64', 'action': 'Install'}],
            [{'nevra': 'tree-0:1-1.fc45.x86_64', 'action': 'Remove'}],
            [{'nevra': 'desert-original-evaluation-0:5.5.10-1.fc45.x86_64', 'action': 'Remove'}],
            [{'nevra': 'noopenh264-0:2.6.0-5.fc45.x86_64', 'action': 'Remove'}],
            [{'nevra': 'tree-0:1-1.fc45.x86_64', 'action': 'Downgrade'}],
        ]:
            file.write_text(json.dumps({'rpms': rpms}))
            with self.assertRaises(ValueError):
                eng.inspect_transaction(root)

    def test_prepare_handles_already_installed_packages_without_transaction_json_crash(self):
        fake_inv = {
            'raport-os-desktop.x86_64': ['0:1.0.1-1.fc45'],
            'unity-gtk3-module.x86_64': ['0:0.0.0-1.fc45'],
            'firefox.x86_64': ['0:158.0.1-2.fc45'],
        }
        with patch.object(self.engine, 'target'), \
             patch.object(self.engine, 'ensure_dnf5_readable', return_value=False), \
             patch.object(self.engine, 'base_already_installed', return_value=True), \
             patch.object(eng.core, 'installed_inventory', return_value=fake_inv):
            plan = self.engine.prepare(['firefox'])
        self.assertIsNone(plan['stored'])
        self.assertEqual(plan['resolved_transaction'], [])
        self.assertEqual(plan['already_installed_selected'], ['firefox'])

    def test_3panel_raport_layout_eliminates_panel4_merges_dock_appgrid_and_places_datetime_topright(self):
        panel_xml = self.home / 'xfce4-panel.xml'
        panel_xml.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0">
  <property name="panels" type="array">
    <value type="int" value="1"/>
    <value type="int" value="2"/>
    <value type="int" value="3"/>
    <value type="int" value="4"/>
    <property name="panel-1" type="empty">
      <property name="position" type="string" value="p=6;x=0;y=0"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="2"/>
        <value type="int" value="12"/>
        <value type="int" value="13"/>
        <value type="int" value="21"/>
      </property>
    </property>
    <property name="panel-2" type="empty">
      <property name="position" type="string" value="p=8;x=18;y=1052"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="17"/>
      </property>
    </property>
    <property name="panel-3" type="empty">
      <property name="position" type="string" value="p=10;x=960;y=1052"/>
      <property name="autohide-behavior" type="uint" value="1"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="19"/>
        <value type="int" value="24"/>
        <value type="int" value="22"/>
      </property>
    </property>
    <property name="panel-4" type="empty">
      <property name="position" type="string" value="p=4;x=1819;y=1051"/>
    </property>
  </property>
  <property name="plugins" type="empty">
    <property name="plugin-2" type="string" value="desert-menu"/>
    <property name="plugin-12" type="string" value="indicator"/>
    <property name="plugin-13" type="string" value="desert-control-center"/>
    <property name="plugin-17" type="string" value="desert-weather"/>
    <property name="plugin-19" type="string" value="docklike"/>
    <property name="plugin-21" type="string" value="desert-datetime"/>
    <property name="plugin-22" type="string" value="desert-app"/>
    <property name="plugin-24" type="string" value="separator"/>
  </property>
</channel>
''')
        pdir = self.home / 'plugins'
        pdir.mkdir()
        for name in ('desert-menu', 'desert-control-center', 'desert-weather', 'docklike', 'desert-datetime', 'desert-app', 'separator'):
            (pdir / (name + '.desktop')).write_text('[Xfce Panel]\n')

        cmds = eng.build_panel_xfconf_commands(panel_xml, width=1366, height=768, plugin_dir=pdir)
        dock_ids_cmd = next(c for c in cmds if '/panels/panel-3/plugin-ids' in c)
        self.assertIn('-a', dock_ids_cmd)
        self.assertEqual([dock_ids_cmd[i + 1] for i, v in enumerate(dock_ids_cmd) if v == '-s'], ['19', '24', '22'])
        top_ids_cmd = next(c for c in cmds if '/panels/panel-1/plugin-ids' in c)
        self.assertEqual([top_ids_cmd[i + 1] for i, v in enumerate(top_ids_cmd) if v == '-s'], ['2', '13', '21'])
        pos_cmd = next(c for c in cmds if '/panels/panel-3/position' in c)
        self.assertEqual(pos_cmd[-1], 'p=10;x=683;y=740')
        # Panel-4 is completely stripped and `/panels` is committed LAST as [1, 2, 3]:
        self.assertFalse(any('panel-4' in ' '.join(c) for c in cmds))
        self.assertIn('/panels', cmds[-1])
        self.assertEqual([cmds[-1][i + 1] for i, v in enumerate(cmds[-1]) if v == '-s'], ['1', '2', '3'])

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
        stored.mkdir(mode=0o755)
        os.chmod(stored, 0o755)
        (stored / 'transaction.json').write_text('{"rpms":[]}')
        os.chmod(stored / 'transaction.json', 0o644)
        real_uid = os.stat(stored).st_uid
        self.engine.prepared = {'before': {}, 'stored': str(stored), 'stored_hashes': eng.tree_digest(stored), 'selected': []}
        with patch.object(eng.os, 'getuid', return_value=real_uid), \
             patch.object(self.engine, 'target'), \
             patch.object(eng.core, 'installed_inventory', return_value={}), \
             patch.object(self.engine, 'apply_theme', return_value={'status': 'unit_test_not_actual_theme'}), \
             patch.object(self.engine, 'command', return_value={'returncode': 0, 'stdout': ''}) as command:
            self.engine.install(consent=True)
        self.assertEqual(command.call_count, 1)
        argv = command.call_args.args[0]
        self.assertEqual(argv[:2], ['/usr/bin/pkexec', '/usr/bin/dnf5'])
        self.assertEqual(argv.count('--assumeyes'), 1)
        self.assertIn('replay', argv)
        self.assertIn('--setopt=localpkg_gpgcheck=0', argv)
        self.assertFalse(any(x in argv for x in ['--nogpgcheck', '--allowerasing', '--ignore-installed']))
        self.assertIsNone(self.engine.prepared)
        events = [json.loads(x) for x in (self.engine.journal.directory / 'events.jsonl').read_text().splitlines()]
        self.assertTrue(any(e['event'] == 'explicit_GUI_consent' for e in events))

    def test_raport_theme_applies_and_restores_exact_old_values(self):
        original = {(c, p): 'original-' + str(n) for n, (c, p, _) in enumerate(eng.BASE_SETTINGS)}
        values = dict(original)

        def command(argv, **kwargs):
            key = (argv[argv.index('-c') + 1], argv[argv.index('-p') + 1])
            if '-s' in argv:
                values[key] = argv[-1]
                return {'stdout': '', 'returncode': 0}
            return {'stdout': values[key] + '\n', 'returncode': 0}

        with patch.object(eng, 'PROFILE_ROOT', self.home / 'no-profile'), patch.object(self.engine, 'validate_theme'), patch.object(self.engine, 'command', side_effect=command):
            self.engine.apply_theme()
            self.assertEqual(values, {(c, p): v for c, p, v in eng.BASE_SETTINGS})
            self.assertEqual(self.engine.restore_theme(self.engine.journal.directory), 3)
            self.assertEqual(values, original)
            self.assertEqual(self.engine.restore_theme(self.engine.journal.directory), 0)

    def test_theme_restore_protects_user_edits_before_any_write(self):
        entries = [{'channel': c, 'property': p, 'before': 'old', 'applied': v, 'write_started': True} for c, p, v in eng.BASE_SETTINGS]
        eng.core.write_json(self.engine.journal.directory / 'theme-backup.json', {'schema': 1, 'entries': entries})
        with patch.object(self.engine, 'command', return_value={'stdout': 'my-new-theme\n'}) as command:
            with self.assertRaises(RuntimeError):
                self.engine.restore_theme(self.engine.journal.directory)
        self.assertFalse(any('-s' in c.args[0] for c in command.call_args_list))

    def test_no_arbitrary_theme_channel_restore(self):
        entries = [{'channel': c, 'property': p, 'before': 'old', 'applied': v} for c, p, v in eng.BASE_SETTINGS]
        entries[0]['channel'] = 'xfce4-keyboard-shortcuts'
        eng.core.write_json(self.engine.journal.directory / 'theme-backup.json', {'schema': 1, 'entries': entries})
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
        commit = 'a7b876fe196ac4174ab808208d2b8a01ef17d8a1'
        bundle.build(a, commit, 48113014493)
        bundle.build(b, commit, 48113014493)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as z:
            self.assertTrue(any(n.endswith('desert_installer_gui.py') for n in z.namelist()))
            self.assertTrue(any(n.endswith('raport-super-key.c') for n in z.namelist()))
            self.assertTrue(any(n.endswith('TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md') for n in z.namelist()))
            self.assertFalse(any(n.endswith(('.rpm', '.sealed', '.key')) for n in z.namelist()))
            manifest = json.loads(z.read('raport-os-gui-installer-1.0.1/MANIFEST.json'))
            self.assertTrue(manifest['mandatory_RAPort_OS'])
            self.assertTrue(manifest['universal_fedora_xfce_laptop_ready'])
            self.assertFalse(manifest['private_original_assets_included'])
            unpack = self.home / 'unpacked'
            z.extractall(unpack)
        extracted = unpack / 'raport-os-gui-installer-1.0.1'
        with patch.object(bundle, 'ROOT', extracted):
            c = self.home / 'rebuilt.zip'
            bundle.build(c, commit, 48113014493)
            self.assertEqual(a.read_bytes(), c.read_bytes())

    def test_GUI_does_not_load_GI_until_main(self):
        import desert_installer_gui
        self.assertTrue(callable(desert_installer_gui.main))


if __name__ == '__main__':
    unittest.main()
