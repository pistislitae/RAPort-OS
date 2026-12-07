#!/usr/bin/env python3
"""Fedora-source JPEG8 ABI dependency for unchanged original skippy-xd, never Ubuntu bytes."""
from pathlib import Path
import ctypes,hashlib,json,os,shutil,subprocess,tarfile,urllib.request
URL='https://github.com/libjpeg-turbo/libjpeg-turbo/releases/download/3.1.0/libjpeg-turbo-3.1.0.tar.gz'
SHA256='9564c72b1dfd1d6fe6274c5f95a8d989b59854575d4bbee44ade7bc17aa9bc93'
PREFIX=Path('/opt/desert-native-python-abi-probe')

def main():
    if os.environ.get('GITHUB_ACTIONS')!='true' or 'ID=fedora' not in Path('/etc/os-release').read_text():
        raise RuntimeError('Native Fedora Actions build only')
    work=Path('/var/tmp/native-jpeg8');work.mkdir(exist_ok=True);archive=work/'source.tar.gz'
    with urllib.request.urlopen(URL,timeout=90) as r:
        data=r.read(8*1024**2+1)
    if len(data)>8*1024**2 or hashlib.sha256(data).hexdigest()!=SHA256:raise RuntimeError('JPEG source hash/budget mismatch')
    archive.write_bytes(data)
    with tarfile.open(archive,'r:gz') as t:t.extractall(work,filter='data')
    source=work/'libjpeg-turbo-3.1.0';build=work/'build'
    flags=['-DWITH_JPEG8=ON','-DENABLE_SHARED=ON','-DENABLE_STATIC=OFF','-DWITH_TURBOJPEG=OFF','-DWITH_SIMD=OFF','-DCMAKE_BUILD_TYPE=Release']
    subprocess.run(['cmake','-S',str(source),'-B',str(build),*flags],check=True)
    subprocess.run(['cmake','--build',str(build),'--parallel','2'],check=True)
    subprocess.run(['ctest','--test-dir',str(build),'--output-on-failure','--parallel','2'],check=True)
    files=list(build.glob('libjpeg.so.8*'))
    if not files:raise RuntimeError('Native JPEG8 shared library not built')
    for p in files:
        dst=PREFIX/'lib'/p.name
        if p.is_symlink():
            if Path(os.readlink(p)).is_absolute() or '..' in Path(os.readlink(p)).parts:raise ValueError('Unsafe native dependency symlink')
            dst.symlink_to(os.readlink(p))
        else:shutil.copy2(p,dst)
    lib=PREFIX/'lib/libjpeg.so.8'
    symbols=subprocess.run(['readelf','-d',str(lib)],check=True,capture_output=True,text=True).stdout
    if '[libjpeg.so.8]' not in symbols:raise RuntimeError('JPEG8 SONAME mismatch')
    native=ctypes.CDLL(str(lib));assert native.jpeg_std_error
    licenses=PREFIX/'share/licenses/native-jpeg8';licenses.mkdir(parents=True,exist_ok=True)
    for name in ['LICENSE.md','README.ijg']:
        if (source/name).is_file():shutil.copy2(source/name,licenses/name)
    report=Path('/report/native-python-abi-report.json');r=json.loads(report.read_text())
    r['native_jpeg8']={'source_url':URL,'source_sha256':SHA256,'configure_flags':flags,'compiled_on_fedora':True,'upstream_ctest_passed':True,'soname':'libjpeg.so.8','ubuntu_runtime_used':False}
    report.write_text(json.dumps(r,indent=2));shutil.rmtree(work)
    print(json.dumps(r['native_jpeg8']),flush=True)

if __name__=='__main__':main()
