#!/usr/bin/env python3
"""Real distribution package searches; no original execution, install, or guessed name mapping."""
import concurrent.futures,gzip,hashlib,json,os,re,subprocess,sys
from pathlib import Path

def search_term(soname):
    stem=soname.split('.so',1)[0]
    return stem if re.fullmatch(r'[A-Za-z0-9_+.-]+',stem) else None

def fedora_providers(stdout):
    rows=[]
    for line in stdout.splitlines():
        parts=line.split('|')
        if len(parts)!=6:continue
        name,evr,arch,repo,vendor,source=parts
        if not re.fullmatch(r'[A-Za-z0-9+_.-]+',name):continue
        rows.append({'name':name,'evr':evr,'arch':arch,'repo_id':repo,'vendor':vendor,'source_rpm':source,
          'matches_official_Fedora_metadata':vendor=='Fedora Project' and repo not in ('','@System','@commandline')})
    return rows

def main():
    plan=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    release=Path('/etc/os-release').read_text();fedora='ID=fedora' in release;ubuntu='ID=ubuntu' in release
    if not fedora and not ubuntu:raise RuntimeError('Run in Fedora or Ubuntu container, never guess package manager')
    distro='fedora' if fedora else 'ubuntu';logs=[]
    env={**os.environ,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','DEBIAN_FRONTEND':'noninteractive'}
    def run(argv):
        try:
            p=subprocess.run(argv,capture_output=True,text=True,timeout=100,env=env)
            row={'argv':argv,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
        except subprocess.TimeoutExpired as e:
            row={'argv':argv,'returncode':None,'stdout':str(e.stdout or ''),'stderr':'timeout; not an absent-package verdict'}
        logs.append(row);return row
    terms=sorted(set(filter(None,[search_term(s) for s in plan['sonames']]+plan['extra_search_terms'])))
    def search(term):return run((['dnf','--cacheonly','search'] if fedora else ['apt','search','--names-only'])+[term])
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        searches=list(pool.map(search,terms))
    mappings=[]
    if fedora:
        fmt=r'%{name}|%{evr}|%{arch}|%{repoid}|%{vendor}|%{sourcerpm}\n'
        def lookup(item):
            soname,capability=item
            flags=[] if capability.startswith('/') else ['--cacheonly']
            row=run(['dnf',*flags,'repoquery','--available','--whatprovides',capability,'--queryformat',fmt])
            providers=fedora_providers(row['stdout']) if row['returncode']==0 else []
            return {'original_required_soname':soname,'searched_term':search_term(soname) if soname else 'see-extra-search-terms','capability':capability,
              'repoquery_returncode':row['returncode'],'actual_repository_providers':providers,
              'status':('metadata-query-failed-not-package-absence' if row['returncode']!=0 else ('candidate-not-ABI-or-action-accepted' if providers else 'no-provider-in-queried-enabled-repositories-not-substituted'))}
        items=[(s,s+'()(64bit)') for s in plan['sonames']]+[(None,c) for c in plan.get('extra_capabilities',[]) if not c.startswith('/')]
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:mappings=list(pool.map(lookup,items))
        # File capabilities can require uncached filelists: fetch normally, serially.
        mappings.extend(lookup((None,c)) for c in plan.get('extra_capabilities',[]) if c.startswith('/'))
    else:
        def apt_lookup(soname):
            row=run(['apt-file','--package-only','--regexp','search','/'+re.escape(soname)+'$'])
            providers=sorted(set(l.strip() for l in row['stdout'].splitlines() if re.fullmatch(r'[a-z0-9][a-z0-9+.-]+(?::[a-z0-9]+)?',l.strip())))
            # apt-file documents exit1 for a valid query with no matches.
            if row['returncode']==1 and not row['stdout'].strip() and not row['stderr'].strip():row['valid_no_provider_result']=True
            return {'original_required_soname':soname,'searched_term':search_term(soname),'apt_file_returncode':row['returncode'],
              'actual_Ubuntu_repository_package_providers':providers,
              'not_original_ISO_installed_package_owner_proof':True}
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            mappings=list(pool.map(apt_lookup,sorted(set(plan['sonames']+['libpython3.14.so.1.0','libjpeg.so.8']))))
    raw=json.dumps(sorted(logs,key=lambda r:r['argv']),indent=2).encode();z=gzip.compress(raw,9,mtime=0)
    (out/(distro+'-actual-command-outputs.json.gz')).write_bytes(z)
    report={'distribution':distro,'os_release':release,'original_inventory_scope':plan['origin'],
      'original_selected_ELF_count':plan['original_ELF_count'],'original_soname_count':len(plan['sonames']),
      'actual_search_command_count':len(searches),'all_search_commands_executed':all(r['returncode'] is not None for r in searches),
      'discovery_completed_without_command_errors':all(r['returncode']==0 or r.get('valid_no_provider_result') for r in logs),
      'command_errors':[{'argv':r['argv'],'returncode':r['returncode'],'stderr':r['stderr'][-2500:]} for r in logs if r['returncode']!=0 and not r.get('valid_no_provider_result')],
      'soname_mappings':mappings,'command_log_sha256':hashlib.sha256(raw).hexdigest(),
      'command_log_gzip_sha256':hashlib.sha256(z).hexdigest(),'packages_installed_by_this_script':False,
      'repository_metadata_not_original_ISO_installed_package_versions':True,'all_requested_Fedora_repository_dependencies_satisfied':False,
      'source_build_is_not_a_Fedora_repository_package':True,'ABI_API_original_UI_and_functional_tests_still_required':True}
    (out/(distro+'-repository-discovery.json')).write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ['soname_mappings','os_release']},indent=2))
    if not report['discovery_completed_without_command_errors']:raise SystemExit('Repository command errors are not package-absence or acceptance evidence')
if __name__=='__main__':main()
