#!/usr/bin/env python3
"""Build original Settings' image dependency on Fedora using isolated native Python."""
import io,json,os,subprocess
from pathlib import Path
PREFIX=Path('/opt/desert-native-python-abi-probe')
PILLOW='12.0.0'

def main():
    if os.environ.get('GITHUB_ACTIONS')!='true' or 'ID=fedora' not in Path('/etc/os-release').read_text():
        raise RuntimeError('Native Fedora Actions build only')
    env={**os.environ,'LD_LIBRARY_PATH':str(PREFIX/'lib'),'PYTHONHOME':str(PREFIX)}
    python=str(PREFIX/'bin/python3.14')
    subprocess.run([python,'-m','pip','install','--no-cache-dir','--no-binary=Pillow','Pillow=='+PILLOW],check=True,env=env)
    smoke='import io,json;from PIL import Image;import PIL; b=io.BytesIO();Image.new("RGB",(8,8),(12,34,56)).save(b,"PNG");b.seek(0);assert Image.open(b).getpixel((0,0))==(12,34,56);print(json.dumps({"pillow":PIL.__version__,"image_roundtrip":True,"compiled_on_fedora":True}))'
    result=subprocess.run([python,'-c',smoke],check=True,env=env,capture_output=True,text=True)
    path=Path('/report/native-python-abi-report.json');report=json.loads(path.read_text())
    report['native_pillow_smoke']=json.loads(result.stdout);path.write_text(json.dumps(report,indent=2))
    print(json.dumps(report['native_pillow_smoke']),flush=True)

if __name__=='__main__':main()
