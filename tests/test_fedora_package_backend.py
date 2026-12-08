import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('native_backend',ROOT/'src/fedora_package_backend.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
sys.path.insert(0,str(ROOT/'src/fedora_software_api'))
import fedora_bridge
import apt
class NativeDNFMapping(unittest.TestCase):
    def test_install_upgrade_purge_refresh_native_vectors(self):
        self.assertEqual(b.transaction_plan(['install','-y','mousepad']),['/usr/bin/dnf5','-y','install','--','mousepad'])
        self.assertEqual(b.transaction_plan(['install','--only-upgrade','--allow-downgrades','mousepad']),['/usr/bin/dnf5','-y','upgrade','--','mousepad'])
        self.assertEqual(b.transaction_plan(['purge','--auto-remove','mousepad']),['/usr/bin/dnf5','-y','remove','--','mousepad'])
        self.assertEqual(b.transaction_plan(['install','-o','APT::Status-Fd=1','mousepad']),['/usr/bin/dnf5','-y','install','--','mousepad'])
        self.assertEqual(b.transaction_plan(['-y','-o','APT::Status-Fd=1','install','mousepad']),['/usr/bin/dnf5','-y','install','--','mousepad'])
        self.assertEqual(b.transaction_plan(['update']),['/usr/bin/dnf5','-y','makecache','--refresh'])
    def test_injection_deb_repo_options_and_core_removal_fail_closed(self):
        for args in [['install','--nogpgcheck','x'],['install','/tmp/x.deb'],['install','https://x/a.rpm'],['install','x;id'],['install','*'],['install','x=1'],['purge','glibc'],['remove','kernel-core'],['install','-o','config=/tmp/x','foo'],['install'],['autoremove'],['unknown']]:
            with self.subTest(args=args),self.assertRaises(ValueError):b.transaction_plan(args)
    def test_real_failure_never_becomes_success_and_unprivileged_never_runs_dnf(self):
        with patch.object(b.os,'getuid',return_value=1000),patch.object(b.subprocess,'run') as call:
            with self.assertRaises(PermissionError):b.transaction(['install','mousepad'])
            call.assert_not_called()
        class P:returncode=7
        with patch.object(b.os,'getuid',return_value=0),patch.object(b.subprocess,'run',return_value=P()) as call:
            self.assertEqual(b.transaction(['install','mousepad']),7);self.assertEqual(call.call_args.args[0][0],'/usr/bin/dnf5')
    def test_native_compare_splits_rpm_epoch_version_release(self):
        self.assertEqual(b.split_version('2:1.4-3.fc45'),('2','1.4','3.fc45'));self.assertEqual(b.split_version('1.4-2.fc45'),('0','1.4','2.fc45'))
    def test_route_original_callback_to_absolute_native_helper_no_implicit_pkexec(self):
        with patch.object(fedora_bridge,'query',return_value={'command':['native']}):
            self.assertEqual(fedora_bridge.translate(['pkexec','apt-get','install','mousepad']),['pkexec',fedora_bridge.TRANSACTION,'install','mousepad'])
            self.assertEqual(fedora_bridge.translate(['apt-get','purge','mousepad']),[fedora_bridge.TRANSACTION,'purge','mousepad'])
        for args in ['pkexec apt-get install x',['dpkg','-i','x.deb'],['add-apt-repository','x'],['sh','-c','apt-get install x']]:
            with self.assertRaises(ValueError):fedora_bridge.translate(args)
    def test_cache_contains_actual_backend_values_not_fabricated_desktop_catalog(self):
        row={'name':'mousepad','version':'0.6.5-1.fc45','summary':'actual native metadata','description':'native description','installed_size':24000,'architecture':'x86_64','homepage':'','maintainer':'Fedora','source':'native Fedora RPM database'}
        data={'packages':{'mousepad':{'name':'mousepad','installed':row,'candidate':row,'is_upgradable':False}},'ubuntu_libraries_used':False,'backend':'native RPM/DNF'}
        with patch.object(apt,'query',return_value=data):cache=apt.Cache()
        self.assertEqual(cache['mousepad'].installed.version,row['version']);self.assertTrue(cache['mousepad'].is_installed);self.assertEqual(list(cache)[0].candidate.summary,row['summary'])
        self.assertNotIn('unavailable',cache)
        with self.assertRaises(KeyError):cache['unavailable']
        with self.assertRaises(RuntimeError):cache.commit()
        with self.assertRaises(RuntimeError):cache.update()
        from apt.debfile import DebPackage
        with self.assertRaises(ValueError):DebPackage('/tmp/x.deb')
    def test_native_backend_env_has_no_ubuntu_python_or_loader_override(self):
        with patch.dict(fedora_bridge.os.environ,{'PYTHONHOME':'bad','PYTHONPATH':'bad','LD_PRELOAD':'bad','HOME':'/home/compat'}):
            env=fedora_bridge.clean_env();self.assertNotIn('PYTHONHOME',env);self.assertNotIn('LD_PRELOAD',env);self.assertEqual(env['HOME'],'/home/compat')

class NativeBackendPackaging(unittest.TestCase):
    def test_process_scoped_only_original_ui_preserved_and_dependencies_hashed(self):
        sys.path.insert(0,str(ROOT/'ci'));from package_fedora_backend import package_backend
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);entry=p/'usr/local/bin/desert-software';entry.parent.mkdir(parents=True);entry.write_text('#!/bin/sh\nexec /usr/libexec/desert-original-binaries/desert-software "$@"\n')
            meta=p/'opt/desert-compat';meta.mkdir(parents=True)
            original=p/'usr/libexec/desert-original-binaries/desert-software';original.parent.mkdir(parents=True);original.write_bytes(b'original unchanged')
            r=package_backend(p,ROOT/'src');self.assertEqual(original.read_bytes(),b'original unchanged');self.assertIn('DESERT_FEDORA_SOFTWARE_BACKEND=1',entry.read_text())
            helper=(p/'usr/libexec/desert-fedora-package-backend').read_text();self.assertIn('unset PYTHONHOME PYTHONPATH LD_LIBRARY_PATH LD_PRELOAD',helper);self.assertIn('/usr/bin/python3 -I',helper)
            self.assertFalse(r['complete_software_functionality_accepted']);self.assertFalse(r['ubuntu_libraries_used']);self.assertFalse((p/'etc/ld.so.preload').exists())
            hashes=json.loads((meta/'native-software-backend-hashes.json').read_text());self.assertIn('usr/libexec/desert-fedora-package-transaction',hashes)


