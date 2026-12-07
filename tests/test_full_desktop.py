import importlib.util
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
spec=importlib.util.spec_from_file_location('full_desktop',ROOT/'scripts/extract_desert_desktop_full.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class FullDesktopSelection(unittest.TestCase):
    def test_original_video_and_complete_themes_are_selected(self):
        for p in ['usr/share/backgrounds/DESERT-v1.jpg','usr/share/desert-lightdm/themes/desert/img/video.mp4',
                  'usr/share/fonts/truetype/DESERT/DESERT.ttf','usr/share/icons/DESERT/actions/foo.svg',
                  'usr/lib/x86_64-linux-gnu/xfce4/panel/plugins/libdesertdatetime.so',
                  'etc/lightdm/desert-lightdm.yml','usr/share/xgreeters/desert-lightdm.desktop',
                  'home/desert/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml',
                  'etc/skel/.config/picom/picom.conf','usr/share/doc/web-greeter/copyright',
                  'usr/share/plymouth/themes/desert/logo.png','home/desert/sources/plugin.c']:
            with self.subTest(path=p):self.assertTrue(m.selected(p))
    def test_original_skippy_helper_is_not_omitted_because_it_lives_in_usr_bin(self):
        self.assertTrue(m.selected('usr/bin/skippy-xd'))
        self.assertTrue(m.selected('home/desert/.config/skippy-xd/skippy-xd.rc'))
        self.assertFalse(m.selected('usr/bin/unrelated'))

    def test_no_browser_credentials_network_or_path_escape(self):
        for p in ['home/desert/.mozilla/key4.db','home/desert/.ssh/id_ed25519',
                  'home/desert/.cache/source.py','home/desert/.config/chromium/Default/Preferences',
                  'etc/NetworkManager/system-connections/wifi.nmconnection','root/.bash_history',
                  '../etc/shadow','/etc/shadow','usr/share/themes/../secret',
                  'usr/share/icons/evil\nname','usr/bin/apt','var/log/auth.log']:
            with self.subTest(path=p):self.assertFalse(m.selected(p))
    def test_build_sources_and_attribution_can_be_reviewed(self):
        self.assertTrue(m.source_or_legal('usr/lib/desert-lightdm/browser/browser.py'))
        self.assertTrue(m.source_or_legal('usr/share/doc/web-greeter/copyright'))
        self.assertFalse(m.source_or_legal('usr/share/backgrounds/clip.mp4'))


if __name__=='__main__':unittest.main()
