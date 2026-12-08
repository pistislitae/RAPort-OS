import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from native_dependency_audit import classify
class HonestDependencyClassification(unittest.TestCase):
    def test_custom_original_ui_is_not_misrepresented_as_fedora_source_rebuild(self):
        self.assertIn('original-Desert',classify('/usr/lib64/xfce4/panel/plugins/libdesertapp.so',True))
        self.assertIn('original-desktop',classify('/usr/libexec/desert-original-binaries/desert-settings',True))
    def test_original_upstream_appmenu_library_is_explicit_native_replacement_backlog(self):
        self.assertEqual(classify('/usr/lib64/libappmenu-glib-translator.so',True),'original-upstream-library-needs-native-Fedora-provider-or-source-build')
        self.assertIn('needs-native-Fedora',classify('/usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so',True))
    def test_source_built_runtime_must_be_in_verified_native_manifest(self):
        self.assertEqual(classify('/opt/native/libpython.so',False,{'opt/native/libpython.so':'hash'}),'source-built-on-Fedora-runtime-hash-verified')
        self.assertEqual(classify('/usr/lib64/libgtk-3.so.0',False),'resolve-native-RPM-owner')

    def test_original_app_variants_are_not_misclassified_as_generic_ubuntu_runtime(self):
        self.assertIn('original-desktop-variant',classify('/usr/share/desert-settings/apps-blur/desert-settings',True))
        self.assertIn('review-only',classify('/opt/desert-compat/greeter-review/bindings/_screensaver.so',True))

    def test_private_native_build_is_explicitly_not_repository_package_compliance(self):
        s=(Path(__file__).resolve().parents[1]/'ci/native_dependency_audit.py').read_text()
        self.assertIn("'actual_Fedora_repository_packages_only_requirement_satisfied':False",s)
        self.assertIn('private-source-build-not-actual-Fedora-repository-package',s)
