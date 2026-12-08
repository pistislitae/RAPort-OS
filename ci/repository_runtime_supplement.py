"""Public-only signed Fedora45 RPM supplement for Pillow's actual OLE dependency.
No original assets, no package installation/scriptlets or host Python replacement.
"""
import gzip,hashlib,json,os,re,subprocess,sys,tempfile,urllib.request
from pathlib import Path
from inspect_jpeg8_repository_candidate import regular_cpio_files
from review_official_historical_python import attach_existing_official_signature
from repository_python_runtime_review import F45_FINGERPRINT,core_snapshot
NVR='python3-olefile-0.47-13.fc44.noarch.rpm'
BASE='https://kojipkgs.fedoraproject.org/packages/python-olefile/0.47/13.fc44/'

def prepare(root):
    if os.getuid()!=0 or os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('Disposable Actions preparation only')
    before=core_snapshot();prep=json.loads((root/'preparation.json').read_text())
    if prep.get('cohort_signing_release')!='45':raise RuntimeError('Fedora45-signed primary cohort required')
    logs=[]
    def run(argv):
        q=subprocess.run(argv,capture_output=True,text=True,timeout=90);logs.append({'argv':argv,'returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr})
        if q.returncode:raise RuntimeError('Supplement verification command failed: '+repr(argv))
        return q.stdout
    with tempfile.TemporaryDirectory(prefix='public-signed-olefile-') as tmp:
        tmp=Path(tmp);db=tmp/'rpmdb';db.mkdir();gpg=tmp/'gpg';gpg.mkdir(mode=0o700)
        key=Path('/usr/share/pki/rpm-gpg/RPM-GPG-KEY-fedora-45-primary')
        show=run(['gpg','--batch','--homedir',str(gpg),'--with-colons','--show-keys',str(key)])
        if F45_FINGERPRINT not in [x.split(':')[9] for x in show.splitlines() if x.startswith('fpr:')]:raise RuntimeError('Pinned full Fedora45 fingerprint mismatch')
        run(['rpmkeys','--dbpath',str(db),'--import',str(key)])
        url=BASE+'noarch/'+NVR;sigurl=BASE+'data/sigcache/f577861e/noarch/'+NVR+'.sig'
        with urllib.request.urlopen(url,timeout=60) as response:raw=response.read(2*1024**2+1)
        with urllib.request.urlopen(sigurl,timeout=60) as response:sig=response.read(1024**2+1)
        if len(raw)>2*1024**2 or len(sig)>1024**2:raise RuntimeError('Supplement transport budget exceeded')
        signed,bodysha=attach_existing_official_signature(raw,sig);rpm=tmp/NVR;rpm.write_bytes(signed)
        verified=run(['rpmkeys','--dbpath',str(db),'--checksig','--verbose',str(rpm)])
        if not re.search(r'Signature.*OK',verified,re.I) or 'NOKEY' in verified:raise RuntimeError('Missing official Fedora45 signature')
        metadata=run(['rpm','-qp','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{ARCH}|%{VENDOR}',str(rpm)])
        requires=run(['rpm','-qp','--requires',str(rpm)]).splitlines()
        if metadata!='python3-olefile|0.47-13.fc44|noarch|Fedora Project' or 'python(abi) = 3.14' not in requires:raise RuntimeError('Wrong supplement architecture/ABI/vendor')
        rawcpio=subprocess.run(['rpm2cpio',str(rpm)],capture_output=True,check=True,timeout=60).stdout
        if len(rawcpio)>8*1024**2:raise RuntimeError('Supplement extraction budget exceeded')
        manifest=root/'reports/actual-RPM-file-hashes.json.gz';rows=json.loads(gzip.decompress(manifest.read_bytes()));paths={x['path']:x['sha256'] for x in rows};added=[]
        for name,data in regular_cpio_files(rawcpio):
            rel=Path(name)
            if rel.is_absolute() or '..' in rel.parts:raise RuntimeError('Unsafe supplemental RPM member')
            if not rel.parts or rel.parts[0]!='usr':continue
            dest=root/'prefix'/rel;sha=hashlib.sha256(data).hexdigest()
            if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest()!=sha:raise RuntimeError('Conflicting signed RPM prefix member')
            if rel.as_posix() not in paths:
                dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);dest.chmod(0o644)
                rows.append({'path':rel.as_posix(),'package':NVR,'sha256':sha});added.append(rel.as_posix())
        if not any(x.endswith('/olefile/olefile.py') for x in added):raise RuntimeError('Actual olefile Python source missing')
        record={'RPM':NVR,'sha256':hashlib.sha256(signed).hexdigest(),'official_signature_verified':True,'cohort_signing_release':'45','metadata':metadata,'actual_RPM_requires':requires,'regular_payload_files_added':len(added),'scriptlets_executed':False,'official_RPM_URL':url,'existing_official_signature_URL':sigurl,'new_signature_generated':False,'original_main_header_and_payload_SHA256_preserved':bodysha}
        prep['supplemental_package_records']=[record];prep['host_python_after_supplement']=core_snapshot()
        if before!=prep['host_python_after_supplement']:raise RuntimeError('Host Python changed')
        manifest.write_bytes(gzip.compress(json.dumps(rows).encode(),9,mtime=0));(root/'preparation.json').write_text(json.dumps(prep,indent=2))
        (root/'reports/olefile-supplement.json').write_text(json.dumps({'record':record,'host_Python_unchanged':True,'new_prefix_members':added,'all_image_formats_accepted':False,'security_approval':False,'full_parity':False},indent=2))
    (root/'reports/olefile-verification-commands.json.gz').write_bytes(gzip.compress(json.dumps(logs).encode(),9,mtime=0))
    print(json.dumps({'verified_supplement':record,'host_Python_unchanged':True,'full_parity':False},indent=2))

def audit_original_actions(probe):
    root=Path('/opt/desert-repository-python');prep=json.loads((root/'preparation.json').read_text());records=prep.get('supplemental_package_records',[]);py=root/'prefix/usr';env={k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','LD_'))};env.update(PYTHONHOME=str(py),LD_LIBRARY_PATH=str(py/'lib64'),PYTHONPATH=str(py/'lib/python3.14/site-packages')+':'+str(py/'lib64/python3.14/site-packages'),PYTHONDONTWRITEBYTECODE='1')
    code="import json,olefile;from PIL import FpxImagePlugin,MicImagePlugin;print(json.dumps({'olefile':olefile.__file__,'Fpx':FpxImagePlugin.__file__,'Mic':MicImagePlugin.__file__}))"
    q=probe.run([str(py/'bin/python3.14'),'-c',code],env=env,timeout=30)
    try:paths=json.loads(q.stdout)
    except ValueError:paths={}
    (probe.out/'actual-Pillow-OLE-plugin-imports.json').write_text(json.dumps({'returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr,'paths':paths},indent=2))
    check=probe.result['repository_python_original_action_checks']
    check['actual_supplemental_olefile_RPM_Fedora45_signature_verified']={'passed':len(records)==1 and records[0].get('official_signature_verified') is True and records[0].get('scriptlets_executed') is False and records[0].get('metadata')=='python3-olefile|0.47-13.fc44|noarch|Fedora Project','execution':'current','detail':{'actual_RPMs':records}}
    check['actual_Pillow_FPX_MIC_plugins_and_olefile_import_from_RPM_prefix']={'passed':q.returncode==0 and set(paths)=={'olefile','Fpx','Mic'} and all(p.startswith(str(py)+'/') for p in paths.values()),'execution':'current','detail':{'actual_paths':paths,'all_image_formats_accepted':False}}

if __name__=='__main__':prepare(Path(sys.argv[1]))
