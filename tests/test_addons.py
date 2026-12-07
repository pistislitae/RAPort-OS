import importlib.util
from pathlib import Path
import tempfile
import unittest

p=Path(__file__).resolve().parents[1]/'scripts/desktop_addons.py'
s=importlib.util.spec_from_file_location('desktop_addons',p)
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)


class AddonSafety(unittest.TestCase):
    def test_video_filename_is_a_single_argument_not_shell(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'clip; echo not-a-command.webm';p.touch()
            cmd=m.video_command(p)
            self.assertEqual(cmd[-2:],['--',str(p)])
            self.assertIn('--no-config',cmd)
            self.assertIn('--no-audio',cmd)
            # xwinwrap replaces a standalone WID, so use mpv's documented legacy
            # single-dash argument syntax, not a double-dash option missing '='.
            self.assertEqual(cmd[cmd.index('-wid')+1], 'WID')
            self.assertEqual(cmd[0],'/usr/bin/raport-xwinwrap')
    def test_geometry_rejects_options_and_shell(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'clip.webm';p.touch()
            for g in ['1920x1080;touch /tmp/fail','-fs','0x0+0+0','1920x1080+1+1']:
                with self.assertRaises(ValueError):m.video_command(p,g)
            self.assertIn('1280x720+0+0',m.video_command(p,'1280x720+0+0'))
    def test_remote_video_is_not_downloaded(self):
        with self.assertRaises(FileNotFoundError):m.video_command('https://example.com/video.webm')
    def test_directory_is_not_a_video_file(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):m.video_command(t)


if __name__=='__main__':unittest.main()
