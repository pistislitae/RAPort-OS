# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_laptop_candidate_bundle as bundle


class BundleTests(unittest.TestCase):
    def test_reproducible_source_only_archive_and_every_checksum(self):
        with tempfile.TemporaryDirectory() as temp:
            a = Path(temp) / 'a.zip'
            b = Path(temp) / 'b.zip'
            commit = '22f267c5a18d093731260be2e28a04bf836687c2'
            bundle.build(a, commit, 48102643876)
            bundle.build(b, commit, 48102643876)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as archive:
                prefix = 'desert-laptop-candidate-0.1.0/'
                manifest = json.loads(archive.read(prefix + 'MANIFEST.json'))
                self.assertFalse(manifest['private_assets_bundled'])
                self.assertFalse(manifest['full_desktop'])
                for name, row in manifest['files'].items():
                    raw = archive.read(prefix + name)
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), row['SHA256'])
                for name in archive.namelist():
                    self.assertNotIn('..', Path(name).parts)
                    self.assertNotIn(Path(name).suffix, {'.rpm', '.sealed', '.iso', '.key'})
                self.assertIn(prefix + 'scripts/laptop_installer.py', archive.namelist())
                self.assertIn(prefix + 'src/powertools_addon/desert-power-tools.svg', archive.namelist())

    def test_bad_source_commit_or_output_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                bundle.build(Path(temp) / 'x.zip', 'not-a-commit', 48102643876)
            with self.assertRaises(ValueError):
                bundle.build(ROOT / 'bad.zip', '22f267c5a18d093731260be2e28a04bf836687c2', 48102643876)


if __name__ == '__main__':
    unittest.main()
