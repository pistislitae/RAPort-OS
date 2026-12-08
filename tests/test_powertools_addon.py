import importlib.util,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('powertools',ROOT/'src/powertools_addon/powertools.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class AdditivePowerTools(unittest.TestCase):
    def test_original_shell_and_layout_replacement_blocked(self):
        for key in ['shell','layouts']:
            with self.assertRaises(ValueError):m.query_plan(key)
    def test_catalogue_and_binary_do_not_claim_functional_acceptance(self):
        with patch.object(m.shutil,'which',return_value='/usr/bin/exists'):r=m.state()
        self.assertEqual(len(r['features']),33);self.assertTrue(all(x['binary_available'] for x in r['features']));self.assertTrue(all(not x['functional_acceptance'] for x in r['features']));self.assertFalse(r['original_Desert_UI_replaced']);self.assertFalse(r['all_Zorin_Winux_Pro_features_implemented'])
    def test_plan_is_read_only_mixed_DNF_Flatpak_are_not_interchanged(self):
        with patch.object(m.subprocess,'run',side_effect=AssertionError('plan must not execute')):r=m.query_plan('onlyoffice')
        self.assertTrue(r['read_only']);self.assertFalse(r['installation_executed']);self.assertIn('Flatpak',{x['ecosystem'] for x in r['requests']});self.assertIn('DNF-search',{x['ecosystem'] for x in r['requests']})
    def test_license_source_pin_and_native_Desert_preservation_are_documented(self):
        self.assertIn('GNU GENERAL PUBLIC LICENSE',(ROOT/'src/powertools_addon/LICENSE').read_text());text=(ROOT/'src/powertools_addon/NOTICE.md').read_text();self.assertIn('845a1cfe11ecfc067e7fc322e57ab3f6e2baa14b',text)
    def test_unknown_feature_not_executed(self):
        with self.assertRaises(ValueError):m.query_plan('arbitrary; command')
