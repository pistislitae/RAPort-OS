"""Inventory original desktop ELFs and native Fedora runtime providers, without ELF execution.
An Ubuntu-origin original desktop component is NOT mislabeled as a Fedora-source rebuild.
Generic original compatibility libraries are an explicit native-replacement backlog.
"""
import gzip,hashlib,json,os,re,subprocess
from pathlib import Path

def elf(path):
    try:
        with path.open('rb') as f:return f.read(4)==b'\x7fELF'
    except OSError:return False

def classify(path,original=False,native_hashes=None):
    name=str(path);key=name.lstrip('/')
    if native_hashes and key in native_hashes:return 'source-built-on-Fedora-runtime-hash-verified'
    if original:
        if name.startswith('/usr/share/desert-settings/apps-'):return 'original-desktop-variant-ELF-needs-own-native-ABI-and-action-evidence'
        if name.startswith('/opt/desert-compat/greeter-review/'):return 'original-greeter-review-only-not-enabled-or-runtime-accepted'
        if '/xfce4/panel/plugins/libdesert' in name:return 'original-Desert-desktop-plugin-ELF-reused-not-native-source-rebuild'
        if name.startswith(('/usr/local/bin/','/usr/libexec/desert-original-')):return 'original-desktop-application-or-helper-ELF-reused'
        return 'original-upstream-library-needs-native-Fedora-provider-or-source-build'
    return 'resolve-native-RPM-owner'

def audit(destination):
    def run(args):return subprocess.run(args,check=True,capture_output=True,text=True,timeout=35).stdout
    meta=Path('/opt/desert-compat');original=json.loads((meta/'rpm-original-file-hashes.json').read_text());native=json.loads((meta/'native-python-file-hashes.json').read_text())
    bridge=json.loads((meta/'native-glx-bridge-receipt.json').read_text())
    if bridge.get('native_Fedora_build') is not True:raise RuntimeError('Native bridge source-build provenance missing')
    native['opt/desert-compat/libdesert-glx-software-rebind.so']=bridge['library_sha256']
    helpers=json.loads((meta/'helper-manifest.json').read_text());helperdeps={r['sha256']:r.get('needed',[]) for r in helpers}
    official={}
    rpm_manifest=Path('/opt/desert-repository-python/reports/actual-RPM-file-hashes.json.gz')
    if (meta/'repository-runtime-packaging.json').is_file() and rpm_manifest.is_file():
        for row in json.loads(gzip.decompress(rpm_manifest.read_bytes())):
            key='opt/desert-repository-python/prefix/'+row['path']
            if key in native:
                if native[key]!=row['sha256'] or hashlib.sha256(Path('/'+key).read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('Official RPM prefix hash changed')
                official[key]=row['sha256']
    def classification(path,original=False):
        if str(path).lstrip('/') in official:return 'actual-Fedora45-signed-RPM-payload-hash-verified-historical-not-current'
        return classify(path,original,native)
    cache={}
    for line in run(['/sbin/ldconfig','-p']).splitlines():
        m=re.search(r'^\s*(\S+) .*?=> (\S+)',line)
        if m:cache.setdefault(m[1],[]).append(m[2])
    owner_cache={}
    def owner(path):
        path=str(Path(path).resolve())
        if path not in owner_cache:
            p=subprocess.run(['rpm','-qf','--qf','%{NAME}|%{VERSION}-%{RELEASE}|%{VENDOR}',path],capture_output=True,text=True,timeout=15)
            owner_cache[path]=p.stdout.strip() if p.returncode==0 else None
        return owner_cache[path]
    entries=[];needs_native=[];unresolved=[]
    for key,expected in original.items():
        p=Path('/'+key)
        if not elf(p):continue
        actual=hashlib.sha256(p.read_bytes()).hexdigest()
        if actual!=expected:raise RuntimeError('Original ELF changed: '+str(p))
        kind=classification(p,True)
        if kind.startswith('original-upstream-library'):needs_native.append(str(p))
        dynamic=run(['readelf','-d',str(p)])
        needed=re.findall(r'\(NEEDED\).*?\[(.*?)\]',dynamic) or helperdeps.get(actual,[])
        deps=[]
        for soname in needed:
            candidates=[]
            if (Path('/opt/desert-native-python-abi-probe/lib')/soname).is_file():candidates.append(str(Path('/opt/desert-native-python-abi-probe/lib')/soname))
            for base in ['/opt/desert-repository-python/prefix/usr/lib64','/opt/desert-compat/jpeg8-legacy-evaluation/lib']:
                if (Path(base)/soname).is_file():candidates.append(str(Path(base)/soname))
            candidates+=cache.get(soname,[])
            resolved=next((Path(x).resolve() for x in candidates if Path(x).is_file()),None)
            row={'soname':soname,'resolved_path':str(resolved) if resolved else None}
            if resolved:
                rel=str(resolved).lstrip('/');row['classification']=classification(resolved,rel in original);row['rpm_owner']=owner(resolved)
                if rel in native:
                    if hashlib.sha256(resolved.read_bytes()).hexdigest()!=native[rel]:raise RuntimeError('Native-source library changed: '+str(resolved))
                elif row['rpm_owner'] is None:unresolved.append(row)
            else:unresolved.append(row)
            deps.append(row)
        entries.append({'path':str(p),'original_sha256_verified':actual,'classification':kind,'needed':deps,
                        'statically_linked_or_no_recorded_dynamic_entries':not bool(needed)})
    mapped=set()
    for p in Path('/proc').glob('[0-9]*/maps'):
        try:
            for line in p.read_text().splitlines():
                if '/' not in line:continue
                path='/'+line.split('/',1)[1]
                if '.so' in path and not path.endswith(' (deleted)') and Path(path).is_file():mapped.add(str(Path(path).resolve()))
        except OSError:pass
    loaded=[]
    for path in sorted(mapped):
        rel=path.lstrip('/');loaded.append({'path':path,'classification':classification(path,rel in original),'rpm_owner':owner(path)})
    private_built_runtime=[]
    for rel,expected in native.items():
        path=Path('/'+rel)
        if not elf(path) or rel in official:continue
        private_built_runtime.append({'path':str(path),'rpm_owner':owner(path),'classification':'private-source-build-not-actual-Fedora-repository-package','replacement_or_original_ABI_blocker_open':True})
    report={'verified_historical_official_RPM_prefix_regular_files':len(official),'target':'Fedora45 XFCE X11 existing installation','private_source_built_ELF_runtime_migration_backlog':private_built_runtime,
      'actual_Fedora_repository_packages_only_requirement_satisfied':False,
      'source_build_does_not_count_as_Fedora_repository_provider':True,'original_ELF_inventory':entries,'original_ELF_count':len(entries),
      'actual_loaded_libraries_for_this_test_only':loaded,'native_provider_replacement_backlog':needs_native,'unresolved_static_dependencies':unresolved,
      'all_original_upstream_libraries_replaced_with_native_Fedora':not needs_native and not unresolved,
      'all_features_functionally_accepted':False,'not_an_entire_Ubuntu_OS_library_inventory':True,
      'scope':'All original ELFs packaged by this desktop port, plus actually loaded libraries in current processes. Static dependency resolution is not feature/action acceptance or proof of every dlopen path.'}
    Path(destination).write_text(json.dumps(report,indent=2));return report