class NativeInitialization(unittest.TestCase):
    def test_original_init_system_requires_real_native_database_open_not_a_noop(self):
        import apt_pkg
        with patch.object(apt_pkg,'query',return_value={'native_rpm_database_opened':True,'installed_package_count':966}) as query:
            self.assertTrue(apt_pkg.init_system());query.assert_called_once_with('initialize')
        for value in [{},{'native_rpm_database_opened':False,'installed_package_count':20},{'native_rpm_database_opened':True,'installed_package_count':0}]:
            with patch.object(apt_pkg,'query',return_value=value),self.assertRaises(RuntimeError):apt_pkg.init_system()


class NativeAvailableFormatting(unittest.TestCase):
    def test_real_dnf_queryformat_has_explicit_record_terminator_and_parseable_separator(self):
        from types import SimpleNamespace
        p=SimpleNamespace(stdout='mousepad|0|0.7.0|5.fc45|x86_64|Simple text editor\nThunar|4|4.20.0|1.fc45|x86_64|File manager\n')
        with patch.object(b,'native_run',return_value=p) as run,patch.dict(sys.modules,{'rpm':SimpleNamespace(labelCompare=lambda a,b:0)}):rows=b.available_candidates()
        self.assertEqual(rows['mousepad']['version'],'0.7.0-5.fc45');self.assertEqual(rows['Thunar']['version'],'4:4.20.0-1.fc45')
        args=run.call_args.args[0];fmt=args[-1];self.assertTrue(fmt.endswith('\\n'));self.assertIn('--setopt=cachedir=/var/cache/libdnf5',args)
