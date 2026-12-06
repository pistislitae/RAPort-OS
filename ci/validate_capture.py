#!/usr/bin/env python3
import json
from pathlib import Path
import sys
from PIL import Image, ImageStat

out, resolution, profile = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
expected = tuple(map(int, resolution.split('x')))
release = (out / 'os-release.txt').read_text()
assert 'ID=fedora\n' in release and 'VERSION_ID=45\n' in release, 'Desktop is not Fedora 45'
checks = []
for name in ['01-desktop', '02-files', '03-control-center', '04-applications']:
    path = out / (name + '.png')
    with Image.open(path) as image:
        assert image.size == expected, (path, image.size)
        deviation = sum(ImageStat.Stat(image.convert('RGB')).stddev)
        assert deviation > 20, 'Flat/blank image'
        checks.append({'image': path.name, 'size': list(image.size), 'color_deviation': deviation})
# Query recorded effective config, not just generated XML.
panel = (out / 'xfconf-xfce4-panel.txt').read_text()
for ident in range(1, 5):
    assert f'/panels/panel-{ident}/position' in panel, 'Missing effective panel'
windows = (out / 'windows.txt').read_text()
assert windows.count('xfce4-panel') >= 4, 'Four live panel windows not detected'
report = {
    'result': 'passed-runtime-smoke-checks', 'fedora_target': '45',
    'environment': 'Fedora userland container, XFCE components, D-Bus, Xvfb; host kernel shared',
    'profile': profile, 'resolution': resolution, 'screenshots': checks,
    'not_validated': ['physical GPU performance', 'boot/login/lock screen', 'Wayland',
                      'exact DESERT plugin behavior', 'pixel-identical upstream appearance'],
    'substitutions': ['built-in panel launchers', 'RAPort GTK control center',
                      'original static fallback wallpaper', 'no upstream global menu/weather/video wallpapers'],
}
(out / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
