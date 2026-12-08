import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from native_extra_apps import REQUIRED,assess_extra
from remaining_acceptance import SETUP
class ExtraScope(unittest.TestCase):
    def result(self):return {'status':'extra-app-tests-recorded','tests':{k:{'passed':True} for k in SETUP},'extra_app_checks':{k:{'passed':True} for k in REQUIRED}}
    def test_limited_scope_can_pass_without_claiming_backend_or_accent(self):
        r=assess_extra(self.result());self.assertTrue(r['all_extra_app_scoped_checks_passed']);self.assertIn('NOT package catalog',r['extra_apps_scope_limits'][0])
    def test_missing_action_abi_setup_crash_and_loader_only_cannot_pass(self):
        for name in REQUIRED:
            r=self.result();r['extra_app_checks'][name]['passed']=False;self.assertFalse(assess_extra(r)['all_extra_app_scoped_checks_passed'])
        r=self.result();r['status']='failed';self.assertFalse(assess_extra(r)['all_extra_app_scoped_checks_passed'])
        r=self.result();r['tests'].pop(next(iter(SETUP)));self.assertFalse(assess_extra(r)['all_extra_app_scoped_checks_passed'])
        r=self.result();r['extra_app_checks'].pop(next(iter(REQUIRED)));self.assertFalse(assess_extra(r)['all_extra_app_scoped_checks_passed'])
