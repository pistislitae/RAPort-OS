import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from feature_acceptance import assess,REQUIRED_CHECKS

class FailClosedOriginalAcceptance(unittest.TestCase):
    def complete(self):return {'status':'scoped-functional-tests-recorded','tests':{key:{'passed':True} for key in REQUIRED_CHECKS}}
    def test_every_literal_runtime_check_is_in_contract(self):
        import ast
        tree=ast.parse((Path(__file__).resolve().parents[1]/'ci/desert_feature_repair.py').read_text())
        literal={n.args[0].value for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='check' and n.args and isinstance(n.args[0],ast.Constant)}
        from repository_exporter_actions import SETUP as REPOSITORY_EXPORTER_SETUP
        self.assertTrue(literal <= REQUIRED_CHECKS | REPOSITORY_EXPORTER_SETUP | {"automatic_application_identity_plan_applied"})
        self.assertNotIn('repository_gtk_exporter_module_present',REQUIRED_CHECKS)
        self.assertEqual(len(REQUIRED_CHECKS),45)
    def test_completed_full_contract_can_pass(self):
        r=assess(self.complete());self.assertTrue(r['all_scoped_checks_passed']);self.assertEqual(r['required_check_count'],45)
    def test_crashed_run_with_all_recorded_checks_true_is_never_green(self):
        r=self.complete();r['status']='failed';r['all_scoped_checks_passed']=True
        self.assertFalse(assess(r)['all_scoped_checks_passed'])
    def test_missing_tests_are_not_assumed_passed(self):
        r=self.complete();del r['tests']['original_video_wallpaper_playback']
        a=assess(r);self.assertFalse(a['all_scoped_checks_passed']);self.assertIn('original_video_wallpaper_playback',a['missing_required_checks'])
    def test_any_real_failure_or_unexpected_extra_failure_is_rejected(self):
        for key in ['original_settings_panel_height_changes_real_xfconf','extra']:
            r=self.complete();r['tests'][key]={'passed':False};self.assertFalse(assess(r)['all_scoped_checks_passed'])

    def test_retained_receipt_is_pinned_and_has_exact_remaining_failure(self):
        import json
        from feature_acceptance import retain_validated_passes
        path=Path(__file__).resolve().parents[1]/'ci/validated-baseline.json'
        b=json.loads(path.read_text());helpers=[{'name':k,'sha256':v} for k,v in b['helper_hashes'].items()]
        r={'mode':'picom-xrender','tests':{'original_settings_page_video_wallpapers':{'passed':False}}}
        self.assertEqual(retain_validated_passes(r,path,helpers),44)
        self.assertFalse(r['tests']['original_settings_page_video_wallpapers']['passed'])
        self.assertEqual(len(r['tests']),45)
        self.assertTrue(r['retained_evidence']['not_a_fresh_rerun'])
    def test_changed_helpers_cannot_reuse_prior_passes(self):
        from feature_acceptance import retain_validated_passes
        path=Path(__file__).resolve().parents[1]/'ci/validated-baseline.json'
        with self.assertRaises(RuntimeError):retain_validated_passes({'mode':'xfwm','tests':{}},path,[])
