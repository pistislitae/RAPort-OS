"""Actual official Fedora RPM Python in a process prefix, never host Python replacement.
Prepare downloads/verifies/extracts public RPM bytes only. Runtime must be unprivileged
inside a networkless read-only disposable container. Not original UI acceptance.
"""
import gzip,hashlib,json,os,re,subprocess,sys,tempfile,urllib.request,urllib.error
from pathlib import Path
from inspect_jpeg8_repository_candidate import regular_cpio_files
FINGERPRINT='36F612DCF27F7D1A48A835E4DBFCF71C6D9F90A6'
HISTORICAL_SHA='2c7191fb0fcb042b7e14d07fb8cdeb92d4fd8653396da8e391bbecd75de0c72e'

PROBE="""import json,sys,hashlib,os
r={'version':sys.version,'prefix':sys.prefix,'executable':sys.executable,'imports':{}}
for name,code in [('GI',"import gi;gi.require_version('Gtk','3.0');gi.require_version('Flatpak','1.0');gi.require_version('AppStream','1.0');from gi.repository import Gtk,Flatpak,AppStream;import gi._gi;r['path']=gi._gi.__file__"),('Pillow',"from PIL import Image,_imaging;r['path']=_imaging.__file__;im=Image.open('/review/probe-image.jpg').convert('RGB');r['decoded_RGB_sha256']=hashlib.sha256(im.tobytes()).hexdigest()"),('ephem',"import ephem;import ephem._libastro;r['path']=ephem._libastro.__file__;sun=ephem.Sun('2026/12/06 00:00:00');r['sun_ra']=float(sun.ra);r['sun_dec']=float(sun.dec)")]:
 try:
  detail={};scope={'r':detail,'hashlib':hashlib};exec(code,scope);r['imports'][name]={'passed':True,**detail}
 except Exception as e:r['imports'][name]={'passed':False,'error':type(e).__name__+': '+str(e)}
try:
 import ssl,bz2,lzma,sqlite3,ctypes,hashlib,zlib,unicodedata
 r['stdlib']={'passed':True,'openssl':ssl.OPENSSL_VERSION,'sqlite':sqlite3.sqlite_version}
except Exception as e:r['stdlib']={'passed':False,'error':type(e).__name__+': '+str(e)}
try:r['libpython_maps']=[x for x in open('/proc/self/maps').read().splitlines() if 'libpython' in x]
except OSError:r['libpython_maps']=[]
print(json.dumps(r))
"""

def core_snapshot():
    paths=['/usr/bin/python3','/usr/lib64/libpython3.15.so.1.0']
    return {p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths if Path(p).is_file()}

F45_FINGERPRINT='4F50A6114CD5C6976A7F1179655A4B02F577861E'
F45_LIBS_SHA='e5a12731fb8e8594faf5be8582958c4313ab257a51d8aa472fcdaacdfd3787db'
# Cairo/ephem are fc44-labelled carry-over builds ALSO officially signed by Fedora45.
# A release suffix alone is not proof of repository inclusion or ABI compatibility.
F45_COHORT=[('python3.14','3.14.4','2.fc45','python3'),('python3.14','3.14.4','2.fc45','python3-libs'),('pygobject3','3.56.2','1.fc45','python3-gobject-base'),('pygobject3','3.56.2','1.fc45','python3-gobject'),('python-pillow','12.2.0','1.fc45','python3-pillow'),('pycairo','1.28.0','5.fc44','python3-cairo'),('python-ephem','4.2','7.fc44','python3-ephem')]

def download_f45_cohort(rpms):
    from review_official_historical_python import attach_existing_official_signature
    records=[]
    for source,version,release,name in F45_COHORT:
        filename=f'{name}-{version}-{release}.x86_64.rpm';base=f'https://kojipkgs.fedoraproject.org/packages/{source}/{version}/{release}/'
        url=base+'x86_64/'+filename;sigurl=base+'data/sigcache/f577861e/x86_64/'+filename+'.sig'
        with urllib.request.urlopen(url,timeout=90) as response:unsigned=response.read(24*1024**2+1)
        with urllib.request.urlopen(sigurl,timeout=60) as response:sig=response.read(1024**2+1)
        if len(unsigned)>24*1024**2 or len(sig)>1024**2:raise RuntimeError('Fedora45 cohort transport budget exceeded')
        data,bodysha=attach_existing_official_signature(unsigned,sig);(rpms/filename).write_bytes(data)
        records.append({'RPM':filename,'official_RPM_URL':url,'existing_official_Fedora45_signature_cache_URL':sigurl,'new_signature_generated':False,'original_main_header_and_payload_SHA256_preserved':bodysha,'mandatory_pinned_Fedora45_signature_gate_follows':True})
    return records

