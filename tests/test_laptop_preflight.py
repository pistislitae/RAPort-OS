"""Read-only informational report cannot authorize installation."""
import importlib.util,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('laptop_preflight',Path(__file__).resolve().parents[1]/'scripts/laptop_preflight.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ReadOnlyPreflight(unittest.TestCase):
    def test_release_allowlist_ignores_unnecessary_identifying_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'os-release';p.write_text('ID=fedora\nVERSION_ID=45\nNAME="Fedora Linux"\nEXTRA_SECRET=never_share\nVARIANT_ID=xfce\n')
            self.assertEqual(m.release(p),{'ID':'fedora','VERSION_ID':'45','NAME':'Fedora Linux','VARIANT_ID':'xfce'})
    def test_preflight_has_no_installation_authority_even_if_target_matches(self):
        with patch.object(m,'release',return_value={'ID':'fedora','VERSION_ID':'45'}),patch.object(m,'query',return_value=None),patch.object(m.platform,'machine',return_value='x86_64'),patch.dict(os.environ,{'XDG_CURRENT_DESKTOP':'XFCE','XDG_SESSION_TYPE':'x11'}):r=m.collect()
        self.assertTrue(r['all_candidate_target_facts_match']);self.assertTrue(r['read_only']);self.assertEqual(r['network_requests'],0)
        self.assertFalse(r['installation_authorized_by_this_report']);self.assertFalse(r['full_parity']);self.assertFalse(r['physical_hardware_login_and_SELinux_acceptance'])
    def test_missing_session_and_wrong_release_are_not_assumed_from_download_URL(self):
        with patch.object(m,'release',return_value={'ID':'fedora','VERSION_ID':'44'}),patch.object(m,'query',return_value=None),patch.dict(os.environ,{},clear=True):r=m.collect()
        self.assertFalse(r['all_candidate_target_facts_match']);self.assertEqual(r['session_type'],'unknown')
