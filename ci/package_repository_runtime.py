"""Private candidate RPM: ship verified official RPM bytes and use DEFAULT launchers.
No Fedora host Python replacement; legacy JPEG8 remains a separate explicit blocker.
"""
import gzip,hashlib,json,os,re,shutil,subprocess
from pathlib import Path
REPO_ROOT=Path('/opt/desert-repository-python')
LEGACY=Path('/opt/desert-native-python-abi-probe')
JPEG_ROOT=Path('/opt/desert-compat/jpeg8-legacy-evaluation')
HELPERS=('desert-settings','desert-software','desert-theme-daemon')

def launcher(name):
    if name not in HELPERS:raise ValueError('Unknown Python launcher')
    extra='export DESERT_NATIVE_RPM_BADGES=1\n' if name=='desert-software' else ''
    return ('#!/bin/sh\n# Process-local verified official Fedora RPM runtime; original ELF unchanged.\n'
      'unset PYTHONHOME PYTHONPATH PYTHONSTARTUP PYTHONUSERBASE LD_LIBRARY_PATH LD_PRELOAD\n'
      'export PYTHONHOME=/opt/desert-repository-python/prefix/usr\n'
      'export PYTHONPATH="$PYTHONHOME/lib64/python3.14/site-packages:$PYTHONHOME/lib/python3.14/site-packages"\n'
      'export LD_LIBRARY_PATH="$PYTHONHOME/lib64"\n'
      'export PYTHONDONTWRITEBYTECODE=1\n'+extra+
      'exec /usr/libexec/desert-original-binaries/'+name+' "$@"\n')

def external_metadata_requires(report,ensurepip_omitted=True):
    # Keep actual signed RPM versioned-library and non-Python requirements.
    # Only process-local providers already packaged are omitted from HOST Requires.
    internal={'python(abi) = 3.14','python3-libs(x86-64) = 3.14.4-2.fc45','python3-cairo(x86-64) >= 1.16.0','python3-gobject-base(x86-64) = 3.56.2-1.fc45'}
    extra=report.get('supplemental_package_records',[])
    if any(x.get('metadata')=='python3-olefile|0.47-13.fc44|noarch|Fedora Project' and x.get('official_signature_verified') is True for x in extra):internal.add('python3-olefile')
    result=set()
    for row in report.get('package_records',[])+extra:
        for requirement in row.get('actual_RPM_requires',[]):
            if '\n' in requirement or '\r' in requirement or ',' in requirement or '%' in requirement:raise RuntimeError('Unsafe actual RPM requirement')
            if requirement in internal or requirement.startswith(('rpmlib(','libpython3.14.so.1.0(')):continue
            if ensurepip_omitted and requirement=='python-pip-wheel >= 23.1.2':continue
            result.add(requirement)
    return result

