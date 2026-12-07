#!/usr/bin/env python3
"""Actions-only re-extraction of the complete selected DesertOS desktop layer.

Never execute extracted components; never publish unencrypted original assets.
All selected regular files must fit the extraction budget or the job fails.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile

from audit_iso import download, NAME, BASE
from extract_desert_components import EXPECTED_SHA256, parse_listing, source_candidate

WORK = Path('work/desert-desktop-full')
OUT = Path('artifacts/desert-desktop-full')
MAX_EXTRACTED = 2 * 1024**3
MAX_EVIDENCE_COMPRESSED = 16 * 1024**2
PREFIXES = (
    'usr/share/themes/', 'usr/share/icons/', 'usr/share/fonts/',
    'usr/share/backgrounds/', 'usr/share/wallpapers/', 'usr/share/sounds/',
    'usr/share/desert', 'usr/lib/desert', 'usr/libexec/desert',
    'usr/local/bin/', 'usr/local/lib/desert', 'usr/local/share/',
    'usr/share/xfce4/', 'usr/share/xfwm4/', 'usr/share/xfdashboard/',
    'usr/share/lightdm/', 'usr/share/xgreeters/', 'usr/share/xsessions/',
    'usr/share/picom/', 'usr/share/plank/', 'usr/share/cortile/',
    'usr/share/plymouth/themes/', 'usr/share/grub/themes/', 'boot/grub/themes/',
    'etc/xdg/', 'etc/lightdm/', 'etc/picom/', 'etc/fonts/',
    'usr/lib/x86_64-linux-gnu/xfce4/', 'usr/lib/xfce4/',
    'usr/lib/x86_64-linux-gnu/gtk-3.0/modules/',
)
HOME_PREFIXES = ('.themes/', '.icons/', '.fonts/', '.local/share/themes/',
                 '.local/share/icons/', '.local/share/fonts/', '.local/share/xfce4/',
                 '.config/xfce4/', '.config/picom/', '.config/autostart/',
                 '.config/cortile/', '.config/xfdashboard/', '.config/skippy-xd/', '.config/gtk-3.0/')


def selected(name):
    p=PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or any(c in name for c in ['\n','\r','\x00']):
        return False
    if name.startswith(('root/','var/log/','etc/NetworkManager/','etc/ssh/')):
        return False
    if name.startswith(('home/','etc/skel/')):
        rel='/'.join(p.parts[2:])
        if rel.startswith(('.cache/','.config/chromium/','.mozilla/','.ssh/','.gnupg/','.local/share/keyrings/')): return False
        return rel.startswith(HOME_PREFIXES) or rel.startswith('.config/desert') or source_candidate(name)
    # Static ABI reference only: never stage Ubuntu libpython into the Fedora runtime.
    if re.fullmatch(r'usr/lib/x86_64-linux-gnu/libpython3\.(?:13|14|15)\.so\.\d+\.\d+',name):return True
    if re.fullmatch(r'usr/include/python3\.(?:13|14|15)/(?:patchlevel|pyconfig)\.h',name):return True
    if re.fullmatch(r'usr/lib/python3\.(?:13|14|15)/(?:_sysconfigdata[^/]*\.py|config-[^/]+/Makefile)',name):return True
    if name in {'usr/bin/skippy-xd','usr/local/bin/skippy-xd'}:return True
    if name.startswith(PREFIXES): return True
    if name.startswith(('usr/lib/','usr/libexec/')) and (p.name.startswith('libappmenu') or p.name=='appmenu-registrar'): return True
    if name.startswith(('usr/bin/','usr/libexec/')) and p.name.startswith(('desert','video-wallpapers','xwinwrap','picom','cortile','widget')): return True
    if name.startswith(('usr/src/','usr/local/src/','opt/')) and ('desert' in name.lower() or 'picom' in name.lower() or 'cortile' in name.lower()): return True
    if name.startswith('usr/share/doc/') and p.name.lower().split('.')[0] in {'copyright','license','licence','copying','authors'}: return True
    if name.startswith('usr/share/licenses/'): return True
    if name.startswith(('usr/share/applications/','usr/share/glib-2.0/schemas/','usr/share/dbus-1/','etc/systemd/','usr/lib/systemd/')):
        return any(t in p.name.lower() for t in ['desert','picom','cortile','appmenu','xfdashboard'])
    if name.startswith('var/lib/dpkg/info/'):
        return p.name.startswith(('desert','xfce','libxfce','picom','cortile','appmenu','lightdm','web-greeter')) and p.suffix in {'.list','.md5sums','.postinst','.prerm','.postrm','.preinst'}
    return name=='var/lib/dpkg/status' or source_candidate(name)


def source_or_legal(name):
    p=PurePosixPath(name)
    return (p.name.lower().split('.')[0] in {'copyright','license','licence','copying','authors'} or
        source_candidate(name) or name.endswith(('meson.build','meson_options.txt','CMakeLists.txt','Makefile','go.mod','Cargo.toml')))


def seal_chunks(path, prefix, public):
    from nacl.public import PublicKey, SealedBox
    box=SealedBox(PublicKey(bytes.fromhex(public)))
    pieces=[]
    with path.open('rb') as source:
        index=0
        while block:=source.read(8*1024**2):
            dest=OUT/f'{prefix}.part-{index:03d}.sealed'
            encrypted=box.encrypt(block);dest.write_bytes(encrypted)
            pieces.append({'file':dest.name,'encrypted_bytes':len(encrypted),'sha256':hashlib.sha256(encrypted).hexdigest()})
            index+=1
    return pieces


def main():
    if os.environ.get('GITHUB_ACTIONS')!='true': raise RuntimeError('Run extraction only on Actions')
    public=os.environ.get('RAPORT_REVIEW_PUBLIC_KEY','')
    if not re.fullmatch('[0-9a-fA-F]{64}',public): raise RuntimeError('Missing recipient PUBLIC key')
    WORK.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
    checksum=WORK/'upstream.sha256';download(BASE+NAME+'.sha256',checksum,16384)
    if re.findall(r'\b[0-9a-fA-F]{64}\b',checksum.read_text())!=[EXPECTED_SHA256]:
        raise RuntimeError('Official checksum changed; refusing to silently change the source lock')
    iso=WORK/NAME
    # Mirror/network failures must never weaken the pinned original-source check.
    for attempt in range(3):
        download(BASE+NAME+('' if attempt==0 else '?download=1&retry='+str(attempt)),iso,5*1024**3)
        with iso.open('rb') as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
        if digest==EXPECTED_SHA256:break
        iso.unlink()
        print('ISO transfer checksum mismatch; rejected and retrying pinned original source',flush=True)
    else:raise RuntimeError('ISO checksum mismatch after bounded retries; no extraction allowed')
    tool=shutil.which('7z') or shutil.which('7zz') or shutil.which('7za')
    subprocess.run([tool,'x','-y','-o'+str(WORK/'iso'),str(iso),'casper/*.squashfs'],check=True,stdout=subprocess.DEVNULL)
    systems=sorted((WORK/'iso').rglob('*.squashfs'))
    if not systems: raise RuntimeError('Missing expected SquashFS layout')
    iso.unlink()  # Verified source no longer needed; reclaim runner disk before extraction.
    review=WORK/'desktop';review.mkdir()
    evidence=WORK/'evidence';evidence.mkdir()
    manifest=[];links=[];total=0;count=0;source_count=0;legal_count=0;elf_count=0
    for index,squash in enumerate(systems):
        listing=subprocess.check_output(['unsquashfs','-ll',str(squash)],text=True)
        records=[r for r in parse_listing(listing) if selected(r['path'])]
        total+=sum(r['size'] for r in records)
        if total>MAX_EXTRACTED: raise RuntimeError('Complete desktop selection exceeds 2GiB cap; nothing is silently skipped')
        for line in listing.splitlines():
            parts=line.split(None,5)
            if len(parts)==6 and parts[0].startswith('l') and 'squashfs-root/' in parts[5]:
                entry=parts[5].split('squashfs-root/',1)[1]
                if selected(entry.split(' -> ',1)[0]): links.append({'filesystem':index,'entry':entry})
        selection=WORK/f'selection-{index}.txt';selection.write_text('\n'.join(x['path'] for x in records)+'\n')
        root=review/f'filesystem-{index}'
        if records:
            subprocess.run(['unsquashfs','-no-xattrs','-no-progress','-no-wildcards','-d',str(root),'-ef',str(selection),str(squash)],check=True,stdout=subprocess.DEVNULL)
        for record in records:
            name=record['path'];path=root/name
            if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()): raise RuntimeError('Unsafe or missing selected file')
            if path.stat().st_size!=record['size']: raise RuntimeError('Selected file size mismatch')
            with path.open('rb') as stream:
                signature=stream.read(4);stream.seek(0);sha=hashlib.file_digest(stream,'sha256').hexdigest()
            row={'filesystem':index,'path':name,'size':record['size'],'sha256':sha,'elf':signature==b'\x7fELF'}
            count+=1
            if row['elf']:
                elf_count+=1
                result=subprocess.run(['readelf','-h','-d','--version-info',str(path)],capture_output=True,text=True,timeout=30)
                row['needed']=re.findall(r'\(NEEDED\).*?\[(.*?)\]',result.stdout)
                row['readelf_ok']=result.returncode==0
            path.chmod(0o600)
            if source_or_legal(name):
                dest=evidence/f'filesystem-{index}'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
                if PurePosixPath(name).name.lower().split('.')[0] in {'copyright','license','licence','copying','authors'}:legal_count+=1
                else:source_count+=1
            manifest.append(row)
        # No source image is retained after its selected files have been collected.
        squash.unlink()
    (evidence/'file-manifest.json').write_text(json.dumps(manifest,indent=2))
    (evidence/'symlink-inventory.json').write_text(json.dumps(links,indent=2))
    (evidence/'SCOPE.md').write_text('Original system desktop files extracted as non-executable review data. Symlinks are inventoried, not restored. This is not the entire Ubuntu OS and is not an installable Fedora package. No source asset is licensed for redistribution merely because it was extracted.\n')
    # Probe Fedora providers only; do not import or run DesertOS Python/ELF or alter LightDM.
    providers=subprocess.run(['dnf','-q','repoquery','--available','--qf','%{name}-%{version}-%{release}.%{arch}',
        '*PyQt5*','*lightdm*','*appmenu*','*picom*','*cortile*','*windowck*','*docklike*'],capture_output=True,text=True,timeout=180)
    (evidence/'fedora-provider-candidates.txt').write_text(providers.stdout if providers.returncode==0 else 'Provider query failed; no compatibility claim.\n')
    compact=WORK/'source-and-manifest.tar.gz'
    with tarfile.open(compact,'w:gz') as tar:tar.add(evidence,arcname='desktop-port-evidence')
    if compact.stat().st_size>MAX_EVIDENCE_COMPRESSED: raise RuntimeError('Compact evidence exceeds 16MiB transfer cap')
    evidence_parts=seal_chunks(compact,'source-and-manifest.tar.gz',public)
    # A large original desktop payload is not uploaded by default: extraction and
    # source/native-buildability review happen on the runner. This avoids another
    # multi-GB public artifact. Inventory proves exactly what was collected.
    report={'source_iso':NAME,'source_sha256':digest,'checksum_match':True,
        'target':'Fedora45-Spin-XFCE-X11','delivery_goal':'exact original desktop port, not a look-alike theme',
        'all_selected_regular_files_extracted':True,'selected_regular_files':count,
        'selected_regular_bytes':total,'symlinks_inventoried_not_restored':len(links),
        'source_build_candidates':source_count,'license_and_attribution_files':legal_count,
        'elf_files_statically_inspected':elf_count,'upstream_components_executed':False,
        'original_assets_published_plaintext':False,'personal_backup_used':False,
        'native_desert_plugin_rebuild_performed':False,'fedora_runtime_parity_proven':False,
        'bulk_assets_kept_only_on_disposable_runner':True,
        'encrypted_evidence_parts':evidence_parts,
        'limits':['This covers the selected system/default-user desktop layer, not every Ubuntu package',
                  'Inventory-only symlinks require dependency closure before installation',
                  'Corresponding source and redistribution rights still require component-level review',
                  'No plugin ABI, video login, GPU or full parity claim from extraction alone']}
    (OUT/'extraction-status.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='encrypted_evidence_parts'}),flush=True)


if __name__=='__main__':
    try:
        main()
    finally:
        shutil.rmtree(WORK,ignore_errors=True)
