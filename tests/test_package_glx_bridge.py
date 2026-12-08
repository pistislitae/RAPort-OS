import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
import package_glx_bridge as m

class PackageNativeBridge(unittest.TestCase):
    def fixture(self,tmp):
        root=Path(tmp);payload=root/'payload';original=payload/'usr/local/bin/picom';original.parent.mkdir(parents=True);original.write_bytes(b'unchanged-original-compositor')
        meta=payload/'opt/desert-compat';meta.mkdir(parents=True);(meta/'helper-manifest.json').write_text(json.dumps([{'name':'picom','sha256':hashlib.sha256(original.read_bytes()).hexdigest()}]))
        bridge=root/'bridge.so';bridge.write_bytes(b'native-bridge-fixture')
        receipt=json.loads(m.RECEIPT.read_text());receipt.update(library_sha256=hashlib.sha256(bridge.read_bytes()).hexdigest(),original_picom_elf_sha256=hashlib.sha256(original.read_bytes()).hexdigest())
        receipt_path=root/'receipt.json';receipt_path.write_text(json.dumps(receipt))
        return payload,bridge,receipt_path,{'usr/local/bin/picom':receipt['original_picom_elf_sha256']}
    def test_scoped_launcher_preserves_original_and_declares_native_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,bridge,receipt,hashes=self.fixture(tmp)
            class R:stdout=' (NEEDED) Shared library: [libepoxy.so.0]'
            with patch.object(m.subprocess,'run',return_value=R()):r=m.package_bridge(payload,hashes,bridge,receipt)
            self.assertEqual((payload/'usr/libexec/desert-original-binaries/picom').read_bytes(),b'unchanged-original-compositor')
            self.assertEqual((payload/str(m.BRIDGE).lstrip('/')).read_bytes(),bridge.read_bytes())
            launcher=(payload/'usr/local/bin/picom').read_text();self.assertIn('exec /usr/libexec/desert-original-binaries/picom "$@"',launcher)
            self.assertIn('${LD_PRELOAD:+:$LD_PRELOAD}',launcher);self.assertIn('${DESERT_GLX_SOFTWARE_REBIND:-1}',launcher)
            self.assertNotIn('/etc/',launcher);self.assertFalse(r['production_ready']);self.assertIn('libepoxy.so.0()(64bit)',r['requires'])
            rows=json.loads((payload/'opt/desert-compat/helper-manifest.json').read_text());self.assertEqual(rows[0]['runtime_binary'],'/usr/libexec/desert-original-binaries/picom')
            self.assertNotIn('usr/local/bin/picom',hashes)
    def test_unaccepted_binary_source_or_original_change_rejected_before_relocation(self):
        for field in ['actual_visual_checks_passed','native_Fedora_build','library_sha256','source_C_sha256','original_picom_elf_sha256']:
            with self.subTest(field=field),tempfile.TemporaryDirectory() as tmp:
                payload,bridge,receipt,hashes=self.fixture(tmp);r=json.loads(receipt.read_text());r[field]=False if isinstance(r[field],bool) else 'wrong';receipt.write_text(json.dumps(r))
                with self.assertRaises(RuntimeError):m.package_bridge(payload,hashes,bridge,receipt)
                self.assertEqual((payload/'usr/local/bin/picom').read_bytes(),b'unchanged-original-compositor')

    def test_native_image_contains_packaging_module_receipt_and_source(self):
        root=Path(__file__).resolve().parents[1]
        docker=(root/'ci/Dockerfile.desert-repair').read_text()
        for name in ['package_glx_bridge.py','glx-bridge-validated.json','glx_software_rebind.c']:
            self.assertIn('ci/'+name,docker)
        builder=(root/'ci/build_original_eval_rpm.py').read_text()
        self.assertIn('Path("/opt/desert-compat/libdesert-glx-software-rebind.so").unlink()',builder)

    def test_original_compositor_may_be_outside_historical_helper_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload,bridge,receipt,hashes=self.fixture(tmp)
            manifest=payload/'opt/desert-compat/helper-manifest.json'
            manifest.write_text(json.dumps([{'name':'desert-settings','sha256':'unchanged'}]))
            class R:stdout=''
            with patch.object(m.subprocess,'run',return_value=R()):m.package_bridge(payload,hashes,bridge,receipt)
            self.assertEqual(json.loads(manifest.read_text()),[{'name':'desert-settings','sha256':'unchanged'}])
            self.assertTrue((payload/'usr/libexec/desert-original-binaries/picom').is_file())
