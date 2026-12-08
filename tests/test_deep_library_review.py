import json,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from branding_readiness import assess_branding
from repository_exporter_actions import assess_exporter,SETUP,REQUIRED
from build_original_eval_rpm import selected
class NoPrematureBranding(unittest.TestCase):
    def test_current_bounded_passes_do_not_authorize_rename(self):
        root=Path(__file__).resolve().parents[1];j=json.loads((root/'docs/feature-acceptance-ledger.json').read_text());r=assess_branding(j)
        self.assertFalse(r['branding_change_allowed']);self.assertFalse(r['branding_change_performed']);self.assertTrue(r['blockers'])
    def test_empty_or_full_parity_boolean_alone_cannot_pass(self):
        self.assertFalse(assess_branding({})['branding_change_allowed']);self.assertFalse(assess_branding({'full_parity':True})['branding_change_allowed'])
class ActualExporterGate(unittest.TestCase):
    def test_independent_original_action_absence_and_restoration_are_all_required(self):
        r={'status':'repository-exporter-actions-recorded','tests':{k:{'passed':True} for k in SETUP},'repository_exporter_action_checks':{k:{'passed':True} for k in REQUIRED}}
        self.assertTrue(assess_exporter(r)['all_repository_exporter_action_checks_passed'])
        for key in REQUIRED:
            r['repository_exporter_action_checks'][key]['passed']=False;self.assertFalse(assess_exporter(r)['all_repository_exporter_action_checks_passed']);r['repository_exporter_action_checks'][key]['passed']=True
    def test_only_optin_exporter_trial_excludes_original_upstream_libraries_never_the_original_UI(self):
        for focus,expected in [('repository-exporter-actions-only',False),('software-fedora-only',True)]:
            with patch.dict(os.environ,{'DESERT_TEST_FOCUS':focus}):
                self.assertEqual(selected('usr/lib64/libappmenu-gtk3-parser.so.0'),expected)
                self.assertEqual(selected('usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so'),expected)
                self.assertTrue(selected('usr/lib64/xfce4/panel/plugins/libdesertglobalmenu.so'))
    def test_jpeg_inspector_never_installs_community_rpm_or_executes_library(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/inspect_jpeg8_repository_candidate.py').read_text()
        self.assertNotIn("'install'",s);self.assertNotIn('ctypes.CDLL',s);self.assertIn('--checksig',s);self.assertIn('regular_cpio_files',s)
