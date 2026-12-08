import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from remaining_acceptance import REQUIRED,SETUP,assess_remaining
from remaining_original_probes import tiled
class RemainingContract(unittest.TestCase):
    def complete(self):return {'status':'remaining-tests-recorded','tests':{k:{'passed':True} for k in SETUP},'remaining_feature_tests':{k:{'passed':True} for k in REQUIRED}}
    def test_complete_independent_scope_can_pass(self):self.assertTrue(assess_remaining(self.complete())['all_remaining_scoped_checks_passed'])
    def test_missing_never_counts_as_pass(self):
        r=self.complete();r['remaining_feature_tests'].pop(next(iter(REQUIRED)))
        self.assertFalse(assess_remaining(r)['all_remaining_scoped_checks_passed'])
    def test_failed_extra_or_crashed_is_not_green(self):
        r=self.complete();r['remaining_feature_tests']['extra']={'passed':False}
        self.assertFalse(assess_remaining(r)['all_remaining_scoped_checks_passed'])
        r=self.complete();r['status']='failed'
        self.assertFalse(assess_remaining(r)['all_remaining_scoped_checks_passed'])
    def test_tiling_requires_large_distinct_nonoverlapping_actual_rectangles(self):
        self.assertTrue(tiled({'a':[0,28,950,1000],'b':[960,28,950,1000]}))
        self.assertFalse(tiled({'a':[300,200,600,500],'b':[420,300,600,500]}))
        self.assertFalse(tiled({'a':[0,0,1920,1080]}))
        self.assertFalse(tiled({'a':[0,0,100,100],'b':[200,200,100,100]}))

    def test_original_component_identity_and_setup_cannot_be_skipped(self):
        r=self.complete();r['tests'].pop('original_helper_hashes_preserved')
        self.assertFalse(assess_remaining(r)['all_remaining_scoped_checks_passed'])
        r=self.complete();r['tests']['original_helper_hashes_preserved']['passed']=False
        self.assertFalse(assess_remaining(r)['all_remaining_scoped_checks_passed'])
