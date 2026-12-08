import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ci'))
import build_original_eval_rpm as rpm

class NativeSettingsCompatibility(unittest.TestCase):
    def fixture(self,tmp):
        root=Path(tmp);payload=root/'payload';native=root/'native';meta=payload/'opt/desert-compat';meta.mkdir(parents=True)
        elf=payload/'usr/local/bin/desert-settings';elf.parent.mkdir(parents=True);data=b'UNCHANGED ORIGINAL SETTINGS';elf.write_bytes(data)
        sha=hashlib.sha256(data).hexdigest();(meta/'helper-manifest.json').write_text(json.dumps([{'name':'desert-settings','sha256':sha}]))
        (native/'lib').mkdir(parents=True);(native/'lib/libpython3.14.so.1.0').write_bytes(b'\x7fELFnative-only-test-fixture')
        report=root/'report.json';report.write_text(json.dumps({'runtime_size_matches_original':True,'native_gi_smoke':{'native_gi_import':True}}))
        return payload,native,report,{'usr/local/bin/desert-settings':sha},data
    def test_preserves_original_ui_and_scopes_runtime_to_launcher_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,native,report,hashes,original=self.fixture(tmp)
            class R:stdout=' (NEEDED) Shared library: [libc.so.6]'
            with patch.object(rpm.subprocess,'run',return_value=R()) as run:r=rpm.native_settings_runtime(payload,hashes,native,report)
            relocated=payload/'usr/libexec/desert-original-binaries/desert-settings';self.assertEqual(relocated.read_bytes(),original)
            launcher=(payload/'usr/local/bin/desert-settings').read_text()
            self.assertIn('export PYTHONHOME=/opt/desert-native-python-abi-probe',launcher)
            self.assertIn('export PYTHONPATH="$PYTHONHOME/lib/python3.14/site-packages:$PYTHONHOME/lib64/python3.14/site-packages"',launcher)
            self.assertNotIn('unset PYTHONPATH',launcher)
            self.assertIn('exec /usr/libexec/desert-original-binaries/desert-settings "$@"',launcher)
            self.assertNotIn('Gtk',launcher);self.assertFalse(r['ubuntu_runtime_used']);self.assertFalse(r['settings_all_actions_accepted'])
            self.assertNotIn('usr/local/bin/desert-settings',hashes)
            self.assertEqual(hashes['usr/libexec/desert-original-binaries/desert-settings'],hashlib.sha256(original).hexdigest())
            self.assertIn('libc.so.6()(64bit)',r['native_runtime_requires'])
            for call in run.call_args_list:
                if call.args[0][0]=='strip':self.assertIn('/opt/desert-native-python-abi-probe/',call.args[0][-1])
    def test_prunes_only_native_development_files_not_original_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,native,report,hashes,original=self.fixture(tmp)
            for name in ['test','idlelib','turtledemo','ensurepip','json']:
                d=native/'lib/python3.14'/name;d.mkdir(parents=True);(d/'__init__.py').write_text('# native fixture')
            class R:stdout=''
            with patch.object(rpm.subprocess,'run',return_value=R()):r=rpm.native_settings_runtime(payload,hashes,native,report)
            target=payload/str(rpm.NATIVE_PREFIX).lstrip('/')/'lib/python3.14'
            self.assertEqual(set(r['native_development_only_directories_omitted']),{'test','idlelib','turtledemo','ensurepip'})
            self.assertTrue((target/'json/__init__.py').exists())
            self.assertEqual((payload/'usr/libexec/desert-original-binaries/desert-settings').read_bytes(),original)
    def test_original_skippy_requires_verified_native_jpeg8_and_preserves_elf(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,native,report,hashes,original=self.fixture(tmp)
            skippy=payload/'usr/local/bin/skippy-xd';data=b'UNCHANGED ORIGINAL SKIPPY';skippy.write_bytes(data)
            hashes['usr/local/bin/skippy-xd']=hashlib.sha256(data).hexdigest()
            manifest=payload/'opt/desert-compat/helper-manifest.json';rows=json.loads(manifest.read_text());rows.append({'name':'skippy-xd'});manifest.write_text(json.dumps(rows))
            d=json.loads(report.read_text());d['native_jpeg8']={'upstream_ctest_passed':True};report.write_text(json.dumps(d))
            (native/'lib/libjpeg.so.8.3.0').write_bytes(b'native jpeg fixture');(native/'lib/libjpeg.so.8').symlink_to('libjpeg.so.8.3.0')
            class R:stdout=''
            with patch.object(rpm.subprocess,'run',return_value=R()):r=rpm.native_settings_runtime(payload,hashes,native,report)
            self.assertEqual((payload/'usr/libexec/desert-original-binaries/skippy-xd').read_bytes(),data)
            self.assertIn('skippy-xd',r['additional_native_compatibility_launchers'])
            launcher=skippy.read_text();self.assertIn('LD_LIBRARY_PATH',launcher);self.assertNotIn('PYTHONHOME',launcher)
            rows=json.loads(manifest.read_text());self.assertEqual(rows[1]['runtime_binary'],'/usr/libexec/desert-original-binaries/skippy-xd')
    def test_rejects_unverified_runtime_without_touching_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,native,report,hashes,original=self.fixture(tmp);report.write_text('{}')
            with self.assertRaises(RuntimeError):rpm.native_settings_runtime(payload,hashes,native,report)
            self.assertEqual((payload/'usr/local/bin/desert-settings').read_bytes(),original)
    def test_rejects_external_dependency_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,native,report,hashes,original=self.fixture(tmp);(native/'lib/escape').symlink_to('/etc/passwd')
            with self.assertRaises(ValueError):rpm.native_settings_runtime(payload,hashes,native,report)
            self.assertEqual((payload/'usr/local/bin/desert-settings').read_bytes(),original)

if __name__=='__main__':unittest.main()


class MoreOriginalPythonHelpers(unittest.TestCase):
    fixture=NativeSettingsCompatibility.fixture
    def test_same_native_runtime_scoped_to_software_and_theme_without_replacing_ui(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,native,report,hashes,original=self.fixture(tmp)
            r=json.loads(report.read_text());r['native_runtime_size']=int('4d4b0',16);report.write_text(json.dumps(r))
            manifest=payload/'opt/desert-compat/helper-manifest.json';rows=json.loads(manifest.read_text())
            for name in ['desert-software','desert-theme-daemon']:
                data=('unchanged original '+name).encode();(payload/'usr/local/bin'/name).write_bytes(data);h=hashlib.sha256(data).hexdigest();hashes['usr/local/bin/'+name]=h
                rows.append({'name':name,'sha256':h,'needed':['libpython3.14.so.1.0','libc.so.6'],'python_runtime_symbols':['263: 0000149c80 0x4d4b0 OBJECT GLOBAL DEFAULT 27 _PyRuntime']})
            manifest.write_text(json.dumps(rows))
            class R:stdout=''
            with patch.object(rpm.subprocess,'run',return_value=R()):result=rpm.native_settings_runtime(payload,hashes,native,report)
            for name in ['desert-software','desert-theme-daemon']:
                self.assertEqual((payload/'usr/libexec/desert-original-binaries'/name).read_bytes(),('unchanged original '+name).encode())
                script=(payload/'usr/local/bin'/name).read_text();self.assertIn('PYTHONHOME=',script);self.assertIn('exec /usr/libexec/desert-original-binaries/'+name,script)
                self.assertNotIn('apt',script);self.assertNotIn('Gtk',script);self.assertIn(name,result['additional_native_compatibility_launchers'])
            self.assertFalse(result['ubuntu_runtime_used'])
    def test_unmatched_original_python_helper_runtime_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,native,report,hashes,original=self.fixture(tmp);name='desert-software';p=payload/'usr/local/bin'/name;p.write_bytes(b'unchanged')
            manifest=payload/'opt/desert-compat/helper-manifest.json';rows=json.loads(manifest.read_text());rows.append({'name':name,'needed':['libpython3.14.so.1.0','libc.so.6'],'python_runtime_symbols':['263: 0000 0x999 OBJECT GLOBAL DEFAULT 27 _PyRuntime']});manifest.write_text(json.dumps(rows))
            class R:stdout=''
            with patch.object(rpm.subprocess,'run',return_value=R()),self.assertRaises(RuntimeError):rpm.native_settings_runtime(payload,hashes,native,report)
            self.assertEqual(p.read_bytes(),b'unchanged')
