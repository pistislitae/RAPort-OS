#!/usr/bin/env python3
"""Build source-based native Fedora45 RPMs. Run only in disposable Actions builder."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

R = Path.cwd()
TOP = R / 'work/addons-rpmbuild'
OUT = R / 'artifacts/fedora45-addons'
SOURCES = {
    'blur-glassy': ('L4ki/Blur-Glassy', 'd93ae07b932d5363289adfe8059c3d149f73f475'),
    'appmenu': ('rilian-la-te/vala-panel-appmenu', '8c8e788bf04c8c2911b72a24e3b79842d5b2b286'),
    'xwinwrap': ('mmhobi7/xwinwrap', '391519d3bb53e981218de41a37d1f0f95aef3d17'),
}


def run(*args, **kw):
    subprocess.run(args, check=True, **kw)


def source(name):
    repo, commit = SOURCES[name]
    dest = R / 'work/addon-sources' / name
    dest.mkdir(parents=True, exist_ok=True)
    run('git', 'init', '-q', str(dest))
    run('git', '-C', str(dest), 'remote', 'add', 'origin', 'https://github.com/' + repo + '.git')
    run('git', '-C', str(dest), 'fetch', '--depth=1', 'origin', commit)
    run('git', '-C', str(dest), 'checkout', '--detach', '-q', commit)
    actual = subprocess.check_output(['git', '-C', str(dest), 'rev-parse', 'HEAD'], text=True).strip()
    assert actual == commit
    return dest


def package(name, version, license_id, summary, root, build='', install='', requires='', noarch=False):
    archive = TOP / 'SOURCES' / f'{name}-{version}.tar.gz'
    with tarfile.open(archive, 'w:gz') as tar:
        tar.add(root, arcname=f'{name}-{version}', filter=lambda m: None if '/.git' in m.name else m)
    spec = f'''Name: {name}
Version: {version}
Release: 1%{{?dist}}
Summary: {summary}
License: {license_id}
URL: https://github.com/pistislitae/RAPort-OS
Source0: %{{name}}-%{{version}}.tar.gz
{('BuildArch: noarch' if noarch else '')}
BuildRequires: gcc, make, meson, ninja-build, vala, gettext, pkgconf-pkg-config
BuildRequires: gtk3-devel, xfce4-panel-devel, xfconf-devel, libwnck3-devel
BuildRequires: libX11-devel, libXext-devel, libXrender-devel, redhat-rpm-config
{requires}
%description
{summary}. Evaluation build for Fedora 45. Not original DesertOS software,
not full behavioral parity. Source and attribution are included in the SRPM.
%prep
%autosetup
%build
{build}
%install
{install}
# Own installed files only, never Fedora's /usr/bin or /usr/lib* directories.
find %{{buildroot}} \\( -type f -o -type l \\) -printf '\"/%%P\"\\n' > %{{name}}.files
%files -f %{{name}}.files
%license LICENSE
'''
    path = TOP / 'SPECS' / (name + '.spec'); path.write_text(spec)
    run('rpmbuild', '--define', '_topdir ' + str(TOP), '--define', '_build_id_links none', '-ba', str(path))


def main():
    release = Path('/etc/os-release').read_text()
    assert 'ID=fedora\n' in release and 'VERSION_ID=45\n' in release
    for d in ['BUILD', 'BUILDROOT', 'RPMS', 'SOURCES', 'SPECS', 'SRPMS']:
        (TOP / d).mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    # Source-only upstream, GPLv3 attribution retained; Plasma runtime is NOT pulled into XFCE.
    blur = source('blur-glassy')
    # Corresponding source contains precisely the shipped themes, not unrelated
    # Plasma6 decoration bundles or large unused repo images.
    blur_sources = R / 'work/blur-glassy-corresponding-source'
    blur_sources.mkdir(exist_ok=True)
    for name in ['Blur-Glassy', 'Blur-Glassy-Plasma-V-2']:
        shutil.copytree(blur/name, blur_sources/name)
    for name in ['LICENSE', 'README.md']:
        shutil.copy2(blur/name, blur_sources/name)
    package('blur-glassy-plasma-theme', '20251208', 'GPL-3.0-only',
            'L4ki Blur-Glassy original Plasma theme data (not an XFCE plugin)', blur_sources,
            install='''mkdir -p %{buildroot}/usr/share/plasma/desktoptheme
cp -a Blur-Glassy Blur-Glassy-Plasma-V-2 %{buildroot}/usr/share/plasma/desktoptheme/''', noarch=True)
    # Explicitly labelled adaptation, derives palette from actual pinned upstream data.
    import configparser
    palette = configparser.ConfigParser(); palette.read(blur / 'Blur-Glassy/colors')
    def color(section, key):
        return 'rgb(' + palette[section][key] + ')'
    adapted = R / 'work/blur-glassy-xfce'; adapted.mkdir(exist_ok=True)
    shutil.copy2(blur / 'LICENSE', adapted / 'LICENSE')
    (adapted / 'UPSTREAM.md').write_text('Palette adapted from L4ki/Blur-Glassy at ' + SOURCES['blur-glassy'][1] + '\nOriginal adaptation by RAPort OS; no claim of pixel or compositor parity.\n')
    (adapted / 'gtk.css').write_text('''/* GPL-3.0-only; palette derived from L4ki Blur-Glassy. */
@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained.css");
@define-color theme_bg_color ''' + color('Colors:Window', 'BackgroundNormal') + ''';
@define-color theme_fg_color ''' + color('Colors:Window', 'ForegroundNormal') + ''';
@define-color theme_selected_bg_color ''' + color('Colors:Selection', 'BackgroundNormal') + ''';
window, .background { background-color: @theme_bg_color; color: @theme_fg_color; }
.xfce4-panel { background-color: alpha(@theme_bg_color, 0.78); color: @theme_fg_color; }
.xfce4-panel button { background: transparent; border-radius: 9px; }
.xfce4-panel button:hover { background-color: alpha(@theme_selected_bg_color, 0.35); }
/* Plasma SVG widgets cannot be executed by GTK; actual blur needs a compositor. */
''')
    package('blur-glassy-xfce-adaptation', '0.1.0', 'GPL-3.0-only',
            'Explicit GTK3 palette adaptation of L4ki Blur-Glassy for XFCE', adapted,
            install='''mkdir -p %{buildroot}/usr/share/themes/Blur-Glassy-XFCE/gtk-3.0
install -m 0644 gtk.css %{buildroot}/usr/share/themes/Blur-Glassy-XFCE/gtk-3.0/
mkdir -p %{buildroot}/usr/share/doc/blur-glassy-xfce-adaptation
install -m 0644 UPSTREAM.md %{buildroot}/usr/share/doc/blur-glassy-xfce-adaptation/''', noarch=True)
    app = source('appmenu')
    package('raport-xfce-appmenu', '25.04', 'LGPL-3.0-or-later',
            'Upstream Vala Panel AppMenu, GTK3 exporter and registrar built for XFCE', app,
            build='''meson setup _build --prefix=/usr --libdir=lib64 --libexecdir=libexec --wrap-mode=nodownload -Dxfce=enabled -Dvalapanel=disabled -Dmate=disabled -Dbudgie=disabled -Dregistrar=enabled -Djayatana=disabled -Dappmenu-gtk-module=enabled -Dappmenu-gtk-module:gtk=3
meson compile -C _build -j 2''',
            install='''DESTDIR=%{buildroot} meson install -C _build
find %{buildroot} -type f \\( -name '*.a' -o -name '*.la' \\) -delete''',
            requires='Requires: xfce4-panel\nRequires: gtk3\nConflicts: xfce4-vala-panel-appmenu-plugin\nConflicts: appmenu-gtk-module')
    xwin = source('xwinwrap')
    # Source contains the full permission notice. Preserve verbatim in binary RPM.
    text = (xwin / 'xwinwrap.c').read_text()
    (xwin / 'LICENSE').write_text(text[:text.index('*/') + 2] + '\n')
    package('raport-xwinwrap', '0.9', 'HPND-sell-variant', 'Source-built X11 window embedder for optional video desktop', xwin,
            build='make CFLAGS="%{optflags}" LDFLAGS="%{build_ldflags}"',
            install='mkdir -p %{buildroot}/usr/bin\ninstall -m 0755 xwinwrap %{buildroot}/usr/bin/raport-xwinwrap')
    local = R / 'work/raport-xfce-addons'; local.mkdir(exist_ok=True)
    for src, dest in [('src/raport-datetime.c','raport-datetime.c'), ('scripts/desktop_addons.py','desktop_addons.py'), ('LICENSE','LICENSE'), ('docs/ADDONS-FEDORA45.md','README.md')]:
        shutil.copy2(R / src, local / dest)
    (local / 'raport-datetime.desktop').write_text('''[Xfce Panel]
Type=X-XFCE-PanelPlugin
Name=RAPort Date and Calendar
Comment=Original clock/calendar; not Desert Time
Icon=office-calendar
X-XFCE-Module=raportdatetime
X-XFCE-Internal=FALSE
X-XFCE-API=2.0
''')
    (local / 'raport-addons').write_text('#!/bin/sh\nexec python3 /usr/share/raport-addons/desktop_addons.py "$@"\n')
    (local / 'raport-video-autostart').write_text('''#!/usr/bin/python3
import json, os
from pathlib import Path
p=Path.home()/'.config/raport-addons/video.json'
a=json.loads(p.read_text())
os.execv('/usr/bin/raport-addons', ['raport-addons','video',a['file']])
''')
    package('raport-xfce-addons', '0.3.1', 'MIT', 'Original XFCE clock-calendar and optional video/global-menu setup helpers', local,
            build='gcc %{optflags} -Wall -Wextra -shared -fPIC raport-datetime.c -o libraportdatetime.so $(pkg-config --cflags --libs libxfce4panel-2.0 gtk+-3.0) %{build_ldflags}',
            install='''mkdir -p %{buildroot}/usr/lib64/xfce4/panel/plugins %{buildroot}/usr/share/xfce4/panel/plugins %{buildroot}/usr/share/raport-addons %{buildroot}/usr/bin %{buildroot}/usr/share/doc/raport-xfce-addons
install -m 0755 libraportdatetime.so %{buildroot}/usr/lib64/xfce4/panel/plugins/
install -m 0644 raport-datetime.desktop %{buildroot}/usr/share/xfce4/panel/plugins/
install -m 0644 desktop_addons.py %{buildroot}/usr/share/raport-addons/
install -m 0644 README.md %{buildroot}/usr/share/doc/raport-xfce-addons/
install -m 0755 raport-addons raport-video-autostart %{buildroot}/usr/bin/''',
            requires='Requires: python3\nRequires: xfce4-panel\nRequires: raport-xwinwrap\nRequires: mpv')
    for path in list((TOP / 'RPMS').rglob('*.rpm')) + list((TOP / 'SRPMS').glob('*.rpm')):
        if '-debuginfo-' not in path.name and '-debugsource-' not in path.name:
            shutil.copy2(path, OUT / path.name)
    provenance = {'target':'Fedora45-XFCE-X11', 'source_pins':SOURCES,
                  'contains_desertos_binaries':False, 'complete_desertos_parity':False,
                  'video_login_implemented':False, 'signed_release':False,
                  'appmenu_tag':'25.04 (upstream meson project version remains 24.02)',
                  'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('*.rpm')}}
    (OUT / 'build-provenance.json').write_text(json.dumps(provenance, indent=2))
    (OUT / 'SHA256SUMS').write_text(''.join(f'{h}  {n}\n' for n,h in provenance['sha256'].items()))
    shutil.copy2('/etc/os-release', OUT / 'os-release.txt')
    shutil.copy2(R/'docs/ADDONS-FEDORA45.md', OUT/'INSTALL.md')


if __name__ == '__main__':
    main()
