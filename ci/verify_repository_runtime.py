#!/usr/bin/env python3
"""Disposable Fedora-only actual repository package installation and ABI/import inspection.
No original ELF execution, no source build, no library relinking or global overrides.
"""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
PACKAGES=['python3.14','python3.14-libs','python3-ephem','python3-gobject-base','python3-pillow','xfce4-docklike-plugin','flatpak-libs','binutils']
EXPECTED_RUNTIME_BYTES=int('4d4b0',16)

def main():
    if os.environ.get('GITHUB_ACTIONS')!='true' or 'ID=fedora' not in Path('/etc/os-release').read_text():raise RuntimeError('Disposable Fedora Actions container only')
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);logs=[];checks={}
    def run(args):
        p=subprocess.run(args,capture_output=True,text=True,timeout=240,env={**os.environ,'LANG':'C.UTF-8'})
        logs.append({'argv':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr});return p
    report={'private_source_build_used':False,'Ubuntu_runtime_used':False,'original_ELF_executed':False,'all_original_UI_actions_accepted':False,'package_checks':checks,'actual_installed_packages':[]}
    try:
        for name in PACKAGES:
            search=run(['dnf','--cacheonly','search',name])
            query=run(['dnf','--cacheonly','repoquery','--available','--arch=x86_64,noarch','--queryformat',r'%{name}|%{evr}|%{arch}|%{repoid}|%{vendor}\n',name])
            rows=[l.split('|') for l in query.stdout.splitlines() if len(l.split('|'))==5]
            if search.returncode or query.returncode or not any(x[0]==name and x[3] in ['fedora','updates'] and x[4]=='Fedora Project' for x in rows):
                raise RuntimeError('No verified official Fedora repo candidate after real search: '+name)
        install=run(['dnf','-y','--setopt=install_weak_deps=False','install',*PACKAGES])
        checks['actual_repo_package_install_succeeded']=install.returncode==0
        if install.returncode:raise RuntimeError('Actual repository package installation failed')
        for name in PACKAGES:
            row=run(['rpm','-q','--qf',r'%{NAME}|%{VERSION}-%{RELEASE}|%{ARCH}|%{VENDOR}\n',name]);report['actual_installed_packages'].extend(row.stdout.splitlines())
        python_lib=Path('/usr/lib64/libpython3.14.so.1.0')
        symbol=run(['readelf','-W','--dyn-syms',str(python_lib)])
        rows=[line.strip() for line in symbol.stdout.splitlines() if re.search(r'\b_PyRuntime\b',line)]
        size=int(rows[0].split()[2],0) if len(rows)==1 else None
        report['original_Python_ABI_prerequisite']={'expected_original_PyRuntime_size':EXPECTED_RUNTIME_BYTES,'actual_Fedora_repo_PyRuntime_size':size,'symbol_rows':rows,'symbol_size_matches':size==EXPECTED_RUNTIME_BYTES,'size_match_alone_is_not_original_app_acceptance':True,'actual_repo_library_sha256':hashlib.sha256(python_lib.read_bytes()).hexdigest()}
        checks['repository_libpython_original_symbol_size_prerequisite']=size==EXPECTED_RUNTIME_BYTES
        imports={}
        for python in ['/usr/bin/python3','/usr/bin/python3.14']:
            imports[python]={}
            for module in ['gi','ephem','PIL']:
                code='import importlib,json,sys;m=importlib.import_module('+repr(module)+');print(json.dumps({"python":sys.version,"module_file":m.__file__}))'
                result=run([python,'-c',code]);imports[python][module]={'passed':result.returncode==0,'stdout':result.stdout,'stderr':result.stderr}
        report['real_module_imports']=imports
        checks['all_required_modules_import_with_repository_Python314']=all(x['passed'] for x in imports['/usr/bin/python3.14'].values())
        report['no_source_build_fallback_or_foreign_extension_path']=True
        report['status']='repository-package-inspection-complete-not-original-UI-acceptance'
    except Exception as e:
        report['status']='repository-package-inspection-failed';report['error']=type(e).__name__+': '+str(e)
    finally:
        (out/'fedora-actual-repository-runtime.json').write_text(json.dumps(report,indent=2))
        import gzip
        (out/'fedora-actual-repository-runtime-commands.json.gz').write_bytes(gzip.compress(json.dumps(logs,indent=2).encode(),9,mtime=0))
        print(json.dumps(report,indent=2))
    if report['status']=='repository-package-inspection-failed':raise SystemExit(1)
if __name__=='__main__':main()
