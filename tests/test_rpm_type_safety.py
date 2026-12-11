# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression tests for the 1.0.0 upgrade failure:

    file /usr/share/icons/DESERT-Dark/apps/scalable from install of raport-os-desktop-1.0.0
    conflicts with file from package desert-original-evaluation-5.5.10

RPM never lets a path switch between directory and non-directory during an upgrade.
"""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ci'))
sys.path.insert(0, str(ROOT / 'scripts'))

import build_raport_rpm as builder  # noqa: E402
import desert_installer_engine as eng  # noqa: E402


def _tree():
    return {
        'usr': {'path': 'usr', 'mode': 0o040755, 'mtime': 1, 'data': b''},
        'usr/share': {'path': 'usr/share', 'mode': 0o040755, 'mtime': 1, 'data': b''},
        'usr/share/icons': {'path': 'usr/share/icons', 'mode': 0o040755, 'mtime': 1, 'data': b''},
        'usr/share/icons/DESERT': {'path': 'usr/share/icons/DESERT', 'mode': 0o040755, 'mtime': 1, 'data': b''},
        'usr/share/icons/DESERT/apps': {'path': 'usr/share/icons/DESERT/apps', 'mode': 0o040755, 'mtime': 1, 'data': b''},
        'usr/share/icons/DESERT/apps/scalable': {
            'path': 'usr/share/icons/DESERT/apps/scalable', 'mode': 0o040755, 'mtime': 1, 'data': b''},
        'usr/share/icons/DESERT-Dark': {'path': 'usr/share/icons/DESERT-Dark', 'mode': 0o040755, 'mtime': 1, 'data': b''},
        'usr/share/icons/DESERT-Dark/apps': {
            'path': 'usr/share/icons/DESERT-Dark/apps', 'mode': 0o040755, 'mtime': 1, 'data': b''},
        'usr/share/icons/DESERT-Dark/apps/scalable': {
            'path': 'usr/share/icons/DESERT-Dark/apps/scalable', 'mode': 0o120777, 'mtime': 1,
            'data': b'../../DESERT/apps/scalable'},
    }


class BuilderTypeSafetyTests(unittest.TestCase):
    def test_resolve_through_symlinked_ancestor(self):
        tree = _tree()
        self.assertEqual(
            builder.resolve_through_symlinks(tree, 'usr/share/icons/DESERT-Dark/apps/scalable/desert-app.svg'),
            'usr/share/icons/DESERT/apps/scalable/desert-app.svg',
        )

    def test_generated_files_follow_symlink_and_keep_it(self):
        tree = _tree()
        original = {p: r['mode'] & 0o170000 for p, r in tree.items()}
        builder.merge_entry(tree, 'usr/share/icons/DESERT-Dark/apps/scalable', 0o040755, b'', 2)
        real = builder.merge_entry(
            tree, 'usr/share/icons/DESERT-Dark/apps/scalable/desert-app.svg', 0o100644, b'<svg/>', 2)
        self.assertEqual(real, 'usr/share/icons/DESERT/apps/scalable/desert-app.svg')
        self.assertEqual(tree['usr/share/icons/DESERT-Dark/apps/scalable']['mode'], 0o120777)
        self.assertNotIn('usr/share/icons/DESERT-Dark/apps/scalable/desert-app.svg', tree)
        builder.assert_no_directory_type_changes(original, tree)

    def test_directory_over_symlink_is_rejected(self):
        tree = _tree()
        original = {p: r['mode'] & 0o170000 for p, r in tree.items()}
        tree['usr/share/icons/DESERT-Dark/apps/scalable'] = {
            'path': 'usr/share/icons/DESERT-Dark/apps/scalable', 'mode': 0o040755, 'mtime': 2, 'data': b''}
        with self.assertRaises(RuntimeError):
            builder.assert_no_directory_type_changes(original, tree)

    def test_file_over_directory_is_rejected(self):
        tree = _tree()
        with self.assertRaises(RuntimeError):
            builder.merge_entry(tree, 'usr/share/icons/DESERT/apps/scalable', 0o100644, b'x', 2)

    def test_known_symlink_matches_reported_conflict(self):
        self.assertEqual(
            builder.KNOWN_ORIGINAL_DIRECTORY_SYMLINKS['usr/share/icons/DESERT-Dark/apps/scalable'],
            '../../DESERT/apps/scalable',
        )
        self.assertEqual(builder.PACKAGE_VERSION, '1.0.1')


class InstallerPreflightTests(unittest.TestCase):
    def _runner(self, old_lines, new_lines):
        def run(argv, **_kwargs):
            out = old_lines if argv[1] == '-q' else new_lines
            return subprocess.CompletedProcess(argv, 0, stdout='\n'.join(out) + '\n', stderr='')
        return run

    def test_detects_directory_symlink_switch(self):
        old = ['40755 /usr/share/icons/DESERT-Dark/apps', '120777 /usr/share/icons/DESERT-Dark/apps/scalable']
        new = ['40755 /usr/share/icons/DESERT-Dark/apps', '40755 /usr/share/icons/DESERT-Dark/apps/scalable']
        self.assertEqual(
            eng.rpm_directory_type_conflicts('desert-original-evaluation', '/tmp/x.rpm', runner=self._runner(old, new)),
            ['/usr/share/icons/DESERT-Dark/apps/scalable'],
        )

    def test_symlink_to_file_and_identical_types_are_allowed(self):
        old = ['120777 /usr/local/bin/tool', '40755 /usr/share/icons/DESERT', '100644 /etc/a']
        new = ['100755 /usr/local/bin/tool', '40755 /usr/share/icons/DESERT', '100644 /etc/a']
        self.assertEqual(
            eng.rpm_directory_type_conflicts('desert-original-evaluation', '/tmp/x.rpm', runner=self._runner(old, new)),
            [],
        )

    def test_query_failure_is_non_fatal(self):
        def failing(argv, **_kwargs):
            return subprocess.CompletedProcess(argv, 1, stdout='', stderr='not installed')
        self.assertEqual(eng.rpm_directory_type_conflicts('x', '/tmp/x.rpm', runner=failing), [])


if __name__ == '__main__':
    unittest.main()
