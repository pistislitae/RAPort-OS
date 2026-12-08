"""Inspect an actual historical Fedora Koji RPM; no install and no current-repo compliance claim."""
import gzip,hashlib,json,re,subprocess,sys,tempfile,urllib.request
from pathlib import Path
from inspect_jpeg8_repository_candidate import regular_cpio_files

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);logs=[]
    report={'source':'Official Fedora Koji historical python3.14 build 3.14.4-2.fc44; not claimed available in current Fedora45 repositories','source_lead':'https://forge.fedoraproject.org/releng/tickets/issues/13468','RPM_installed':False,'global_RPM_keyring_modified':False,'host_Python_replaced':False,'original_application_accepted':False,'security_approval':False,'Fedora45_repository_only_compliance':False}
    def run(args):
        p=subprocess.run(args,capture_output=True,text=True,timeout=180);logs.append({'argv':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr});return p
    try:
        run(['dnf','--releasever=44','--repo=updates','search','python3-libs'])
        query=run(['dnf','--releasever=44','--repo=updates','repoquery','--available','--arch=x86_64','--info','python3-libs-3.14.4-2.fc44'])
        report['exact_historical_NVR_current_updates_query']={'returncode':query.returncode,'stdout':query.stdout,'stderr':query.stderr}
        key=next((p for p in [Path('/etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-44-primary'),Path('/etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-44-x86_64')] if p.is_file()),None)
        if key is None:raise RuntimeError('Existing official Fedora44 signing key missing; no unverified key bootstrap')
        owner=run(['rpm','-qf','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}',str(key.resolve())]);report['existing_official_key_RPM_owner']=owner.stdout
        if owner.returncode or not owner.stdout.startswith('fedora-gpg-keys|') or not owner.stdout.endswith('|Fedora Project'):raise RuntimeError('Signing key not owned by actual official Fedora package')
        with tempfile.TemporaryDirectory(prefix='official-history-static-') as tmp:
            tmp=Path(tmp);db=tmp/'rpmdb';db.mkdir();run(['rpm','--dbpath',str(db),'--initdb'])
            q=run(['rpmkeys','--dbpath',str(db),'--import',str(key)])
            if q.returncode:raise RuntimeError('Temporary key import failed')
            q=run(['rpm','--dbpath',str(db),'-qa','--qf','%{VERSION}\n','gpg-pubkey']);keyids=[x.strip() for x in q.stdout.splitlines() if re.fullmatch('[0-9a-fA-F]{8}',x.strip())]
            if len(keyids)!=1:raise RuntimeError('Expected one preexisting official key identity')
            base='https://kojipkgs.fedoraproject.org/packages/python3.14/3.14.4/2.fc44/'
            filename='python3-libs-3.14.4-2.fc44.x86_64.rpm';url=base+'data/signed/'+keyids[0].lower()+'/x86_64/'+filename
            report['official_signed_RPM_URL']=url
            with urllib.request.urlopen(url,timeout=90) as response:data=response.read(24*1024**2+1)
            if len(data)>24*1024**2 or data[:4]!=b'\xed\xab\xee\xdb':raise RuntimeError('Historical signed artifact missing, oversized or not an RPM')
            rpm=tmp/filename;rpm.write_bytes(data);report['RPM_sha256']=hashlib.sha256(data).hexdigest()
            sig=run(['rpmkeys','--dbpath',str(db),'--checksig','--verbose',str(rpm)]);report['signature_verified_against_existing_official_key']=sig.returncode==0 and bool(re.search(r'Signature.*OK',sig.stdout,re.I)) and 'NOKEY' not in sig.stdout+sig.stderr
            if not report['signature_verified_against_existing_official_key']:raise RuntimeError('Historical RPM official signature verification failed')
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
