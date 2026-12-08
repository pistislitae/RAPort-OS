import struct,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from x11_framebuffer_capture import read_framebuffer
class ActualFramebufferDecoder(unittest.TestCase):
    def test_decodes_native_stride_and_channels_without_reconstruction(self):
        # Tiny format-only fixture, never presented as runtime/image evidence.
        header=[100,7,2,24,2,1,0,0,32,0,32,32,8,4,0xff0000,0xff00,0xff,8,256,0,2,1,0,0,0]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.xwd';p.write_bytes(struct.pack('>25I',*header)+bytes([3,2,1,0,6,5,4,0]))
            im,m=read_framebuffer(p);self.assertEqual(list(im.getdata()),[(1,2,3),(4,5,6)]);self.assertFalse(m['image_reconstruction'])
    def test_rejects_truncated_or_unsupported_frame(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.xwd';p.write_bytes(b'not an XWD')
            with self.assertRaises(ValueError):read_framebuffer(p)
