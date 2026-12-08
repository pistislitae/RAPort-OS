"""Inspect actual signed Fedora44 release RPMs for original Python ABI; no cross-release install."""
import gzip,hashlib,json,re,subprocess,sys,tempfile
from pathlib import Path
from inspect_jpeg8_repository_candidate import regular_cpio_files

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);logs=[]
    report={'source':'Official Fedora44 fedora release repository only, inspected in disposable Fedora45 environment','cross_release_packages_installed':False,'production_repository_configuration_changed':False,'private_source_build_used':False,'Ubuntu_runtime_used':False,'original_application_executed':False,'original_application_accepted':False,'expected_original_PyRuntime_bytes':316592}
    def run(args):
        p=subprocess.run(args,capture_output=True,text=True,timeout=180);logs.append({'argv':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr});return p
    base=['dnf','--releasever=44','--repo=fedora']
    try:
        packages=['python3','python3-libs','python3-gobject-base','python3-pillow','python3-ephem']
        searches=[]
        for name in packages:
            q=run(base+['search',name]);searches.append({'term':name,'returncode':q.returncode})
        report['actual_DNF_searches_before_any_download']=searches
        if any(q['returncode'] for q in searches):raise RuntimeError('Official release44 search failed; not package absence')
        info=run(base+['repoquery','--available','--latest-limit=1','--arch=x86_64,noarch','--info',*packages]);report['actual_release_RPM_metadata']=info.stdout
        if info.returncode:raise RuntimeError('Release44 metadata query failed')
        with tempfile.TemporaryDirectory(prefix='fedora44-python-static-') as tmp:
            tmp=Path(tmp);q=run(base+['download','--destdir',str(tmp),'python3-libs.x86_64'])
            if q.returncode:raise RuntimeError('Actual Fedora44 python3-libs download failed')
            rpms=list(tmp.glob('python3-libs-*.rpm'))
            if len(rpms)!=1:raise RuntimeError('Expected exactly one actual python3-libs RPM')
            rpm=rpms[0];sig=run(['rpmkeys','--checksig','--verbose',str(rpm)])
            report['RPM_file']=rpm.name;report['RPM_sha256']=hashlib.sha256(rpm.read_bytes()).hexdigest();report['signature_check_returncode']=sig.returncode
            # Do NOT bootstrap trust from an unknown package or silently call NOKEY verified.
            report['signature_verified_with_existing_Fedora_keyring']=sig.returncode==0 and 'NOKEY' not in (sig.stdout+sig.stderr)
            provenance=run(['rpm','-qp','--qf',r'%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}|%{BUILDHOST}|%{SOURCERPM}\n',str(rpm)]);report['actual_RPM_provenance']=provenance.stdout
            payload=subprocess.run(['rpm2cpio',str(rpm)],capture_output=True,check=True,timeout=90).stdout
            if len(payload)>160*1024**2:raise RuntimeError('Python RPM payload inspection budget exceeded')
            libraries=[]
            for name,data in regular_cpio_files(payload):
                if not Path(name).name.startswith('libpython3.14.so') or not data.startswith(b'\x7fELF'):continue
                path=tmp/'inspected-libpython.so';path.write_bytes(data)
                symbols=run(['readelf','-W','--dyn-syms',str(path)]);rows=[l.strip() for l in symbols.stdout.splitlines() if re.search(r'\b_PyRuntime\b',l)]
                raw_size=rows[0].split()[2] if rows else '';size=int(raw_size,16 if raw_size.startswith('0x') else 10) if raw_size else None
                libraries.append({'RPM_member':name,'sha256':hashlib.sha256(data).hexdigest(),'actual_PyRuntime_symbol_rows':rows,'actual_PyRuntime_bytes':size,'original_size_prerequisite_matches':size==316592})
            report['actual_library_inspection']=libraries;report['status']='static-inspection-completed-not-import-or-original-action-acceptance'
            report['scope_limit']='A release44 package is NOT a Fedora45 repository package. Size equality alone is NOT ABI compatibility; all required modules, versioned symbols, dependency closure, install/rollback and original actions need isolated verification. No host system Python replacement permitted.'
    except Exception as e:report['status']='static-inspection-failed';report['error']=type(e).__name__+': '+str(e)
    finally:
        (out/'fedora44-original-python-ABI-static-review.json').write_text(json.dumps(report,indent=2));(out/'fedora44-python-static-commands.json.gz').write_bytes(gzip.compress(json.dumps(logs,indent=2).encode(),9,mtime=0));print(json.dumps(report,indent=2))
    if report['status']=='static-inspection-failed':raise SystemExit(1)
if __name__=='__main__':main()
