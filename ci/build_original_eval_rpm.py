#!/usr/bin/env python3
"""Private-evaluation RPM from original ISO bytes, NOT a native-source rebuild.
Never replaces Fedora core libraries, auto-enables sessions, or claims redistribution clearance.
"""
from pathlib import Path
import configparser,hashlib,json,os,shutil,subprocess,sys

ALIASES={'thunar.desktop':['org.xfce.Thunar.desktop','thunar.desktop'],
 'chromium.desktop':['chromium-browser.desktop','chromium.desktop'],
 'xfce4-terminal.desktop':['org.xfce.Terminal.desktop','xfce4-terminal.desktop'],
 'xfce4-screenshooter.desktop':['org.xfce.Screenshooter.desktop','xfce4-screenshooter.desktop']}

def selected(path):
    p=Path(path);parts=p.parts
    if os.environ.get("DESERT_TEST_FOCUS") in ["repository-exporter-actions-only","repository-python-actions-only","repository-settings-actions-only","repository-packaged-launchers-only"] and (path.startswith("usr/lib64/libappmenu") or path=="usr/lib64/gtk-3.0/modules/libappmenu-gtk-module.so"):return False
    if p.name=='icon-theme.cache' or p.suffix=='.cache':return False
    if path.startswith(('opt/desert-compat/','usr/local/bin/','usr/lib64/xfce4/panel/plugins/','usr/share/xfce4/panel/plugins/')):return True
    if path.startswith('usr/lib64/gtk-3.0/modules/') and 'appmenu' in p.name:return True
    if path.startswith('usr/lib64/libappmenu'):return True
    if path.startswith('usr/libexec/desert-original-'):return True
    if path.startswith('usr/share/applications/') and p.name.startswith('desert-'):return True
    if path.startswith('usr/share/glib-2.0/schemas/') and any(n in p.name for n in ['desert','appmenu']):return True
    if path.startswith(('usr/share/themes/','usr/share/icons/')):return len(parts)>3 and parts[3].startswith('DESERT')
    if path.startswith('usr/share/fonts/truetype/DESERT/'):return True
    if path.startswith('usr/share/backgrounds/DESERT'):return True
    if path.startswith(('usr/share/desert','usr/share/xfdashboard/')):return True
    return False


NATIVE_PREFIX=Path('/opt/desert-native-python-abi-probe')

