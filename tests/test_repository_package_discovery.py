import sys,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from repository_package_discovery import search_term,fedora_providers
class RepositoryDiscovery(unittest.TestCase):
    def test_soname_search_is_not_a_guessed_package_install(self):
        self.assertEqual(search_term('libgtk-3.so.0'),'libgtk-3')
        self.assertIsNone(search_term('evil;command.so'))
        root=Path(__file__).resolve().parents[1]
        text=(root/'ci/repository_package_discovery.py').read_text()
        self.assertNotIn("'install'",text)
        self.assertIn("['apt','search','--names-only']",text)
        self.assertIn("['dnf','--cacheonly','search']",text)
        self.assertIn("'--whatprovides'",text)
    def test_only_actual_well_formed_repository_metadata_gives_candidates_not_compatibility(self):
        rows=fedora_providers('notice\ngtk3|3.24-1.fc45|x86_64|fedora|Fedora Project|gtk3-3.24-1.fc45.src.rpm\nlibfoo|1-1|x86_64|@System|Unknown|foo.src.rpm\n')
        self.assertEqual(len(rows),2);self.assertTrue(rows[0]['matches_official_Fedora_metadata']);self.assertFalse(rows[1]['matches_official_Fedora_metadata'])
    def test_search_scope_comes_from_authenticated_original_inventory_and_includes_private_build_gaps(self):
        root=Path(__file__).resolve().parents[1]
        p=json.loads((root/'docs/repository-library-discovery-plan.json').read_text())
        self.assertEqual(p['original_ELF_count'],325);self.assertEqual(len(p['sonames']),77)
        self.assertFalse(p['all_ISO_libraries_inventoried'])
        self.assertIn('python3dist(ephem)',p['extra_capabilities'])
        self.assertIn('libjpeg.so.8()(64bit)',p['extra_capabilities'])
    def test_tooling_itself_is_searched_before_install_and_no_ubuntu_runtime_is_installed_into_fedora(self):
        root=Path(__file__).resolve().parents[1];s=(root/'.github/workflows/repository-library-discovery.yml').read_text()
        self.assertLess(s.index('dnf search python3'),s.index('dnf -y install python3'))
        self.assertLess(s.index('apt search python3'),s.index('apt-get -y install python3'))
        self.assertIn('fedora:45',s);self.assertIn('ubuntu:26.04',s)

    def test_file_provider_query_error_must_not_be_reported_as_absent_package(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/repository_package_discovery.py').read_text()
        self.assertIn('metadata-query-failed-not-package-absence',s)
        self.assertIn("flags=[] if capability.startswith('/')",s)
        self.assertIn('discovery_completed_without_command_errors',s)
    def test_actual_repo_install_has_independent_search_and_metadata_verification_before_mutation(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/verify_repository_runtime.py').read_text()
        self.assertLess(s.index("['dnf','--cacheonly','search',name]"),s.index("'install',*PACKAGES"))
        self.assertIn("x[4]=='Fedora Project'",s)
        self.assertIn('all_required_modules_import_with_repository_Python314',s)
        self.assertIn('size_match_alone_is_not_original_app_acceptance',s)

    def test_ubuntu_package_owner_candidates_are_queried_by_actual_file_not_guessed_from_fedora_name(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/repository_package_discovery.py').read_text()
        self.assertIn("['apt-file','--package-only','--regexp','search'",s)
        self.assertIn('not_original_ISO_installed_package_owner_proof',s)
        self.assertIn('valid_no_provider_result',s)
        plan=json.loads((root/'docs/repository-library-discovery-plan.json').read_text())
        self.assertIn('python3.14dist(pygobject)',plan['extra_capabilities'])
    def test_base_python_abi_trial_is_selected_from_real_repo_metadata_no_foreign_version_guess(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/verify_repository_runtime.py').read_text()
        self.assertIn("r[3]=='fedora' and r[4]=='Fedora Project'",s)
        self.assertIn("['dnf','-y','downgrade',*specs]",s)
        self.assertIn('actual_Fedora_base_version_ABI_trial',s)
