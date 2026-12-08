import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from software_fedora_probes import REQUIRED,assess_software
from remaining_acceptance import SETUP
class NativeSoftwareGate(unittest.TestCase):
    def result(self):return {'status':'software-fedora-tests-recorded','tests':{k:{'passed':True} for k in SETUP},'software_fedora_checks':{k:{'passed':True} for k in REQUIRED}}
    def test_bounded_native_queries_and_actual_original_search_can_pass(self):
        r=assess_software(self.result());self.assertTrue(r['all_software_fedora_scoped_checks_passed']);self.assertIn('NOT accepted',r['software_fedora_scope_limits'][0])
    def test_loader_only_crash_missing_or_no_actual_native_result_rejected(self):
        for key in REQUIRED:
            r=self.result();r['software_fedora_checks'][key]['passed']=False;self.assertFalse(assess_software(r)['all_software_fedora_scoped_checks_passed'])
        r=self.result();r['status']='failed';self.assertFalse(assess_software(r)['all_software_fedora_scoped_checks_passed'])
        r=self.result();r['tests'].pop(next(iter(SETUP)));self.assertFalse(assess_software(r)['all_software_fedora_scoped_checks_passed'])
    def test_native_modules_sources_and_transaction_evidence_are_packaged(self):
        root=Path(__file__).resolve().parents[1];docker=(root/'ci/Dockerfile.desert-repair').read_text();self.assertIn('COPY src/fedora_package_backend.py',docker)
        ignore=(root/'ci/Dockerfile.desert-repair.dockerignore').read_text()
        for allowed in ['!src/fedora_package_backend.py','!src/fedora_software_api/','!src/fedora_software_api/**']:self.assertIn(allowed,ignore)
        for name in ['package_fedora_backend.py','test_native_fedora_backend.py','software_fedora_probes.py']:self.assertIn('ci/'+name,docker)
        workflow=(root/'.github/workflows/desert-feature-repair.yml').read_text();self.assertIn('all_native_transaction_checks_passed',workflow);self.assertIn('software-fedora-only',workflow)