def native_settings_runtime(payload,hashes,native=NATIVE_PREFIX,report_path=Path('/report/native-python-abi-report.json')):
    """Keep the original UI ELF unchanged; isolate its Fedora-built Python dependency."""
    report=json.loads(report_path.read_text())
    if not report.get('runtime_size_matches_original') or not report.get('native_gi_smoke',{}).get('native_gi_import'):
        raise RuntimeError('Native Python/GI not verified; refusing an untested runtime launcher')
    for p in native.rglob('*'):
        if p.is_symlink() and not p.resolve().is_relative_to(native.resolve()):raise ValueError('External native runtime symlink')
    target=payload/str(NATIVE_PREFIX).lstrip('/');shutil.copytree(native,target,symlinks=True)
    pruned=[]
    for name in ['test','idlelib','turtledemo','ensurepip']:
        directory=target/'lib/python3.14'/name
        if directory.is_dir():shutil.rmtree(directory);pruned.append(name)
    # Only newly compiled native dependencies may be stripped, never original ISO ELFs.
    needed=set()
    for p in target.rglob('*'):
        if p.is_file() and not p.is_symlink():
            with p.open('rb') as f:magic=f.read(4)
            if magic==b'\x7fELF':
                subprocess.run(['strip','--strip-unneeded',str(p)],check=True)
                dynamic=subprocess.run(['readelf','-d',str(p)],check=True,capture_output=True,text=True).stdout
                import re
                for name in re.findall(r'\(NEEDED\).*?\[(.*?)\]',dynamic):
                    if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.so(?:\.[0-9]+)*',name):raise ValueError('Invalid native SONAME')
                    if not (target/'lib'/name).exists():needed.add(name+'()(64bit)')
    original=payload/'usr/local/bin/desert-settings'
    relocated=payload/'usr/libexec/desert-original-binaries/desert-settings';relocated.parent.mkdir(parents=True,exist_ok=True)
    original.rename(relocated)
    original_key='usr/local/bin/desert-settings';relocated_key=relocated.relative_to(payload).as_posix()
    expected=hashes.pop(original_key)
    assert hashlib.sha256(relocated.read_bytes()).hexdigest()==expected
    hashes[relocated_key]=expected
    original.write_text('#!/bin/sh\n# Compatibility launcher only; original Settings UI is not replaced.\n'
        'unset PYTHONSTARTUP\n'
        'export PYTHONHOME=/opt/desert-native-python-abi-probe\n'
        'export PYTHONPATH="$PYTHONHOME/lib/python3.14/site-packages:$PYTHONHOME/lib64/python3.14/site-packages"\n'
        'if [ "${DESERT_SETTINGS_DIAGNOSTICS:-0}" = 1 ]; then export PYTHONVERBOSE=1; fi\n'
        'export LD_LIBRARY_PATH="/opt/desert-native-python-abi-probe/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"\n'
        'exec /usr/libexec/desert-original-binaries/desert-settings "$@"\n');original.chmod(0o755)
    additional=[]
    skippy=payload/'usr/local/bin/skippy-xd'
    if skippy.exists():
        if not report.get('native_jpeg8',{}).get('upstream_ctest_passed') or not (target/'lib/libjpeg.so.8').exists():
            raise RuntimeError('Original skippy needs verified native JPEG8; never symlink JPEG6 or copy Ubuntu runtime')
        dst=payload/'usr/libexec/desert-original-binaries/skippy-xd';skippy.rename(dst)
        key=dst.relative_to(payload).as_posix();expected_skippy=hashes.pop('usr/local/bin/skippy-xd')
        assert hashlib.sha256(dst.read_bytes()).hexdigest()==expected_skippy;hashes[key]=expected_skippy
        skippy.write_text('#!/bin/sh\n# Native-library compatibility only; original overview ELF unchanged.\n'
            'export LD_LIBRARY_PATH="/opt/desert-native-python-abi-probe/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"\n'
            'exec /usr/libexec/desert-original-binaries/skippy-xd "$@"\n');skippy.chmod(0o755)
        additional.append('skippy-xd')
    meta=payload/'opt/desert-compat';manifest=meta/'helper-manifest.json'
    helpers=json.loads(manifest.read_text())
    # The original Software and theme daemon share Settings' exact embedded-Python
    # ABI. Scope the SAME Fedora-built dependency to their processes, not system Python.
    import re
    for row in helpers:
        name=row['name']
        if name not in ['desert-software','desert-theme-daemon']:continue
        if row.get('needed')!=['libpython3.14.so.1.0','libc.so.6']:
            raise RuntimeError('Unexpected Python helper dependencies: '+name)
        symbols=row.get('python_runtime_symbols',[])
        sizes=[]
        for symbol in symbols:
            fields=symbol.split()
            if len(fields)>=8 and fields[-1]=='_PyRuntime':sizes.append(int(fields[2],0))
        if sizes!=[report.get('native_runtime_size')] or not report.get('native_runtime_size'):
            raise RuntimeError('Python helper runtime ABI size unverified: '+name)
        entrypoint=payload/'usr/local/bin'/name
        if hashlib.sha256(entrypoint.read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('Original helper hash changed: '+name)
        dst=payload/'usr/libexec/desert-original-binaries'/name;entrypoint.rename(dst)
        key=dst.relative_to(payload).as_posix();expected_helper=hashes.pop('usr/local/bin/'+name);hashes[key]=expected_helper
        launcher=original.read_text().replace('/usr/libexec/desert-original-binaries/desert-settings','/usr/libexec/desert-original-binaries/'+name)
        entrypoint.write_text(launcher);entrypoint.chmod(0o755);additional.append(name)
    for row in helpers:
        if row['name']=='desert-settings':row.update(runtime_binary='/'+relocated_key,entrypoint='/usr/local/bin/desert-settings',compatibility_launcher=True)
        elif row['name'] in additional:row.update(runtime_binary='/usr/libexec/desert-original-binaries/'+row['name'],entrypoint='/usr/local/bin/'+row['name'],compatibility_launcher=True)
    manifest.write_text(json.dumps(helpers,indent=2));hashes['opt/desert-compat/helper-manifest.json']=hashlib.sha256(manifest.read_bytes()).hexdigest()
    (meta/'native-python-abi-report.json').write_text(json.dumps(report,indent=2))
    native_hashes={p.relative_to(payload).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in target.rglob('*') if p.is_file() and not p.is_symlink()}
    (meta/'native-python-file-hashes.json').write_text(json.dumps(native_hashes,indent=2))
    return {'python_dependency_rebuilt_on_fedora':True,'ubuntu_runtime_used':False,'original_settings_elf_sha256':expected,
      'original_settings_elf_relocated_unchanged':'/'+relocated_key,'native_runtime_regular_files':len(native_hashes),
      'settings_all_actions_accepted':False,'additional_native_compatibility_launchers':additional,'native_runtime_requires':sorted(needed),'native_development_only_directories_omitted':pruned}


def main():
    assert os.environ.get('GITHUB_ACTIONS')=='true','Disposable Actions build only'
    source=Path(sys.argv[1]);top=Path('/var/tmp/original-rpmbuild');payload=top/'payload'
    for name in ['BUILD','BUILDROOT','RPMS','SOURCES','SPECS','SRPMS']:(top/name).mkdir(parents=True,exist_ok=True)
    payload.mkdir(exist_ok=True);hashes={};links=[]
    for src in sorted(source.rglob('*')):
        rel=src.relative_to(source).as_posix()
        if not selected(rel):continue
        dest=payload/rel
        if src.is_symlink():
            # Only retain safe asset links whose target is also in the private payload selection.
            target=src.resolve()
            if not target.is_relative_to(source.resolve()):raise ValueError('External stage symlink')
            target_rel=target.relative_to(source.resolve()).as_posix()
            if not selected(target_rel) and not (target_rel.startswith('usr/share/icons/') and Path('/'+target_rel).exists()):continue
            dest.parent.mkdir(parents=True,exist_ok=True);dest.symlink_to(os.readlink(src));links.append(rel)
        elif src.is_file():
            dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
            hashes[rel]=hashlib.sha256(src.read_bytes()).hexdigest()
    native_status=native_settings_runtime(payload,hashes)
    repository_candidate=os.environ.get('DESERT_TEST_FOCUS')=='repository-packaged-launchers-only'
    if repository_candidate:
        from package_repository_runtime import migrate
        native_status=migrate(payload,hashes)
        libexec=payload/'usr/libexec';libexec.mkdir(parents=True,exist_ok=True)
        shutil.copy2('/project/scripts/application_identity.py',libexec/'desert-application-identity.py')
        identity=payload/'usr/bin/desert-application-identity';identity.parent.mkdir(parents=True,exist_ok=True)
        identity.write_text('#!/bin/sh\nunset PYTHONHOME PYTHONPATH LD_LIBRARY_PATH LD_PRELOAD\nexec /usr/bin/python3 -I /usr/libexec/desert-application-identity.py "$@"\n');identity.chmod(0o755)
        addon=payload/'opt/desert-compat/powertools-addon';shutil.copytree('/project/src/powertools_addon',addon,ignore=shutil.ignore_patterns('__pycache__'))
        entry=payload/'usr/local/bin/desert-power-tools';entry.write_text('#!/bin/sh\nunset PYTHONHOME PYTHONPATH LD_LIBRARY_PATH LD_PRELOAD\nexec /usr/bin/python3 -I /opt/desert-compat/powertools-addon/powertools.py "$@"\n');entry.chmod(0o755)
        desktop=payload/'usr/share/applications/desert-power-tools.desktop';desktop.parent.mkdir(parents=True,exist_ok=True)
        desktop.write_text('[Desktop Entry]\nType=Application\nName=Power Tools (DesertOS add-on)\nExec=/usr/local/bin/desert-power-tools\nIcon=preferences-system\nStartupWMClass=desert-power-tools\nCategories=System;Settings;\n')
        additive=[identity,libexec/'desert-application-identity.py',entry,desktop,*[p for p in addon.rglob('*') if p.is_file()]]
        (payload/'opt/desert-compat/additive-tools-hashes.json').write_text(json.dumps({p.relative_to(payload).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in additive},indent=2))

    from package_glx_bridge import package_bridge
    glx_status=package_bridge(payload,hashes)
    from package_fedora_backend import package_backend
    software_status=package_backend(payload)
    # Builder copy must not masquerade as a preexisting host file in rollback tests.
    Path("/opt/desert-compat/libdesert-glx-software-rebind.so").unlink()
    # Remove the builder-only unowned prefix before RPM install/rollback verification.
    shutil.rmtree(NATIVE_PREFIX)
    if repository_candidate:
        # Remove builder-only unowned prefix before install/rollback, exactly as
        # for the older private prefix; candidate RPM must own what is tested.
        shutil.rmtree('/opt/desert-repository-python')

    tool=payload/'usr/bin/desert-original-profile';tool.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2('/project/scripts/original_profile.py',tool);tool.chmod(0o755)
    apps=Path('/usr/share/applications');alias_status={}
    for name,candidates in ALIASES.items():
        if (apps/name).exists():alias_status[name]='native existing';continue
        target=next((n for n in candidates if (apps/n).is_file()),None)
        if target:
            dst=payload/'usr/share/applications'/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.symlink_to(target)
            alias_status[name]='Fedora filename alias -> '+target
        else:alias_status[name]='unresolved'
    meta=payload/'opt/desert-compat'
    (meta/'native-desktop-aliases.json').write_text(json.dumps(alias_status,indent=2))
    # Each packaged byte is verified again after installation; no stripping/rewriting original ELFs.
    (meta/'rpm-original-file-hashes.json').write_text(json.dumps(hashes,indent=2))
    files=[]
    for p in sorted(payload.rglob('*')):
        if p.is_file() or p.is_symlink():
            name=p.relative_to(payload).as_posix()
            assert '\n' not in name and '"' not in name and '%' not in name
            files.append('"/'+name+'"')
    (top/'SOURCES/files.list').write_text('\n'.join(files)+'\n')
    requires=sorted(set((source/'opt/desert-compat/runtime-provides.txt').read_text().splitlines())|set(native_status['native_runtime_requires'])|set(glx_status['requires']))
    spec='''Name: desert-original-evaluation
Version: 5.5.10
Release: 1%{?dist}
Summary: PRIVATE EVALUATION of original DesertOS components on Fedora; incomplete port
License: LicenseRef-DesertOS-Private-Evaluation-Unreviewed
URL: https://github.com/pistislitae/RAPort-OS
AutoReqProv: no
%global debug_package %{nil}
%global __os_install_post %{nil}
Requires: python3, procps-ng, xfce4-panel, xfwm4, xfdesktop, thunar, gtk3, chromium, xfce4-terminal, mousepad, xfce4-screenshooter, mpv, gstreamer1-plugins-base, gstreamer1-plugins-good, openh264, gstreamer1-plugin-openh264, gstreamer1-plugins-bad-free, mesa-libEGL, dnf5, python3-rpm, appstream, appstream-data, flatpak, flatpak-libs, polkit
Requires: '''+', '.join(requires)+'''
%description
Original unchanged ISO ELFs and desktop assets for this user's isolated private evaluation.
This is binary compatibility packaging, NOT a native-source rebuild, production release,
license clearance, or a claim of complete DesertOS parity. No PAM/LightDM or system services
are enabled. No Fedora system Python/core libraries are replaced. An explicitly isolated
Python prefix may be bundled from signature-verified official RPM payloads. Corresponding custom source
and complete rights are unresolved; keep the RPM encrypted and do not publicly redistribute.
%prep
%build
%install
mkdir -p %{buildroot}
cp -a '''+str(payload)+'''/. %{buildroot}/
%files -f '''+str(top/'SOURCES/files.list')+'\n'
    (top/'SPECS/original.spec').write_text(spec)
    subprocess.run(['rpmbuild','--define','_topdir '+str(top),'--define','_build_id_links none','-bb',str(top/'SPECS/original.spec')],check=True)
    out=Path('/opt/desert-packages');out.mkdir(exist_ok=True)
    for p in (top/'RPMS').rglob('*.rpm'):shutil.copy2(p,out/p.name)
    (out/'packaging-status.json').write_text(json.dumps({'mode':'private original-binary evaluation RPM; not native source rebuild',
      'license_cleared_for_redistribution':False,'production_ready':False,'native_aliases':alias_status,
      'native_settings_compatibility':native_status,'native_glx_compatibility':glx_status,'native_software_backend':software_status,'original_regular_files':len(hashes),'safe_asset_links':len(links),'core_ubuntu_runtime_libraries_bundled':False},indent=2))
    shutil.rmtree(top)

if __name__=='__main__':main()
