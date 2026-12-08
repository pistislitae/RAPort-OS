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
