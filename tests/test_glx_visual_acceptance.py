import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from glx_visual_acceptance import REQUIRED,assess_glx_visual
from remaining_acceptance import SETUP
class DynamicGLXGate(unittest.TestCase):
    def result(self):return {'status':'glx-visual-tests-recorded','tests':{k:{'passed':True} for k in SETUP},'glx_visual_trials':[{'variant':'test','checks':{k:True for k in REQUIRED}}]}
    def test_actual_dynamic_visual_scope_can_pass(self):self.assertTrue(assess_glx_visual(self.result())['all_glx_visual_scoped_checks_passed'])
    def test_accessible_page_change_alone_cannot_pass_stale_frame(self):
        r=self.result();r['glx_visual_trials'][0]['checks']['panel_frame_contains_actual_panel_heading']=False
        self.assertFalse(assess_glx_visual(r)['all_glx_visual_scoped_checks_passed'])
    def test_crash_missing_check_or_missing_original_identity_is_rejected(self):
        r=self.result();r['status']='failed';self.assertFalse(assess_glx_visual(r)['all_glx_visual_scoped_checks_passed'])
        r=self.result();r['glx_visual_trials'][0]['checks'].pop(next(iter(REQUIRED)));self.assertFalse(assess_glx_visual(r)['all_glx_visual_scoped_checks_passed'])
        r=self.result();r['tests'].pop('original_helper_hashes_preserved');self.assertFalse(assess_glx_visual(r)['all_glx_visual_scoped_checks_passed'])
