import json,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from branding_readiness import assess_branding
from repository_exporter_actions import assess_exporter,SETUP,REQUIRED
from build_original_eval_rpm import selected
class NoPrematureBranding(unittest.TestCase):
    def test_current_bounded_passes_do_not_authorize_rename(self):
        root=Path(__file__).resolve().parents[1];j=json.loads((root/'docs/feature-acceptance-ledger.json').read_text());r=assess_branding(j)
        self.assertFalse(r['branding_change_allowed']);self.assertFalse(r['branding_change_performed']);self.assertTrue(r['blockers'])
    def test_empty_or_full_parity_boolean_alone_cannot_pass(self):
        self.assertFalse(assess_branding({})['branding_change_allowed']);self.assertFalse(assess_branding({'full_parity':True})['branding_change_allowed'])
class ActualExporterGate(unittest.TestCase):
    def test_independent_original_action_absence_and_restoration_are_all_required(self):
        r={'status':'repository-exporter-actions-recorded','tests':{k:{'passed':True} for k in SETUP},'repository_exporter_action_checks':{k:{'passed':True} for k in REQUIRED}}
        self.assertTrue(assess_exporter(r)['all_repository_exporter_action_checks_passed'])
        for key in REQUIRED:
            r['repository_exporter_action_checks'][key]['passed']=False;self.assertFalse(assess_exporter(r)['all_repository_exporter_action_checks_passed']);r['repository_exporter_action_checks'][key]['passed']=True
    def test_only_optin_exporter_trial_excludes_original_upstream_libraries_never_the_original_UI(self):
        for focus,expected in [('repository-exporter-actions-only',False),('software-fedora-only',True)]:
            with patch.dict(os.environ,{'DESERT_TEST_FOCUS':focus}):
                self.assertEqual(selected('usr/lib64/libappmenu-gtk3-parser.so.0'),expected)
                self.assertEqual(selected('usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so'),expected)
                self.assertTrue(selected('usr/lib64/xfce4/panel/plugins/libdesertglobalmenu.so'))
    def test_jpeg_inspector_never_installs_community_rpm_or_executes_library(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/inspect_jpeg8_repository_candidate.py').read_text()
        self.assertNotIn("'install'",s);self.assertNotIn('ctypes.CDLL',s);self.assertIn('--checksig',s);self.assertIn('regular_cpio_files',s)

class SafeStaticRPMExtraction(unittest.TestCase):
    def archive(self,name,mode=0o100644,body=b'example'):
        name=name.encode()+b'\0';fields=[0,mode,0,0,1,0,len(body),0,0,0,0,len(name),0]
        data=b'070701'+b''.join(('%08x'%x).encode() for x in fields)+name
        data+=b'\0'*((-len(data))%4);data+=body;data+=b'\0'*((-len(data))%4)
        return data
    def test_static_payload_is_never_extracted_with_paths_or_symlinks(self):
        from inspect_jpeg8_repository_candidate import regular_cpio_files
        self.assertEqual(list(regular_cpio_files(self.archive('./usr/lib64/example.so'))),[('./usr/lib64/example.so',b'example')])
        self.assertEqual(list(regular_cpio_files(self.archive('symlink',0o120777,b'../../escape'))),[])
        for name in ['/etc/escape','../../escape']:
            with self.assertRaises(ValueError):list(regular_cpio_files(self.archive(name)))
    def test_source_patch_and_signature_review_cannot_be_replaced_by_matching_soname(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/inspect_jpeg8_repository_candidate.py').read_text()
        self.assertIn('source_RPM_sha256_verified',s);self.assertIn('actual_source_RPM_spec_patch_review',s)
        self.assertIn("'original_application_accepted':False",s)

class ExporterVisualContract(unittest.TestCase):
    def test_missing_visual_evidence_never_inherits_original_action_pass(self):
        from repository_exporter_actions import assess_visual,VISUAL_REQUIRED
        r={'status':'repository-exporter-actions-recorded','tests':{k:{'passed':True} for k in SETUP},'repository_exporter_action_checks':{k:{'passed':True} for k in REQUIRED}}
        self.assertFalse(assess_visual(r)['all_repository_exporter_visual_checks_passed'])
        r['repository_exporter_visual_checks']={k:{'passed':True} for k in VISUAL_REQUIRED}
        self.assertTrue(assess_visual(r)['all_repository_exporter_visual_checks_passed'])
        for key in VISUAL_REQUIRED:
            r['repository_exporter_visual_checks'][key]['passed']=False
            self.assertFalse(assess_visual(r)['all_repository_exporter_visual_checks_passed'])
            r['repository_exporter_visual_checks'][key]['passed']=True
    def test_software_no_type_to_nowhere_search_success(self):
        import inspect,software_fedora_probes
        s=inspect.getsource(software_fedora_probes.run_software)
        self.assertNotIn("probe.key('ctrl+f')",s)
        self.assertIn('reveal_original_search',s)
        self.assertNotIn('entered=True\n    time.sleep',s)

class JpegExactStaticContract(unittest.TestCase):
    def sample(self):
        from compare_jpeg8_symbol_contract import EXPECTED_SKIPPY_SHA256
        original=[{'name':'skippy-xd','sha256':EXPECTED_SKIPPY_SHA256,'packed':False,'undefined_dynamic_symbols':[' 3: 0000000000000000 0 FUNC GLOBAL DEFAULT UND jpeg_std_error@LIBJPEG_8.0 (2)']}]
        candidate={'signature_against_repository_supplied_key_passed':True,'RPM_sha256_verified':'verified-test-fixture','actual_RPM_library_inspection':[{'actual_SONAME8':True,'actual_LIBJPEG_8_0_version_definition':True,'exported_jpeg_symbols':[' 25: 0000000000001000 20 FUNC GLOBAL DEFAULT 12 jpeg_std_error@@LIBJPEG_8.0']}]}
        return original,candidate
    def test_exact_versions_pass_static_only_not_action_or_security(self):
        from compare_jpeg8_symbol_contract import compare
        r=compare(*self.sample());self.assertTrue(r['static_symbol_contract_satisfied'])
        for k in ['original_decode_and_overview_actions_accepted','official_Fedora_repository_compliance','security_acceptance']:self.assertFalse(r[k])
    def test_matching_name_wrong_version_fails(self):
        from compare_jpeg8_symbol_contract import compare
        a,b=self.sample();b['actual_RPM_library_inspection'][0]['exported_jpeg_symbols'][0]=b['actual_RPM_library_inspection'][0]['exported_jpeg_symbols'][0].replace('8.0','6.2')
        self.assertFalse(compare(a,b)['static_symbol_contract_satisfied'])
    def test_empty_original_and_wrong_identity_fail_closed(self):
        from compare_jpeg8_symbol_contract import compare
        a,b=self.sample();self.assertFalse(compare([],b)['static_symbol_contract_satisfied']);a[0]['sha256']='wrong';self.assertFalse(compare(a,b)['static_symbol_contract_satisfied'])

class OfficialReleasePythonResearch(unittest.TestCase):
    def test_cross_release_research_never_installs_python_or_claims_compatibility(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/review_fedora44_python314.py').read_text()
        self.assertNotIn("'install'",s);self.assertIn("'download'",s);self.assertIn("'search'",s)
        self.assertIn("'--repo=fedora'",s);self.assertIn("'cross_release_packages_installed':False",s)
        self.assertIn("'original_application_accepted':False",s)

class HistoricalOfficialPythonProvenance(unittest.TestCase):
    def test_no_new_key_bootstrap_no_install_no_current_repo_claim(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/review_official_historical_python.py').read_text()
        self.assertNotIn("'install'",s);self.assertIn('existing_official_key_RPM_owner',s)
        self.assertIn("'--dbpath'",s);self.assertIn('Signature.*OK',s)
        self.assertIn("'Fedora45_repository_only_compliance':False",s)
        self.assertIn('24*1024**2',s)

class ExistingOfficialSignatureCache(unittest.TestCase):
    def test_attachment_preserves_existing_main_header_payload_never_signs(self):
        import struct,hashlib
        from review_official_historical_python import attach_existing_official_signature
        header=lambda store: b'\x8e\xad\xe8\x01'+b'\0'*4+struct.pack('>II',0,len(store))+store
        lead=b'\xed\xab\xee\xdb'+b'\0'*92
        old=header(b'');body=header(b'')+b'original unchanged RPM payload'
        cached=header(b'existing official signature bytes');cached+=b'\0'*((-len(cached))%8)
        result,digest=attach_existing_official_signature(lead+old+body,cached)
        self.assertEqual(result[96+len(cached):],body);self.assertEqual(digest,hashlib.sha256(body).hexdigest())
        with self.assertRaises(ValueError):attach_existing_official_signature(b'not an RPM',cached)
        with self.assertRaises(ValueError):attach_existing_official_signature(lead+old+body,b'invalid signature cache')

class ActualRepositoryPrefixRuntime(unittest.TestCase):
    def test_reference_probe_executes_all_dependency_probes_with_hash_support(self):
        from repository_python_runtime_review import PROBE
        compile(PROBE,'actual-runtime-probe','exec')
        self.assertIn("scope={'r':detail,'hashlib':hashlib}",PROBE)
    def test_networkless_unprivileged_readonly_runtime_and_narrow_context(self):
        root=Path(__file__).resolve().parents[1]
        s=(root/'.github/workflows/component-dependencies.yml').read_text();self.assertIn('--network none --read-only --user 65534:65534',s)
        ignore=(root/'ci/Dockerfile.repository-python-review.dockerignore').read_text()
        for name in ['review_official_historical_python.py','inspect_jpeg8_repository_candidate.py','repository_python_runtime_review.py']:self.assertIn('!ci/'+name,ignore)
        self.assertNotIn('!ci/**',ignore)
    def test_runtime_never_infers_original_action_or_security_parity_from_imports(self):
        import inspect,repository_python_runtime_review as m
        s=inspect.getsource(m.runtime)
        for field in ['original_UI_actions_accepted','security_approval','full_parity','current_Fedora45_repository_only_compliance']:self.assertIn("'"+field+"':False",s)
        self.assertIn("if os.getuid()==0:raise",s)
    def test_preparation_extraction_is_not_host_installation(self):
        import inspect,repository_python_runtime_review as m
        s=inspect.getsource(m.prepare);self.assertNotIn("'install'",s);self.assertIn('regular_cpio_files',s)
        self.assertIn('official_signature_verified',s);self.assertIn('Host Python changed',s)

class GlobalMenuConsumerIsolation(unittest.TestCase):
    def test_consumer_isolation_is_required_separately_from_application_export(self):
        from repository_exporter_actions import VISUAL_REQUIRED,assess_visual
        self.assertIn('original_menu_consumer_does_not_self_export',VISUAL_REQUIRED)
        root=Path(__file__).resolve().parents[1];s=(root/'ci/desert_feature_repair.py').read_text()
        self.assertIn("panel_env={**os.environ,'GTK_MODULES':'gail:atk-bridge'}",s)
        self.assertIn("'panel',env=panel_env",s)
    def test_protocol_trace_is_observation_not_direct_action_acceptance(self):
        import inspect,repository_exporter_actions as m
        s=inspect.getsource(m.trace_menu_export)
        self.assertIn('org.gtk.Menus.Start',s);self.assertIn('GetMenus',s)
        self.assertNotIn('Activate',s);self.assertNotIn('passed',s)

class OriginalActionsOnActualRPMs(unittest.TestCase):
    def test_every_provenance_and_original_action_gate_is_mandatory(self):
        from repository_python_original_actions import assess_original_actions,REQUIRED as RP_REQUIRED,SOFTWARE_REQUIRED as SW_REQUIRED,SETUP as RP_SETUP
        r={'status':'repository-python-original-actions-recorded','tests':{k:{'passed':True} for k in RP_SETUP},'software_fedora_checks':{k:{'passed':True} for k in SW_REQUIRED},'repository_python_original_action_checks':{k:{'passed':True} for k in RP_REQUIRED}}
        self.assertTrue(assess_original_actions(r)['all_repository_python_original_action_checks_passed'])
        for key in RP_REQUIRED:
            r['repository_python_original_action_checks'][key]['passed']=False
            self.assertFalse(assess_original_actions(r)['all_repository_python_original_action_checks_passed'])
            r['repository_python_original_action_checks'][key]['passed']=True
        r['status']='failed';self.assertFalse(assess_original_actions(r)['all_repository_python_original_action_checks_passed'])
    def test_new_focus_excludes_old_appmenu_but_preserves_original_plugin(self):
        with patch.dict(os.environ,{'DESERT_TEST_FOCUS':'repository-python-actions-only'}):
            self.assertFalse(selected('usr/lib64/libappmenu-gtk3-parser.so.0'))
            self.assertFalse(selected('usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so'))
            self.assertTrue(selected('usr/lib64/xfce4/panel/plugins/libdesertglobalmenu.so'))
    def test_new_runtime_retains_explicit_scope_limits(self):
        import inspect,repository_python_original_actions as m
        s=inspect.getsource(m.run_original_actions)
        self.assertIn('original_Software_ELF_bytes_preserved',s)
        self.assertIn('all_actually_loaded_Software_libraries_have_verified_Fedora_RPM_provenance',s)
        self.assertIn('run_software(probe,python_root=pyroot,launch_original_direct=not packaged)',s)
        self.assertIn('default_packaged_Software_launcher_used',s)

class DisposableDockerPreparationMarker(unittest.TestCase):
    def test_original_UI_trial_passes_explicit_Actions_marker_without_weakening_guard(self):
        root=Path(__file__).resolve().parents[1]
        workflow=(root/'ci/Dockerfile.desert-repair').read_text()
        self.assertIn('GITHUB_ACTIONS=true python3 /opt/desert-compat/repository_python_runtime_review.py prepare',workflow)
        import inspect,repository_python_runtime_review as m
        self.assertIn("os.environ.get('GITHUB_ACTIONS')!='true'",inspect.getsource(m.prepare))

class ExactCoreRPMVersionRequirement(unittest.TestCase):
    def test_release_interpreter_patch_mismatch_is_no_longer_silently_accepted(self):
        import inspect,repository_python_runtime_review as m
        s=inspect.getsource(m.prepare)
        self.assertIn("if name!='python3'",s)
        self.assertIn("{'python3':'3.14.4-2.fc44','python3-libs':'3.14.4-2.fc44'}",s)
        self.assertIn("if not report['exact_core_RPM_versions_match']:raise",s)
        self.assertIn("['rpm','-qp','--requires',str(rpm)]",s)
        self.assertIn("'mandatory_cryptographic_verification_follows':True",s)
        self.assertIn("'exact_interpreter_and_library_RPM_versions_match':prep.get('exact_core_RPM_versions_match') is True",inspect.getsource(m.runtime))

class ActualOriginalUIClosureRegression(unittest.TestCase):
    def test_GI_prefix_probe_uses_RPM_lib64_and_versioned_interpreter(self):
        import inspect,software_fedora_probes as m
        s=inspect.getsource(m.run_software)
        self.assertIn("pyhome+('/lib64' if python_root else '/lib')",s)
        self.assertIn("pyhome+'/bin/python3.14'",s)
    def test_runtime_stdlib_gate_prevents_claiming_SSL_closure_from_GI_import(self):
        import inspect,repository_python_runtime_review as m
        self.assertIn('import ssl,bz2,lzma,sqlite3,ctypes,hashlib,zlib,unicodedata',m.PROBE)
        self.assertIn("'actual_stdlib_ssl_compression_sqlite_ffi_closure':actual.get('stdlib',{}).get('passed') is True",inspect.getsource(m.runtime))
        root=Path(__file__).resolve().parents[1]
        for path in ['ci/Dockerfile.repository-python-review','ci/Dockerfile.desert-repair']:
            s=(root/path).read_text();self.assertIn("dnf provides '*/libssl.so.3' '*/libcrypto.so.3'",s);self.assertIn("'libssl.so.3()(64bit)'",s)

class LatestActionsGalleryContract(unittest.TestCase):
    def test_renderer_rejects_no_evidence_and_guessed_commit(self):
        from latest_results_gallery import render
        with self.assertRaises(ValueError):render([])
        with self.assertRaises(ValueError):render([{'run_id':'123','source_commit':'unknown'}])
    def test_missing_capture_is_not_replaced_by_stale_success_image(self):
        from latest_results_gallery import render
        row={'run_id':123,'source_commit':'a'*40,'title':'<bad>','description':'Actual failure','scope_status':'FAIL','checks':{'actual_action':False},'evidence_report_SHA256':'b'*64}
        page,manifest=render([row]);self.assertNotIn('<img ',page);self.assertIn('Tidak memakai gambar run lama',page);self.assertIn('&lt;bad&gt;',page);self.assertFalse(manifest['full_parity'])
    def test_actual_capture_RGB_is_required_and_preserved(self):
        from latest_results_gallery import render
        import tempfile,hashlib
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test-only.png';Image.new('RGB',(2,2),(12,34,56)).save(p);rgb=hashlib.sha256(Image.open(p).convert('RGB').tobytes()).hexdigest()
            row={'run_id':123,'source_commit':'a'*40,'title':'Test fixture NOT runtime evidence','description':'Unit test only','scope_status':'TEST','checks':{},'evidence_report_SHA256':'b'*64,'image_path':str(p),'authenticated_RGB_SHA256':rgb}
            page,manifest=render([row]);self.assertIn('data:image/webp;base64,',page);self.assertTrue(manifest['captures'][0]['pixel_identical']);self.assertNotIn('image_path',manifest['captures'][0])
            row['authenticated_RGB_SHA256']='wrong'
            with self.assertRaises(ValueError):render([row])
    def test_public_cache_excludes_original_overlay_and_sealing_generates_fresh_gallery(self):
        root=Path(__file__).resolve().parents[1];s=(root/'.github/workflows/desert-feature-repair.yml').read_text();self.assertIn('cache-to: type=gha,mode=max,scope=desert-native-base-f45',s)
        base=(root/'ci/Dockerfile.desert-repair').read_text();self.assertNotIn('COPY compat-overlay/',base);self.assertIn('PUBLIC-ONLY cache',base)
        seal=(root/'ci/seal_feature_repair.py').read_text();self.assertIn('build_action_gallery(private,chosen,mode)',seal);self.assertIn("'source_commit':os.environ['GITHUB_SHA']",seal)

class SettingsActualRPMContract(unittest.TestCase):
    def test_every_Settings_gate_is_mandatory_and_no_automatic_theme_inference(self):
        from repository_settings_original_actions import assess,REQUIRED,SETUP
        r={'status':'repository-settings-original-actions-recorded','tests':{k:{'passed':True} for k in SETUP},'repository_settings_original_checks':{k:{'passed':True} for k in REQUIRED}}
        self.assertTrue(assess(r)['all_repository_settings_original_action_checks_passed'])
        for k in REQUIRED:
            r['repository_settings_original_checks'][k]['passed']=False;self.assertFalse(assess(r)['all_repository_settings_original_action_checks_passed']);r['repository_settings_original_checks'][k]['passed']=True
        self.assertIn('No automatic',str(assess(r)['repository_settings_scope_limits']))
    def test_Settings_scope_does_not_import_old_Ubuntu_appmenu(self):
        with patch.dict(os.environ,{'DESERT_TEST_FOCUS':'repository-settings-actions-only'}):
            self.assertFalse(selected('usr/lib64/libappmenu-gtk3-parser.so.0'))
            self.assertTrue(selected('usr/lib64/xfce4/panel/plugins/libdesertglobalmenu.so'))

class Fedora45HistoricalPythonPin(unittest.TestCase):
    def test_only_independently_pinned_44_and_45_release_keys_are_supported(self):
        import inspect,review_official_historical_python as m
        s=inspect.getsource(m.main);self.assertIn('4F50A6114CD5C6976A7F1179655A4B02F577861E',s);self.assertIn('36F612DCF27F7D1A48A835E4DBFCF71C6D9F90A6',s)
        with self.assertRaises(ValueError):m.main('arbitrary-repo')
        self.assertIn("'Fedora45_repository_only_compliance':False",s)
        self.assertIn('signature_verified_against_existing_official_key',s)

class Fedora45SignedCohortContract(unittest.TestCase):
    def test_cohort_uses_exact_45_core_and_explicitly_identifies_carried_builds(self):
        import repository_python_runtime_review as m,inspect
        self.assertEqual(len(m.F45_COHORT),7)
        self.assertEqual({x[3]:x[2] for x in m.F45_COHORT if x[3] in ['python3','python3-libs']},{'python3':'2.fc45','python3-libs':'2.fc45'})
        self.assertEqual({x[3] for x in m.F45_COHORT if x[2].endswith('fc44')},{'python3-cairo','python3-ephem'})
        self.assertIn('data/sigcache/f577861e/',inspect.getsource(m.download_f45_cohort))
        self.assertIn('Extension RPM does not require actual Python3.14 ABI',inspect.getsource(m.prepare))
        self.assertIn('F45_FINGERPRINT',inspect.getsource(m.prepare))
        self.assertIn("'current_Fedora45_repository_only_compliance':False",inspect.getsource(m.runtime))

class BadgeReadOnlyDiagnostic(unittest.TestCase):
    def test_diagnostics_do_not_fake_a_DEB_label_fix(self):
        root=Path(__file__).resolve().parents[1];s=(root/'src/fedora_software_api/native_badge_diagnostics.py').read_text()
        self.assertIn("'labels_changed':0",s);self.assertNotIn('.set_text(',s);self.assertNotIn('.set_markup(',s)
        self.assertIn("ticks[0]<100",s)
    def test_cached_original_UI_prefix_uses_Fedora45_signature_cohort(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/Dockerfile.desert-repair').read_text()
        self.assertIn('repository_python_runtime_review.py prepare45',s)
        self.assertNotIn('review_official_historical_python.py /opt/desert-repository-python/reports --keep-verified-rpm',s)

class GIWidgetTraversalLifetime(unittest.TestCase):
    def test_diagnostic_retains_GI_objects_not_recycled_Python_ids(self):
        root=Path(__file__).resolve().parents[1];s=(root/'src/fedora_software_api/native_badge_diagnostics.py').read_text();self.assertIn('visited.add(widget)',s);self.assertNotIn('visited.add(id(widget))',s);self.assertIn("'visited_GTK_widgets':len(visited)",s)
    def test_backend_code_changes_do_not_invalidate_public_RPM_download_layer(self):
        root=Path(__file__).resolve().parents[1];s=(root/'ci/Dockerfile.desert-repair').read_text();self.assertLess(s.index('repository_python_runtime_review.py prepare45'),s.index('COPY src/fedora_software_api/'))
