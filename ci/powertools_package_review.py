# SPDX-License-Identifier: GPL-3.0-or-later
"""Actual APT/DNF search audit of the requested GPL catalogue; no app installation.
Catalogue names are queries, not an assumed Ubuntu/Fedora functional mapping.
"""
import gzip,json,os,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/powertools_addon'))
from powertools import features,query_plan,BLOCKED

def main(distro,out):
    if os.environ.get('GITHUB_ACTIONS')!='true' or distro not in {'ubuntu','fedora'}:raise RuntimeError('Disposable explicit repository audit only')
    out.mkdir(parents=True,exist_ok=True);rows=features();names=sorted({p for f in rows for p in f.get('packages',[]) if not p.startswith(('com.','org.','io.','net.'))});commands=[];providers={}
    def run(argv):
        try:
            p=subprocess.run(argv,capture_output=True,text=True,timeout=60,check=False);r={'argv':argv,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
        except (OSError,subprocess.TimeoutExpired) as e:r={'argv':argv,'returncode':None,'error':str(e)}
        commands.append(r);return r
    for name in names:
        if distro=='fedora':
            run(['dnf','search',name]);r=run(['dnf','repoquery','--available','--queryformat',r'%{name}|%{evr}|%{arch}|%{repoid}|%{vendor}\n',name]);actual=[]
            for line in r.get('stdout','').splitlines():
                f=line.split('|')
                if len(f)==5 and f[0]==name:actual.append(dict(zip(['name','evr','arch','repo','vendor'],f)))
            providers[name]={'actual_exact_RPM_providers':actual,'available':r['returncode']==0 and bool(actual),'command_error':r['returncode']!=0,'functional_mapping_or_installation_accepted':False}
        else:
            run(['apt','search',name]);r=run(['apt-cache','policy',name]);providers[name]={'actual_APT_policy':r.get('stdout',''),'command_error':r['returncode']!=0,'same_name_is_not_an_equivalent_Ubuntu_provider':True,'functional_mapping_or_installation_accepted':False}
    report={'distribution':distro,'actual_catalogue_features':len(rows),'actual_unique_non_Flatpak_name_queries':len(names),'actual_search_commands':sum(x['argv'][:2] in [['apt','search'],['dnf','search']] for x in commands),'query_errors':[{'argv':x['argv'],'returncode':x['returncode']} for x in commands if x['returncode']!=0],'actual_provider_results':providers,'feature_statuses':[{'id':f['id'],'catalogue_packages':f.get('packages',[]),'shell_replacement_blocked':f['id'] in BLOCKED,'all_required_RPM_names_available':all(providers[p].get('available') is True for p in f.get('packages',[]) if p in providers) if distro=='fedora' else None,'Flatpak_IDs_need_separate_trusted_remote_and_arch_review':[p for p in f.get('packages',[]) if p not in providers],'functional_acceptance':False} for f in rows],'application_packages_installed':False,'repositories_enabled':False,'all_Zorin_Winux_Pro_features_implemented':False,'full_parity':False,'scope':'Metadata search only. Even all RPM names available does not prove Flatpak/architecture/runtime/security/feature equivalence.'}
    (out/(distro+'-PowerTools-package-review.json')).write_text(json.dumps(report,indent=2));(out/(distro+'-actual-query-commands.json.gz')).write_bytes(gzip.compress(json.dumps(commands).encode(),9,mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ['actual_provider_results','feature_statuses']},indent=2))
if __name__=='__main__':main(sys.argv[1],Path(sys.argv[2]))
