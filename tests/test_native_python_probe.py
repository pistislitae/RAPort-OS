import sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ci'))
import build_native_python_probe as probe

class NativePythonProbe(unittest.TestCase):
    def test_source_is_version_and_hash_pinned_not_an_ubuntu_binary(self):
        self.assertEqual(probe.VERSION,'3.14.4')
        self.assertEqual(probe.SHA256,'d923c51303e38e249136fc1bdf3568d56ecb03214efdef48516176d3d7faaef8')
        self.assertTrue(probe.URL.startswith('https://www.python.org/ftp/python/'))
        self.assertTrue(probe.URL.endswith('/Python-3.14.4.tar.xz'))
        self.assertTrue(str(probe.PREFIX).startswith('/opt/desert-'))
    def test_native_tls_compatibility_disables_removed_legacy_methods(self):
        self.assertIn('-DOPENSSL_NO_SSL3 ',probe.NATIVE_CPPFLAGS)
        self.assertIn('-DOPENSSL_NO_SSL3_METHOD',probe.NATIVE_CPPFLAGS)
        self.assertIn('-DOPENSSL_NO_TLS1_METHOD',probe.NATIVE_CPPFLAGS)
        self.assertIn('-DOPENSSL_NO_TLS1_1_METHOD',probe.NATIVE_CPPFLAGS)
        self.assertIn('-DOPENSSL_NO_TLS1_2_METHOD',probe.NATIVE_CPPFLAGS)
    def test_symbol_size_diagnostic_parses_hex_without_executing_library(self):
        class Result:stdout='1302: 00000000007906c0 0x4d4b0 OBJECT GLOBAL DEFAULT 30 _PyRuntime\n'
        with patch.object(probe,'command',return_value=Result()) as command:
            row,size=probe.runtime_symbol(Path('/test/libpython3.14.so.1.0'))
        self.assertEqual(size,probe.EXPECTED_RUNTIME_BYTES)
        self.assertEqual(command.call_args.args[0][0],'readelf')

if __name__=='__main__':unittest.main()
