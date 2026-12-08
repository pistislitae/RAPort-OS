"""Packaging invariants only; mocks are NOT original UI or real RPM acceptance."""
import gzip,hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
import package_repository_runtime as m

class CandidateRuntimePackaging(unittest.TestCase):
    def fixture(self,base):
        root=base/'source';payload=base/'payload'
        data={'usr/bin/python3.14':b'actual signed RPM interpreter fixture','usr/lib64/libpython3.14.so.1.0':b'library fixture','usr/lib/python3.14/encodings/__init__.py':b'# encodings fixture','usr/lib/python3.14/test/test_fixture.py':b'# test omitted'}
        for rel,raw in data.items():
            p=root/'prefix'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        (root/'reports').mkdir();(root/'reports/actual-RPM-file-hashes.json.gz').write_bytes(gzip.compress(json.dumps([{'path':k,'sha256':hashlib.sha256(v).hexdigest()} for k,v in data.items()]).encode()))
        report={'cohort_signing_release':'45','exact_core_RPM_versions_match':True,'package_records':[{'official_signature_verified':True,'scriptlets_executed':False} for _ in range(7)]}
        (root/'preparation.json').write_text(json.dumps(report));(root/'probe-image.jpg').write_bytes(b'image fixture')
        hashes={}
        for name in m.HELPERS:
            p=payload/'usr/libexec/desert-original-binaries'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(('original '+name).encode());hashes[p.relative_to(payload).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
        (payload/'usr/local/bin').mkdir(parents=True)
        old=payload/m.LEGACY.relative_to('/')/'lib';old.mkdir(parents=True);(old/'private-Python-library').write_bytes(b'private build must disappear');(old/'libjpeg.so.8.3.2').write_bytes(b'legacy JPEG fixture');(old/'libjpeg.so.8').symlink_to('libjpeg.so.8.3.2')
        (payload/'usr/local/bin/skippy-xd').write_text(str(m.LEGACY)+'/lib')
        return root,payload,hashes
    def test_default_launchers_clear_foreign_runtime_and_keep_original_exec(self):
        for name in m.HELPERS:
            s=m.launcher(name)
            self.assertIn('unset PYTHONHOME PYTHONPATH',s);self.assertIn(' LD_PRELOAD',s)
            self.assertIn('export PYTHONHOME=/opt/desert-repository-python/prefix/usr',s)
            self.assertIn('exec /usr/libexec/desert-original-binaries/'+name+' "$@"',s)
            self.assertNotIn(str(m.LEGACY),s)
        self.assertIn('DESERT_NATIVE_RPM_BADGES=1',m.launcher('desert-software'))
        with self.assertRaises(ValueError):m.launcher('unknown')
    def test_migrate_verified_regular_RPM_bytes_and_separate_unaccepted_JPEG(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,payload,hashes=self.fixture(Path(tmp));receipt=m.migrate(payload,hashes,root)
            self.assertFalse((payload/m.LEGACY.relative_to('/')).exists())
            self.assertTrue(receipt['private_built_Python_GI_Pillow_ephem_payload_removed'])
            self.assertFalse(receipt['JPEG8_official_repository_acceptance']);self.assertFalse(receipt['full_parity'])
            self.assertFalse(receipt['current_repository_security_approval'])
            self.assertIn(str(m.JPEG_ROOT),(payload/'usr/local/bin/skippy-xd').read_text())
            for rel,sha in hashes.items():self.assertEqual(hashlib.sha256((payload/rel).read_bytes()).hexdigest(),sha)
            for rel,sha in json.loads((payload/'opt/desert-compat/native-python-file-hashes.json').read_text()).items():self.assertEqual(hashlib.sha256((payload/rel).read_bytes()).hexdigest(),sha)
            self.assertFalse((payload/m.REPO_ROOT.relative_to('/')/'prefix/usr/lib/python3.14/test').exists())
    def test_reject_unsigned_wrong_release_and_changed_RPM_member(self):
        for mutation in ['unsigned','wrong-release','changed','extra','symlink']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as tmp:
                root,payload,hashes=self.fixture(Path(tmp));r=json.loads((root/'preparation.json').read_text())
                if mutation=='unsigned':r['package_records'][0]['official_signature_verified']=False
                elif mutation=='wrong-release':r['cohort_signing_release']='44'
                elif mutation=='changed':(root/'prefix/usr/bin/python3.14').write_bytes(b'changed')
                elif mutation=='extra':(root/'prefix/usr/unverified').write_bytes(b'extra')
                elif mutation=='symlink':(root/'prefix/usr/symlink').symlink_to('/etc/passwd')
                (root/'preparation.json').write_text(json.dumps(r))
                with self.assertRaises(RuntimeError):m.migrate(payload,hashes,root)
    def test_new_focus_does_not_enable_main_or_weaken_acceptance(self):
        root=Path(__file__).resolve().parents[1];s=(root/'.github/workflows/desert-feature-repair.yml').read_text()
        self.assertIn('repository-packaged-launchers-only',s)
        self.assertIn("m['all_repository_python_original_action_checks_passed'] and m['all_repository_settings_original_action_checks_passed']",s)
        self.assertIn('Direct ELF/env probe is not packaged launcher acceptance',s)
        from unittest.mock import patch
        from build_original_eval_rpm import selected
        import os
        with patch.dict(os.environ,{'DESERT_TEST_FOCUS':'repository-packaged-launchers-only'}):
            self.assertFalse(selected('usr/lib64/libappmenu-gtk3-parser.so.0'));self.assertTrue(selected('usr/lib64/xfce4/panel/plugins/libdesertglobalmenu.so'))

class OfficialRPMMetadataDependencyClosure(unittest.TestCase):
    def test_exact_versioned_external_requirements_are_not_lost_to_SONAME_only(self):
        report={'package_records':[{'actual_RPM_requires':['libc.so.6(GLIBC_2.43)(64bit)','glibc >= 2.43.9000-11','tzdata','python(abi) = 3.14','python-pip-wheel >= 23.1.2','python3-olefile','rpmlib(FileDigests) <= 4.6.0-1','libpython3.14.so.1.0()(64bit)']}],'supplemental_package_records':[{'metadata':'python3-olefile|0.47-13.fc44|noarch|Fedora Project','official_signature_verified':True,'actual_RPM_requires':['python(abi) = 3.14']}]}
        self.assertEqual(m.external_metadata_requires(report),{'libc.so.6(GLIBC_2.43)(64bit)','glibc >= 2.43.9000-11','tzdata'})
        self.assertIn('python-pip-wheel >= 23.1.2',m.external_metadata_requires(report,False))
        report['supplemental_package_records']=[];self.assertIn('python3-olefile',m.external_metadata_requires(report))
    def test_unsafe_RPM_requirement_is_rejected(self):
        for value in ['bad\nRequires: unsafe','bad, unsafe','%unsafe']:
            with self.assertRaises(RuntimeError):m.external_metadata_requires({'package_records':[{'actual_RPM_requires':[value]}]})
    def test_supplement_must_match_Python314_not_newer_package_name(self):
        import inspect,repository_runtime_supplement as r
        text=inspect.getsource(r.prepare)
        self.assertIn("'python(abi) = 3.14' not in requires",text)
        self.assertIn('F45_FINGERPRINT',text);self.assertIn('rpmkeys',text)
        self.assertIn('scriptlets_executed',text);self.assertIn('Host Python changed',text)
        self.assertIn('all_image_formats_accepted',text)
        root=Path(__file__).resolve().parents[1]
        self.assertIn('apt search python3-olefile',(root/'.github/workflows/desert-feature-repair.yml').read_text())
        self.assertIn('dnf search python3-olefile',(root/'ci/Dockerfile.desert-repair').read_text())


class PackagedOLEChecksCannotSilentlyDisappear(unittest.TestCase):
    def test_packaged_gate_rejects_absent_supplementary_check(self):
        from repository_python_original_actions import PACKAGED_REQUIRED,SETUP,SOFTWARE_REQUIRED,assess_original_actions
        r={'status':'repository-packaged-launchers-recorded','tests':{k:{'passed':True} for k in SETUP},'software_fedora_checks':{k:{'passed':True} for k in SOFTWARE_REQUIRED},'repository_python_original_action_checks':{k:{'passed':True} for k in PACKAGED_REQUIRED}}
        self.assertTrue(assess_original_actions(r)['all_repository_python_original_action_checks_passed'])
        for key in PACKAGED_REQUIRED:
            value=r['repository_python_original_action_checks'].pop(key)
            self.assertFalse(assess_original_actions(r)['all_repository_python_original_action_checks_passed'])
            r['repository_python_original_action_checks'][key]=value