def prepare(root,out,release='44'):
    if release not in ['44','45']:raise ValueError('Only pinned Fedora44/45 cohorts allowed')
    if os.getuid()!=0 or os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('Disposable Actions preparation only')
    root.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True);logs=[]
    before=core_snapshot();report={'host_python_before':before,'host_Python_replaced':False,'historical_RPMs_installed_into_host_database':False,'source_built_runtime_used':False,'Ubuntu_runtime_used':False,'package_records':[]}
    def run(args):
        p=subprocess.run(args,capture_output=True,text=True,timeout=180);logs.append({'argv':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
        if p.returncode:raise RuntimeError('Preparation command failed: '+repr(args)+' '+p.stderr[-2000:])
        return p
    try:
        rpms=root/'rpms';rpms.mkdir(exist_ok=True)
        names=['python3','python3-gobject-base','python3-gobject','python3-cairo','python3-pillow','python3-ephem']
        base=['dnf','--releasever='+release,'--repo=fedora']
        for name in names:run(base+['search',name])
        run(base+['repoquery','--available','--arch=x86_64','--info',*names])
        report['cohort_signing_release']=release
        if release=='45':
            report['actual_official_Fedora45_cohort_transports']=download_f45_cohort(rpms)
            historic=rpms/'python3-libs-3.14.4-2.fc45.x86_64.rpm'
            if hashlib.sha256(historic.read_bytes()).hexdigest()!=F45_LIBS_SHA:raise RuntimeError('Fedora45 library differs from independently verified actual signed RPM')
        else:
            historic=rpms/'python3-libs-3.14.4-2.fc44.x86_64.rpm'
            if hashlib.sha256(historic.read_bytes()).hexdigest()!=HISTORICAL_SHA:raise RuntimeError('Historical official RPM differs from independently verified actual RPM')
            run(base+['download','--destdir',str(rpms),*[name+'.x86_64' for name in names if name!='python3']])
            # The release repository interpreter is 3.14.3 while our independently
            # verified library is 3.14.4. Do not silently accept that RPM requirement
            # mismatch just because the tiny interpreter loader happens to start.
            from review_official_historical_python import attach_existing_official_signature
            filename='python3-3.14.4-2.fc44.x86_64.rpm';koji='https://kojipkgs.fedoraproject.org/packages/python3.14/3.14.4/2.fc44/'
            unsigned_url=koji+'x86_64/'+filename;cache_url=koji+'data/sigcache/6d9f90a6/x86_64/'+filename+'.sig'
            with urllib.request.urlopen(unsigned_url,timeout=90) as response:unsigned=response.read(4*1024**2+1)
            with urllib.request.urlopen(cache_url,timeout=60) as response:cache=response.read(1024**2+1)
            if len(unsigned)>4*1024**2 or len(cache)>1024**2:raise RuntimeError('Official interpreter RPM transport budget exceeded')
            actual,bodysha=attach_existing_official_signature(unsigned,cache);(rpms/filename).write_bytes(actual)
            report['historical_interpreter_transport']={'official_Koji_RPM_URL':unsigned_url,'existing_official_signature_cache_URL':cache_url,'actual_RPM_sha256':hashlib.sha256(actual).hexdigest(),'original_main_header_payload_sha256_preserved':bodysha,'new_signature_generated':False,'mandatory_cryptographic_verification_follows':True}
    
        prefix=root/'prefix';prefix.mkdir(exist_ok=True);file_rows=[]
        with tempfile.TemporaryDirectory(prefix='rpm-prefix-keyring-') as temp:
            temp=Path(temp);db=temp/'db';db.mkdir();run(['rpm','--dbpath',str(db),'--initdb']);gpg=temp/'gpg';gpg.mkdir(mode=0o700)
            key=Path(f'/usr/share/pki/rpm-gpg/RPM-GPG-KEY-fedora-{release}-primary')
            if not key.is_file():raise RuntimeError(f'Actual official Fedora{release} key file missing; no key-path guess fallback')
            owner=run(['rpm','-qf','--qf','%{NAME}|%{VENDOR}',str(key.resolve())]).stdout
            if owner!='fedora-gpg-keys|Fedora Project':raise RuntimeError('Nonofficial key package')
            show=run(['gpg','--batch','--homedir',str(gpg),'--with-colons','--show-keys',str(key)])
            if (F45_FINGERPRINT if release=='45' else FINGERPRINT) not in [x.split(':')[9] for x in show.stdout.splitlines() if x.startswith('fpr:')]:raise RuntimeError('Full signing fingerprint mismatch')
            run(['rpmkeys','--dbpath',str(db),'--import',str(key)])
            files=sorted(rpms.glob('*.rpm'))
            if len(files)!=1+len(names):raise RuntimeError('Unexpected RPM count or multilib contamination')
            for rpm in files:
                sig=run(['rpmkeys','--dbpath',str(db),'--checksig','--verbose',str(rpm)])
                if not re.search(r'Signature.*OK',sig.stdout,re.I) or 'NOKEY' in sig.stdout+sig.stderr:raise RuntimeError('RPM lacks verified official signature')
                metadata=run(['rpm','-qp','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{ARCH}|%{VENDOR}',str(rpm)]).stdout
                if not metadata.endswith('|x86_64|Fedora Project'):raise RuntimeError('Not an official Fedora x86_64 RPM')
                requirements=run(['rpm','-qp','--requires',str(rpm)]).stdout
                if metadata.split('|')[0] not in ['python3','python3-libs'] and not re.search(r'^python\(abi\) = 3\.14$',requirements,re.M):raise RuntimeError('Extension RPM does not require actual Python3.14 ABI')
                payload=subprocess.run(['rpm2cpio',str(rpm)],capture_output=True,check=True,timeout=90).stdout
                if len(payload)>180*1024**2:raise RuntimeError('RPM extraction budget exceeded')
                regular=0
                for name,data in regular_cpio_files(payload):
                    rel=Path(name)
                    if not rel.parts or rel.parts[0]!='usr':continue
                    dest=prefix/rel
                    if dest.exists() and dest.read_bytes()!=data:raise RuntimeError('Conflicting actual RPM payloads: '+name)
                    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);dest.chmod(0o755 if data.startswith(b'\x7fELF') else 0o644)
                    file_rows.append({'path':rel.as_posix(),'package':rpm.name,'sha256':hashlib.sha256(data).hexdigest()});regular+=1
                report['package_records'].append({'RPM':rpm.name,'sha256':hashlib.sha256(rpm.read_bytes()).hexdigest(),'official_signature_verified':True,'metadata':metadata,'actual_RPM_requires':requirements.splitlines(),'regular_payload_files':regular,'scriptlets_executed':False})
        core={x['metadata'].split('|')[0]:x['metadata'].split('|')[1] for x in report['package_records'] if x['metadata'].split('|')[0] in ['python3','python3-libs']}
        report['exact_core_RPM_versions_match']=core==({'python3':'3.14.4-2.fc44','python3-libs':'3.14.4-2.fc44'} if release=='44' else {'python3':'3.14.4-2.fc45','python3-libs':'3.14.4-2.fc45'})
        if not report['exact_core_RPM_versions_match']:raise RuntimeError('Actual Python interpreter/library RPM version-release mismatch')
        if not (prefix/'usr/bin/python3.14').is_file():raise RuntimeError('Actual RPM interpreter file missing')
        from PIL import Image
        im=Image.new('RGB',(32,32));im.putdata([((x*7)%256,(y*5)%256,((x+y)*3)%256) for y in range(32) for x in range(32)]);im.save(root/'probe-image.jpg',quality=90)
        # Reference generated by current Fedora45 system packages, not claimed Desert reference.
        reference_code=PROBE.replace("'/review/probe-image.jpg'",repr(str(root/'probe-image.jpg')))
        reference=run(['/usr/bin/python3','-c',reference_code]);report['Fedora45_current_package_reference']=json.loads(reference.stdout)
        report['host_python_after']=core_snapshot()
        if before!=report['host_python_after']:raise RuntimeError('Host Python changed during extraction')
        report['status']='actual-signed-RPM-prefix-prepared-not-runtime-acceptance'
        (root/'preparation.json').write_text(json.dumps(report,indent=2));(out/'actual-RPM-file-hashes.json.gz').write_bytes(gzip.compress(json.dumps(file_rows).encode(),9,mtime=0))
    except Exception as e:report['status']='preparation-failed';report['error']=type(e).__name__+': '+str(e)
    finally:
        (out/'repository-python-prefix-preparation.json').write_text(json.dumps(report,indent=2));(out/'repository-python-prefix-commands.json.gz').write_bytes(gzip.compress(json.dumps(logs,indent=2).encode(),9,mtime=0));print(json.dumps(report,indent=2))
    if report['status']=='preparation-failed':raise SystemExit(1)

def runtime(root,out):
    if os.getuid()==0:raise RuntimeError('Unprivileged isolated runtime required')
    out.mkdir(parents=True,exist_ok=True);before=core_snapshot();prep=json.loads((root/'preparation.json').read_text());prefix=root/'prefix/usr'
    env={k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','LD_'))};env.update(PYTHONHOME=str(prefix),PYTHONPATH=str(prefix/'lib64/python3.14/site-packages')+':'+str(prefix/'lib/python3.14/site-packages'),LD_LIBRARY_PATH=str(prefix/'lib64'),PYTHONDONTWRITEBYTECODE='1',HOME='/tmp')
    probe_code=PROBE.replace("'/review/probe-image.jpg'",repr(str(root/'probe-image.jpg')))
    p=subprocess.run([str(prefix/'bin/python3.14'),'-c',probe_code],env=env,capture_output=True,text=True,timeout=60)
    try:actual=json.loads(p.stdout)
    except ValueError:actual={}
    ref=prep['Fedora45_current_package_reference'];imports=actual.get('imports',{})
    checks={'actual_stdlib_ssl_compression_sqlite_ffi_closure':actual.get('stdlib',{}).get('passed') is True,'exact_interpreter_and_library_RPM_versions_match':prep.get('exact_core_RPM_versions_match') is True,'actual_interpreter_reports_3144':actual.get('version','').startswith('3.14.4 '),'all_three_actual_RPM_imports_pass':set(imports)=={'GI','Pillow','ephem'} and all(x.get('passed') is True for x in imports.values()),'all_extension_paths_from_actual_RPM_prefix':len(imports)==3 and all(x.get('path','').startswith(str(prefix)+'/') for x in imports.values()),'actual_libpython_loaded_from_RPM_prefix':any(str(prefix)+'/lib64/libpython3.14.so.1.0' in x for x in actual.get('libpython_maps',[])),'JPEG_decode_matches_current_Fedora_reference':bool(imports.get('Pillow',{}).get('decoded_RGB_sha256')) and imports.get('Pillow',{}).get('decoded_RGB_sha256')==ref.get('imports',{}).get('Pillow',{}).get('decoded_RGB_sha256'),'ephem_matches_current_Fedora_reference':all(abs(imports.get('ephem',{}).get(k,100)-ref.get('imports',{}).get('ephem',{}).get(k,-100))<1e-12 for k in ['sun_ra','sun_dec']),'host_system_Python_preserved':before==core_snapshot()==prep['host_python_before']}
    report={'status':'isolated-runtime-recorded','checks':checks,'actual':actual,'subprocess_returncode':p.returncode,'subprocess_stderr':p.stderr,'all_repository_RPM_prefix_import_checks_passed':p.returncode==0 and all(checks.values()),'current_Fedora45_repository_only_compliance':False,'original_UI_actions_accepted':False,'security_approval':False,'full_parity':False,'cohort_signing_release':prep.get('cohort_signing_release','44'),'scope':'Signed historical Fedora RPM cohort in separate process prefix on Fedora45. Some carry-over build release labels may be older; all signatures must verify against the explicitly pinned cohort release key. Actual imports/image/astronomy comparisons to current Fedora packages only; not original Desert behavior or full closure/security/current Fedora45 repo compliance.'}
    (out/'repository-python-prefix-runtime.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    if not report['all_repository_RPM_prefix_import_checks_passed']:raise SystemExit(1)

if __name__=='__main__':
    mode,root,out=sys.argv[1:];(lambda a,b:prepare(a,b,'45') if mode=='prepare45' else prepare(a,b) if mode=='prepare' else runtime(a,b) if mode=='runtime' else (_ for _ in ()).throw(ValueError('Unknown mode')))(Path(root),Path(out))
