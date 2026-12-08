#!/usr/bin/env python3
"""Build the original theme daemon's real astronomy dependency on Fedora, not a stub."""
import hashlib,json,os,shutil,subprocess,urllib.request
from pathlib import Path
PREFIX=Path('/opt/desert-native-python-abi-probe')
VERSION='4.2.1'
SHA256='920cb30369c79fde1088c2060d555ea5f8a50fdc80a9265832fd5bf195cf147f'
URL='https://files.pythonhosted.org/packages/source/e/ephem/ephem-'+VERSION+'.tar.gz'

def main():
    if os.environ.get('GITHUB_ACTIONS')!='true' or 'ID=fedora' not in Path('/etc/os-release').read_text():raise RuntimeError('Native Fedora Actions build only')
    scratch=Path('/var/tmp/native-theme-deps');scratch.mkdir(exist_ok=True);archive=scratch/'ephem.tar.gz'
    with urllib.request.urlopen(URL,timeout=90) as response:
        data=response.read(8*1024**2+1)
    if len(data)>8*1024**2 or hashlib.sha256(data).hexdigest()!=SHA256:raise RuntimeError('Ephem source archive hash/size mismatch')
    archive.write_bytes(data)
    env={**os.environ,'LD_LIBRARY_PATH':str(PREFIX/'lib'),'PYTHONHOME':str(PREFIX)};python=PREFIX/'bin/python3.14'
    subprocess.run([str(python),'-m','pip','install','--no-cache-dir','--no-binary=ephem',str(archive)],check=True,env=env)
    smoke='''import ephem,json
observer=ephem.Observer();observer.lat='0';observer.lon='0';observer.elevation=0
observer.date='2026/03/20 12:00';noon=float(ephem.Sun(observer).alt)
observer.date='2026/03/20 00:00';night=float(ephem.Sun(observer).alt)
assert noon>1 and night<(-1)
print(json.dumps({'ephem':ephem.__version__,'native_extension_import':True,'solar_noon_altitude_rad':noon,'solar_midnight_altitude_rad':night,'real_astronomy_fixture_passed':True,'original_daemon_automatic_switch_accepted':False}))'''
    result=subprocess.run([str(python),'-c',smoke],env=env,check=True,text=True,capture_output=True)
    path=Path('/report/native-python-abi-report.json');report=json.loads(path.read_text());report['native_ephem_smoke']=json.loads(result.stdout);report['native_ephem_source_sha256']=SHA256;path.write_text(json.dumps(report,indent=2));print(result.stdout)
    shutil.rmtree(scratch)
if __name__=='__main__':main()
