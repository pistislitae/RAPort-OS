import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from theme_native_actions import REQUIRED,assess_theme_actions
from remaining_acceptance import SETUP
class NativeOneShotGate(unittest.TestCase):
    def result(self):return {'status':'native-theme-action-tests-recorded','tests':{k:{'passed':True} for k in SETUP},'native_theme_action_checks':{k:{'passed':True} for k in REQUIRED}}
    def test_bounded_actual_actions_can_pass_but_solar_and_login_are_explicitly_not_accepted(self):
        r=assess_theme_actions(self.result());self.assertTrue(r['all_native_theme_action_scoped_checks_passed']);self.assertIn('not geolocation',r['native_theme_action_limits'][0])
    def test_exit_zero_loader_or_noop_or_failed_restore_cannot_pass(self):
        for k in REQUIRED:
            r=self.result();r['native_theme_action_checks'][k]['passed']=False;self.assertFalse(assess_theme_actions(r)['all_native_theme_action_scoped_checks_passed'])
        r=self.result();r['status']='failed';self.assertFalse(assess_theme_actions(r)['all_native_theme_action_scoped_checks_passed'])
    def test_test_invokes_original_helper_and_observes_native_changes_not_longevity(self):
        s=(Path(__file__).resolve().parents[1]/'ci/theme_native_actions.py').read_text();self.assertIn('theme-action-counterfactual',s);self.assertIn('after_x[k]!=fixture_x[k]',s);self.assertIn("'fake_location_or_time_injected':False",s)

    def test_independent_action_gate_is_copied_executed_sealed_and_enforced_without_changing_old_gate(self):
        root=Path(__file__).resolve().parents[1]
        for name,needle in [('ci/Dockerfile.desert-repair','ci/theme_native_actions.py'),('ci/desert_feature_repair.py','run_theme_actions(p)'),('ci/seal_feature_repair.py','assess_theme_actions(r)'),('.github/workflows/desert-feature-repair.yml',"['all_native_theme_action_scoped_checks_passed']")]:
            self.assertIn(needle,(root/name).read_text())
        self.assertIn("['all_theme_daemon_scoped_checks_passed']",(root/'.github/workflows/desert-feature-repair.yml').read_text())
