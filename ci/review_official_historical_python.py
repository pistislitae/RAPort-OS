"""Inspect an actual historical Fedora Koji RPM; no install and no current-repo compliance claim."""
import gzip,hashlib,json,re,struct,subprocess,sys,tempfile,urllib.request,urllib.error
from pathlib import Path
from inspect_jpeg8_repository_candidate import regular_cpio_files

def attach_existing_official_signature(unsigned,cached_signature):
    """Koji signature-cache attachment only; never generate/sign anything ourselves."""
    if unsigned[:4]!=b'\xed\xab\xee\xdb' or unsigned[96:100]!=b'\x8e\xad\xe8\x01' or cached_signature[:4]!=b'\x8e\xad\xe8\x01':raise ValueError('Invalid RPM/signature-cache header')
    count,store=struct.unpack('>II',unsigned[104:112]);old_size=16+16*count+store;old_end=96+((old_size+7)//8)*8
    count,store=struct.unpack('>II',cached_signature[8:16]);new_size=16+16*count+store;new_padded=((new_size+7)//8)*8
    if len(cached_signature)!=new_padded or old_end>=len(unsigned):raise ValueError('Unexpected RPM signature framing')
    body=unsigned[old_end:]
    if body[:4]!=b'\x8e\xad\xe8\x01':raise ValueError('Original RPM main header missing')
    result=unsigned[:96]+cached_signature+body
    assert result[96+new_padded:]==body
    return result,hashlib.sha256(body).hexdigest()

def main(release="44"):
    if release not in ["44","45"]:raise ValueError("Only independently pinned Fedora44/45 releases allowed")
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);logs=[]
    report={'source':f'Official Fedora Koji historical python3.14 build 3.14.4-2.fc{release}; not claimed available in current Fedora45 repositories','historical_build_release':release,'source_lead':'https://forge.fedoraproject.org/releng/tickets/issues/13468','RPM_installed':False,'global_RPM_keyring_modified':False,'host_Python_replaced':False,'original_application_accepted':False,'security_approval':False,'Fedora45_repository_only_compliance':False}
    def run(args):
        p=subprocess.run(args,capture_output=True,text=True,timeout=180);logs.append({'argv':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr});return p
    try:
        run(['dnf','--releasever='+release,'--repo=updates','search','python3-libs'])
        query=run(['dnf','--releasever='+release,'--repo=updates','repoquery','--available','--arch=x86_64','--info',f'python3-libs-3.14.4-2.fc{release}'])
        report['exact_historical_NVR_current_updates_query']={'returncode':query.returncode,'stdout':query.stdout,'stderr':query.stderr}
        # Pin the full fingerprint published on Fedora's independent security page,
        # not a key ID learned from the candidate RPM or an arbitrary repository.
        fingerprint={'44':'36F612DCF27F7D1A48A835E4DBFCF71C6D9F90A6','45':'4F50A6114CD5C6976A7F1179655A4B02F577861E'}[release]
        report['official_key_fingerprint_pinned_from']='https://fedoraproject.org/security/'
        report['expected_official_Fedora'+release+'_key_fingerprint']=fingerprint
        report['existing_official_key_RPM_inventory']=run(['rpm','-ql','fedora-gpg-keys']).stdout
        with tempfile.TemporaryDirectory(prefix='official-history-static-') as tmp:
            tmp=Path(tmp);db=tmp/'rpmdb';db.mkdir();run(['rpm','--dbpath',str(db),'--initdb'])
            gpghome=tmp/'gpg';gpghome.mkdir(mode=0o700)
            candidates=[Path(f'/usr/share/pki/rpm-gpg/RPM-GPG-KEY-fedora-{release}-primary'),Path(f'/etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-{release}-primary'),Path(f'/etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-{release}-x86_64')]
            key=next((p for p in candidates if p.is_file()),None)
            if key is not None:
                owner=run(['rpm','-qf','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}',str(key.resolve())]);report['existing_official_key_RPM_owner']=owner.stdout
                if owner.returncode or not owner.stdout.startswith('fedora-gpg-keys|') or not owner.stdout.endswith('|Fedora Project'):raise RuntimeError('Local key not owned by actual official Fedora package')
            else:
                report['official_key_source']='https://fedoraproject.org/fedora.gpg'
                with urllib.request.urlopen(report['official_key_source'],timeout=60) as response:keydata=response.read(1024**2+1)
                if len(keydata)>1024**2:raise RuntimeError('Official keyset exceeds budget')
                key=tmp/'official-keyset.gpg';key.write_bytes(keydata)
            q=run(['gpg','--batch','--homedir',str(gpghome),'--with-colons','--show-keys',str(key)])
            fingerprints=[x.split(':')[9] for x in q.stdout.splitlines() if x.startswith('fpr:')]
            if q.returncode or fingerprint not in fingerprints:raise RuntimeError('Official Fedora full fingerprint does not match independently pinned official security page')
            q=run(['gpg','--batch','--homedir',str(gpghome),'--import',str(key)])
            if q.returncode:raise RuntimeError('Temporary GPG import failed')
            q=run(['gpg','--batch','--homedir',str(gpghome),'--armor','--export',fingerprint]);key=tmp/('pinned-fedora'+release+'.asc');key.write_text(q.stdout)
            if q.returncode or 'PUBLIC KEY BLOCK' not in q.stdout:raise RuntimeError('Pinned official key export failed')
            report['official_full_fingerprint_verified']=True
            q=run(['rpmkeys','--dbpath',str(db),'--import',str(key)])
            if q.returncode:raise RuntimeError('Temporary key import failed')
            # RPM6 no longer exposes keys as gpg-pubkey packages. Derive the
            # Koji signing directory from the independently verified full fingerprint.
            keyids=[fingerprint[-8:].lower()]
            base=f'https://kojipkgs.fedoraproject.org/packages/python3.14/3.14.4/2.fc{release}/'
            filename=f'python3-libs-3.14.4-2.fc{release}.x86_64.rpm';url=base+'data/signed/'+keyids[0].lower()+'/x86_64/'+filename
            report['official_signed_RPM_URL']=url
            try:
                with urllib.request.urlopen(url,timeout=90) as response:data=response.read(24*1024**2+1)
                report['signed_RPM_transport']='direct official Koji signed RPM'
            except urllib.error.HTTPError as e:
                if e.code!=404:raise
                # Koji keeps an existing official detached signature cache even if
                # its expanded signed-RPM copy was garbage-collected. Preserve the
                # actual RPM main header/payload byte-for-byte and REQUIRE normal
                # RPM cryptographic verification against the pinned Fedora key.
                unsigned_url=base+'x86_64/'+filename
                signature_url=base+'data/sigcache/'+keyids[0]+'/x86_64/'+filename+'.sig'
                with urllib.request.urlopen(unsigned_url,timeout=90) as response:unsigned=response.read(24*1024**2+1)
                with urllib.request.urlopen(signature_url,timeout=60) as response:cached=response.read(1024**2+1)
                if len(unsigned)>24*1024**2 or len(cached)>1024**2:raise RuntimeError('Official artifact budget exceeded')
                data,body_sha=attach_existing_official_signature(unsigned,cached)
                report['signed_RPM_transport']='Original official Koji RPM plus existing official signature-cache attachment, not a new source build or a self-signed package'
                report['direct_signed_RPM_HTTP_status']=404
                report['official_Koji_unsigned_RPM_URL']=unsigned_url;report['official_Koji_signature_cache_URL']=signature_url
                report['unsigned_RPM_sha256']=hashlib.sha256(unsigned).hexdigest();report['existing_signature_cache_sha256']=hashlib.sha256(cached).hexdigest()
                report['original_main_header_and_payload_sha256_preserved']=body_sha
                report['new_signature_generated']=False
            if len(data)>26*1024**2 or data[:4]!=b'\xed\xab\xee\xdb':raise RuntimeError('Historical signed artifact missing, oversized or not an RPM')
            rpm=tmp/filename;rpm.write_bytes(data);report['RPM_sha256']=hashlib.sha256(data).hexdigest()
            sig=run(['rpmkeys','--dbpath',str(db),'--checksig','--verbose',str(rpm)]);report['signature_verified_against_existing_official_key']=sig.returncode==0 and bool(re.search(r'Signature.*OK',sig.stdout,re.I)) and 'NOKEY' not in sig.stdout+sig.stderr
            if not report['signature_verified_against_existing_official_key']:raise RuntimeError('Historical RPM official signature verification failed')
            if len(sys.argv)==4 and sys.argv[2]=='--keep-verified-rpm':
                import shutil
                keep=Path(sys.argv[3]);keep.mkdir(parents=True,exist_ok=True);shutil.copyfile(rpm,keep/filename)
                report['verified_RPM_retained_in_disposable_runner_directory']=str(keep/filename)
            q=run(['rpm','-qp','--qf',r'%{NAME}|%{VERSION}-%{RELEASE}|%{ARCH}|%{VENDOR}|%{BUILDHOST}|%{SOURCERPM}\n',str(rpm)]);report['actual_RPM_provenance']=q.stdout
            payload=subprocess.run(['rpm2cpio',str(rpm)],capture_output=True,check=True,timeout=90).stdout
            if len(payload)>160*1024**2:raise RuntimeError('Payload inspection budget exceeded')
            rows=[]
            for name,body in regular_cpio_files(payload):
                if not Path(name).name.startswith('libpython3.14.so') or not body.startswith(b'\x7fELF'):continue
                p=tmp/'library.so';p.write_bytes(body);q=run(['readelf','-W','--dyn-syms',str(p)]);symbols=[x.strip() for x in q.stdout.splitlines() if re.search(r'\b_PyRuntime\b',x)]
                raw=symbols[0].split()[2] if symbols else '';size=int(raw,16 if raw.startswith('0x') else 10) if raw else None
                rows.append({'RPM_member':name,'library_sha256':hashlib.sha256(body).hexdigest(),'actual_PyRuntime_symbols':symbols,'actual_PyRuntime_bytes':size,'original_size_prerequisite_matches':size==316592})
            report['actual_historical_library_inspection']=rows;report['status']='static-inspection-completed-not-original-action-or-current-repository-acceptance'
            report['scope_limit']='Even an exact size match is not full ABI/API equality. Historical build security maintenance, dependency/module closure, current repo availability, safe isolated original actions and user-approved deployment remain open. Never replace Fedora45 system Python with Fedora44 packages.'
    except Exception as e:report['status']='static-inspection-failed';report['error']=type(e).__name__+': '+str(e)
    finally:
        (out/'official-historical-python3144-static-review.json').write_text(json.dumps(report,indent=2));(out/'historical-python-static-commands.json.gz').write_bytes(gzip.compress(json.dumps(logs,indent=2).encode(),9,mtime=0));print(json.dumps(report,indent=2))
    if report['status']=='static-inspection-failed':raise SystemExit(1)
if __name__=='__main__':main()