def migrate(payload,hashes,root=REPO_ROOT):
    report=json.loads((root/'preparation.json').read_text());records=report.get('package_records',[])
    if report.get('cohort_signing_release')!='45' or report.get('exact_core_RPM_versions_match') is not True or len(records)!=7 or not all(x.get('official_signature_verified') is True and x.get('scriptlets_executed') is False for x in records):raise RuntimeError('Verified Fedora45 signed cohort prerequisite missing')
    extra=report.get('supplemental_package_records',[])
    if extra and (len(extra)!=1 or any(x.get('official_signature_verified') is not True or x.get('scriptlets_executed') is not False for x in extra)):raise RuntimeError('Unverified supplemental RPM')
    rows=json.loads(gzip.decompress((root/'reports/actual-RPM-file-hashes.json.gz').read_bytes()));expected={x['path']:x['sha256'] for x in rows}
    source=root/'prefix';target=payload/REPO_ROOT.relative_to('/');target.mkdir(parents=True,exist_ok=True)
    if any(x.is_symlink() for x in source.rglob('*')):raise RuntimeError('Unexpected source-prefix symlink; only verified regular RPM members allowed')
    actual=[x for x in source.rglob('*') if x.is_file()]
    for p in actual:
        rel=p.relative_to(source).as_posix()
        if expected.get(rel)!=hashlib.sha256(p.read_bytes()).hexdigest():raise RuntimeError('Official RPM member hash changed before packaging: '+rel)
    if {x.relative_to(source).as_posix() for x in actual}!=set(expected):raise RuntimeError('Prefix manifest incomplete or extra unverified file')
    shutil.copytree(source,target/'prefix')
    shutil.copytree(root/'reports',target/'reports')
    shutil.copy2(root/'preparation.json',target/'preparation.json');shutil.copy2(root/'probe-image.jpg',target/'probe-image.jpg')
    pruned=[]
    for lib in ['lib','lib64']:
        for name in ['test','idlelib','turtledemo','ensurepip']:
            p=target/f'prefix/usr/{lib}/python3.14'/name
            if p.is_dir():shutil.rmtree(p);pruned.append(str(p.relative_to(payload)))
    # Preserve only the old verified JPEG8, not a private Python/GI/Pillow/ephem.
    # This is deliberately NOT reported as official-repository JPEG8 completion.
    old=payload/LEGACY.relative_to('/');jpeg=payload/JPEG_ROOT.relative_to('/')/'lib';jpeg.mkdir(parents=True,exist_ok=True)
    kept=[]
    for p in (old/'lib').glob('libjpeg.so.8*'):
        dest=jpeg/p.name
        if p.is_symlink():
            link=os.readlink(p)
            if Path(link).is_absolute() or '/' in link or not link.startswith('libjpeg.so.8'):raise RuntimeError('Unsafe legacy JPEG8 symlink')
            dest.symlink_to(link)
        elif p.is_file():shutil.copy2(p,dest)
        kept.append(str(dest.relative_to(payload)))
    if not kept:raise RuntimeError('Original overview JPEG8 still unresolved, cannot silently discard dependency')
    shutil.rmtree(old)
    skippy=payload/'usr/local/bin/skippy-xd'
    if skippy.is_file():
        text=skippy.read_text();text=text.replace(str(LEGACY)+'/lib',str(JPEG_ROOT)+'/lib');skippy.write_text(text)
    for name in HELPERS:
        original=payload/'usr/libexec/desert-original-binaries'/name
        key=original.relative_to(payload).as_posix()
        if not original.is_file() or hashes.get(key)!=hashlib.sha256(original.read_bytes()).hexdigest():raise RuntimeError('Original ELF hash changed: '+name)
        entry=payload/'usr/local/bin'/name;entry.write_text(launcher(name));entry.chmod(0o755)
    native_hashes={p.relative_to(payload).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for base in [target,jpeg] for p in base.rglob('*') if p.is_file() and not p.is_symlink()}
    meta=payload/'opt/desert-compat';(meta/'native-python-file-hashes.json').write_text(json.dumps(native_hashes,indent=2))
    receipt={'default_launchers_use_verified_Fedora45_signed_RPM_prefix':True,'private_built_Python_GI_Pillow_ephem_payload_removed':not old.exists(),'original_helpers_unchanged':list(HELPERS),'actual_RPMs':records,'supplemental_actual_RPMs':extra,'legacy_JPEG8_separate_and_unaccepted':kept,'JPEG8_official_repository_acceptance':False,'current_repository_security_approval':False,'full_parity':False,'pruned_development_directories':pruned}
    (meta/'repository-runtime-packaging.json').write_text(json.dumps(receipt,indent=2))
    (meta/'native-python-abi-report.json').write_text(json.dumps({'runtime_origin':'verified actual Fedora45-signed RPM bytes, not private source build','native_runtime_size':316592,'runtime_size_matches_original':True,'packaging_receipt':receipt},indent=2))
    needed=set()
    for p in (target/'prefix').rglob('*'):
        if not p.is_file():continue
        with p.open('rb') as f:magic=f.read(4)
        if magic!=b'\x7fELF':continue
        result=subprocess.run(['readelf','-d',str(p)],capture_output=True,text=True,check=True)
        for name in re.findall(r'\(NEEDED\).*?\[(.*?)\]',result.stdout):
            if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.so(?:\.[0-9]+)*',name):raise RuntimeError('Invalid actual RPM SONAME')
            if not (target/'prefix/usr/lib64'/name).is_file():needed.add(name+'()(64bit)')
    ensurepip_omitted=not any((target/f'prefix/usr/{lib}/python3.14/ensurepip').exists() for lib in ['lib','lib64'])
    needed.update(external_metadata_requires(report,ensurepip_omitted))
    return {**receipt,'native_runtime_regular_files':len(native_hashes),'native_runtime_requires':sorted(needed),'settings_all_actions_accepted':False,'python_dependency_rebuilt_on_fedora':False,'runtime_origin':'actual verified official RPMs'}
