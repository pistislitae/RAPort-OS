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

class ThemeDaemonRetryScope(unittest.TestCase):
    def test_theme_retry_does_not_silently_accept_software_or_rerun_passed_actions(self):
        from native_extra_apps import THEME_REQUIRED,assess_theme_daemon
        r={'status':'theme-daemon-tests-recorded','tests':{k:{'passed':True} for k in SETUP},'extra_app_checks':{k:{'passed':True} for k in THEME_REQUIRED}}
        self.assertTrue(assess_theme_daemon(r)['all_theme_daemon_scoped_checks_passed'])
        self.assertFalse(assess_extra(r)['all_extra_app_scoped_checks_passed'])
        for key in THEME_REQUIRED:
            r['extra_app_checks'][key]['passed']=False;self.assertFalse(assess_theme_daemon(r)['all_theme_daemon_scoped_checks_passed']);r['extra_app_checks'][key]['passed']=True
    def test_retained_theme_actions_are_pinned_to_two_real_prior_actions(self):
        import hashlib,json
        from native_extra_apps import RETAINED_SHA256,THEME_REQUIRED
        p=Path(__file__).resolve().parents[1]/'ci/extra-retained-baseline.json';raw=p.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),RETAINED_SHA256)
        data=json.loads(raw);self.assertEqual(data['run_id'],47980471851);self.assertEqual(set(data['passed_extra_checks']),THEME_REQUIRED-{'original_theme_daemon_uses_native_python'})
        self.assertEqual(len(data['helper_hashes']),16)
    def test_real_native_ephem_build_is_hash_pinned_and_not_claimed_as_automatic_theme_pass(self):
        root=Path(__file__).resolve().parents[1];code=(root/'ci/build_native_theme_deps.py').read_text()
        self.assertIn('hashlib.sha256(data).hexdigest()!=SHA256',code);self.assertIn('--no-binary=ephem',code);self.assertIn("'original_daemon_automatic_switch_accepted':False",code)
        self.assertIn('COPY ci/build_native_theme_deps.py',(root/'ci/Dockerfile.desert-repair').read_text())
