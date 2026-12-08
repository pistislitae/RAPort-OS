#!/usr/bin/env python3
"""Read-only inspection of existing community Fedora RPM; never install it or run scriptlets."""
import hashlib,json,os,stat,subprocess,sys,tempfile,urllib.request
from pathlib import Path

def regular_cpio_files(data):
    """Read bounded newc payload in memory, never trust archive paths or symlinks."""
    pos=0
    while pos<len(data):
        head=data[pos:pos+110]
        if head[:6] not in [b'070701',b'070702']:raise ValueError('Expected newc archive')
        fields=[int(head[6+i*8:14+i*8],16) for i in range(13)]
        mode,size,namesize=fields[1],fields[6],fields[11]
        name=data[pos+110:pos+110+namesize].rstrip(b'\0').decode()
        start=(pos+110+namesize+3)&~3;body=data[start:start+size];pos=(start+size+3)&~3
        if name=='TRAILER!!!':return
        if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('Unsafe archive path')
        if stat.S_ISREG(mode):yield name,body

def main():
    if 'ID=fedora' not in Path('/etc/os-release').read_text():raise RuntimeError('Fedora-only metadata inspector')
    plan=json.loads(Path('docs/jpeg8-copr-readonly-research.json').read_text());out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);logs=[]
    report={'source_repository':plan['source'],'official_Fedora_repository':False,'RPM_installed':False,'RPM_scriptlets_executed':False,'system_repository_config_modified':False,'Ubuntu_runtime_used':False,'original_application_accepted':False}
    def run(args):
        p=subprocess.run(args,capture_output=True,text=True,timeout=90);logs.append({'argv':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr});return p
    def download(url,maxbytes):
        with urllib.request.urlopen(url,timeout=60) as response:data=response.read(maxbytes+1)
        if len(data)>maxbytes:raise RuntimeError('Download exceeds inspection budget')
        return data
    try:
        base=plan['baseurl'];candidate=next(x for x in plan['package_candidates'] if x['arch']=='x86_64')
        repo=['dnf','--repofrompath=jpeg8-review,'+base,'--repo=jpeg8-review']
        search=run(repo+['search','libjpeg-turbo8','libjpeg8']);query=run(repo+['repoquery','--available','--whatprovides','libjpeg.so.8(LIBJPEG_8.0)(64bit)','--info'])
        report['actual_dnf_search_returncode']=search.returncode;report['actual_dnf_exact_provider_query_returncode']=query.returncode
        rel=candidate['location']
        if Path(rel).is_absolute() or '..' in Path(rel).parts:raise ValueError('Unsafe metadata URL path')
        with tempfile.TemporaryDirectory(prefix='jpeg8-static-review-') as tmp:
            tmp=Path(tmp);rpm=tmp/'candidate.rpm';raw=download(base+rel,2*1024**2)
            if hashlib.sha256(raw).hexdigest()!=candidate['checksum']['value']:raise ValueError('RPM checksum differs from inspected repository metadata')
            rpm.write_bytes(raw);report['RPM_sha256_verified']=hashlib.sha256(raw).hexdigest()
            key=tmp/'copr-pubkey.gpg';key.write_bytes(download('https://download.copr.fedorainfracloud.org/results/aflyhorse/libjpeg/pubkey.gpg',65536))
            fingerprint=run(['gpg','--batch','--homedir',str(tmp),'--with-colons','--show-keys',str(key)])
            report['community_signing_key_fingerprints']=[line.split(':')[9] for line in fingerprint.stdout.splitlines() if line.startswith('fpr:')]
            db=tmp/'rpmdb';db.mkdir();run(['rpm','--dbpath',str(db),'--initdb']);imported=run(['rpmkeys','--dbpath',str(db),'--import',str(key)])
            signature=run(['rpmkeys','--dbpath',str(db),'--checksig','--verbose',str(rpm)])
            report['signature_against_repository_supplied_key_passed']=imported.returncode==0 and signature.returncode==0
            report['key_trust_limit']='Repository-supplied key verifies integrity, not independent endorsement, official Fedora status or deployment approval.'
            provenance=run(['rpm','-qp','--qf',r'%{NAME}|%{VERSION}|%{RELEASE}|%{ARCH}|%{BUILDHOST}|%{BUILDTIME}|%{VENDOR}|%{PACKAGER}|%{SOURCERPM}|%{LICENSE}\n',str(rpm)])
            report['actual_binary_RPM_provenance_fields']=provenance.stdout
            source=next(x for x in plan['package_candidates'] if x['arch']=='src')
            srcbytes=download(base+source['location'],4*1024**2)
            if hashlib.sha256(srcbytes).hexdigest()!=source['checksum']['value']:raise ValueError('SourceRPM metadata checksum mismatch')
            srpm=tmp/'candidate.src.rpm';srpm.write_bytes(srcbytes)
            srcsig=run(['rpmkeys','--dbpath',str(db),'--checksig','--verbose',str(srpm)])
            report['source_RPM_sha256_verified']=hashlib.sha256(srcbytes).hexdigest()
            report['source_RPM_signature_against_repository_key_passed']=srcsig.returncode==0
            sourcepayload=subprocess.run(['rpm2cpio',str(srpm)],check=True,capture_output=True,timeout=30).stdout
            if len(sourcepayload)>16*1024**2:raise RuntimeError('Source RPM payload budget exceeded')
            source_review=[]
            for name,body in regular_cpio_files(sourcepayload):
                if Path(name).suffix in ['.spec','.patch','.map','.ver']:
                    source_review.append({'name':name,'sha256':hashlib.sha256(body).hexdigest(),'text':body.decode('utf-8',errors='replace')[:100000]})
            report['actual_source_RPM_spec_patch_review']=source_review
            report['security_acceptance']='OPEN: source/patch inspection is evidence, not a CVE-free or maintained-package claim'
            for option in ['--provides','--requires','--scripts','--dump']:
                p=run(['rpm','-qp',option,str(rpm)]);report['rpm_'+option[2:]]=p.stdout
            payload=subprocess.run(['rpm2cpio',str(rpm)],check=True,capture_output=True,timeout=30).stdout
            if len(payload)>16*1024**2:raise RuntimeError('RPM payload exceeds inspection budget')
            libraries=[]
            for name,data in regular_cpio_files(payload):
                if not data.startswith(b'\x7fELF') or 'libjpeg.so.' not in Path(name).name:continue
                dest=tmp/'inspected-library.so';dest.write_bytes(data)
                dynamic=run(['readelf','-W','-d',str(dest)]);symbols=run(['readelf','-W','--dyn-syms',str(dest)]);versions=run(['readelf','-W','--version-info',str(dest)])
                libraries.append({'RPM_member':name,'sha256':hashlib.sha256(data).hexdigest(),'actual_SONAME8':'[libjpeg.so.8]' in dynamic.stdout,'actual_LIBJPEG_8_0_version_definition':'LIBJPEG_8.0' in versions.stdout,'exported_jpeg_symbols':[line.strip() for line in symbols.stdout.splitlines() if 'jpeg_' in line and ' UND ' not in line]})
            report['actual_RPM_library_inspection']=libraries;report['status']='static-RPM-inspection-completed-not-original-application-acceptance'
    except Exception as e:report['status']='static-RPM-inspection-failed';report['error']=type(e).__name__+': '+str(e)
    finally:
        import gzip
        (out/'jpeg8-community-RPM-static-review.json').write_text(json.dumps(report,indent=2));(out/'jpeg8-static-command-outputs.json.gz').write_bytes(gzip.compress(json.dumps(logs,indent=2).encode(),9,mtime=0));print(json.dumps(report,indent=2))
    if report['status']=='static-RPM-inspection-failed':raise SystemExit(1)
if __name__=='__main__':main()
