#!/usr/bin/env python3
"""Actions/Fedora-only ABI experiment: upstream CPython, NEVER Ubuntu runtime bytes.
Does not change Fedora's system Python or claim the original Settings app is fixed.
"""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,tarfile,urllib.request
VERSION='3.14.4'
URL='https://www.python.org/ftp/python/3.14.4/Python-3.14.4.tar.xz'
SHA256='d923c51303e38e249136fc1bdf3568d56ecb03214efdef48516176d3d7faaef8'
EXPECTED_RUNTIME_BYTES=int('4d4b0',16)
PREFIX=Path('/opt/desert-native-python-abi-probe')
# Fedora OpenSSL removes fixed-version TLS method APIs; use generic TLS_method.
# This does NOT disable the TLS1.2 protocol or restore removed OpenSSL APIs.
NATIVE_CPPFLAGS='-DOPENSSL_NO_SSL3 -DOPENSSL_NO_SSL3_METHOD -DOPENSSL_NO_TLS1_METHOD -DOPENSSL_NO_TLS1_1_METHOD -DOPENSSL_NO_TLS1_2_METHOD'

def command(args,**kw):
    print('RUN',' '.join(map(str,args)),flush=True)
    return subprocess.run(list(map(str,args)),check=True,**kw)

def runtime_symbol(path):
    text=command(['readelf','-W','--dyn-syms',path],capture_output=True,text=True).stdout
    rows=[line.strip() for line in text.splitlines() if re.search(r'\b_PyRuntime\b',line)]
    if len(rows)!=1:raise RuntimeError('Expected one exported Python runtime symbol')
    return rows[0],int(rows[0].split()[2],0)

def main():
    if os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('Heavy build belongs on Actions only')
    if Path('/etc/os-release').read_text().find('ID=fedora')<0:raise RuntimeError('Compile only on native Fedora')
    out=Path('/report');out.mkdir(exist_ok=True)
    report={'purpose':'native-source Python ABI experiment, NOT original-app rebuild or acceptance',
      'upstream_version':VERSION,'url':URL,'source_sha256':SHA256,'ubuntu_runtime_used':False,
      'system_python_replaced':False,'original_settings_tested':False,'expected_original_runtime_size':EXPECTED_RUNTIME_BYTES}
    try:
        work=Path('/var/tmp/native-python-abi-probe');work.mkdir(exist_ok=True)
        archive=work/'source.tar.xz'
        with urllib.request.urlopen(URL,timeout=90) as response,archive.open('wb') as target:
            total=0
            while block:=response.read(1024**2):
                total+=len(block)
                if total>40*1024**2:raise RuntimeError('Source exceeds budget')
                target.write(block)
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA256:raise RuntimeError('Python source hash mismatch')
        with tarfile.open(archive,'r:xz') as t:t.extractall(work,filter='data')
        source=work/('Python-'+VERSION)
        # JIT-disabled first probe needs no foreign LLVM binaries. Matching symbol size
        # alone is insufficient for compatibility: next steps must run original apps.
        flags=['--prefix='+str(PREFIX),'--enable-shared','--with-ensurepip=install','--enable-experimental-jit=no']
        report['configure_flags']=flags
        report['native_cppflags']=NATIVE_CPPFLAGS
        build_env={**os.environ,'CPPFLAGS':NATIVE_CPPFLAGS}
        command([source/'configure',*flags],cwd=source,env=build_env)
        command(['make','-j2'],cwd=source,env=build_env)
        row,size=runtime_symbol(source/'libpython3.14.so.1.0')
        report.update(built_runtime_symbol=row,native_runtime_size=size,runtime_size_matches_original=size==EXPECTED_RUNTIME_BYTES)
        command(['make','altinstall'],cwd=source,env={**build_env,'MAKEFLAGS':'-j1'})
        lib=PREFIX/'lib/libpython3.14.so.1.0'
        row,size=runtime_symbol(lib);report.update(runtime_symbol=row,native_runtime_size=size,
          runtime_size_matches_original=size==EXPECTED_RUNTIME_BYTES,library_sha256=hashlib.sha256(lib.read_bytes()).hexdigest())
        env={**os.environ,'LD_LIBRARY_PATH':str(PREFIX/'lib'),'PYTHONHOME':str(PREFIX)}
        python=PREFIX/'bin/python3.14'
        result=command([python,'-c','import json,sys,ssl,ctypes,sqlite3;print(json.dumps({"version":sys.version,"prefix":sys.prefix,"smoke_test":True}))'],env=env,capture_output=True,text=True)
        report['native_python_smoke']=json.loads(result.stdout)
        report['status']='native-python-built-and-smoke-tested'
        if size==EXPECTED_RUNTIME_BYTES:
            # Build GI extensions against Fedora's cairo/GLib and this native interpreter.
            # No wheel/runtime/extension from the ISO or Ubuntu is used.
            command([python,'-m','pip','install','--no-cache-dir','--no-binary=PyGObject,pycairo','PyGObject==3.54.2','pycairo==1.28.0'],env=env)
            result=command([python,'-c','import gi,json,cairo;gi.require_version("Gtk","3.0");from gi.repository import Gtk;print(json.dumps({"gi":gi.__version__,"gtk_major":Gtk.get_major_version(),"native_gi_import":True}))'],env=env,capture_output=True,text=True)
            report['native_gi_smoke']=json.loads(result.stdout)
        shutil.copy2(source/'LICENSE',PREFIX/'LICENSE')
        for p in PREFIX.rglob('__pycache__'):shutil.rmtree(p)
        # The diagnostic runtime is not integrated with or installed over system apps.
        report['original_app_acceptance']='NOT TESTED: needs isolated original Settings execution and per-action checks'
    except Exception as e:
        report['status']='native-python-experiment-failed';report['error']=type(e).__name__+': '+str(e)
        raise
    finally:
        (out/'native-python-abi-report.json').write_text(json.dumps(report,indent=2))
        print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
