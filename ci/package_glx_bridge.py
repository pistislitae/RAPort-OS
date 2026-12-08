"""Package accepted native compatibility glue; never rewrite the original picom ELF."""
import hashlib,json,shutil,subprocess
from pathlib import Path

BRIDGE=Path('/opt/desert-compat/libdesert-glx-software-rebind.so')
RECEIPT=Path(__file__).with_name('glx-bridge-validated.json')

def package_bridge(payload,hashes,bridge=BRIDGE,receipt_path=RECEIPT):
    receipt=json.loads(receipt_path.read_text())
    if not receipt.get('actual_visual_checks_passed') or not receipt.get('native_Fedora_build'):
        raise RuntimeError('Native GLX runtime evidence missing')
    if hashlib.sha256(Path(__file__).with_name('glx_software_rebind.c').read_bytes()).hexdigest()!=receipt['source_C_sha256']:
        raise RuntimeError('Native bridge source changed since accepted trial')
    if hashlib.sha256(bridge.read_bytes()).hexdigest()!=receipt['library_sha256']:
        raise RuntimeError('Native bridge binary changed since accepted trial')
    original=payload/'usr/local/bin/picom'
    if hashlib.sha256(original.read_bytes()).hexdigest()!=receipt['original_picom_elf_sha256']:
        raise RuntimeError('Original compositor identity changed')
    relocated=payload/'usr/libexec/desert-original-binaries/picom';relocated.parent.mkdir(parents=True,exist_ok=True)
    relocated_key=relocated.relative_to(payload).as_posix()
    expected=hashes.pop('usr/local/bin/picom');original.rename(relocated);hashes[relocated_key]=expected
    target=payload/str(BRIDGE).lstrip('/');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(bridge,target)
    original.write_text('''#!/bin/sh
# Native Fedora compatibility only. Original compositor/effects remain unchanged.
# Auto-enable only the accepted llvmpipe path; no global loader configuration.
export LD_PRELOAD="/opt/desert-compat/libdesert-glx-software-rebind.so${LD_PRELOAD:+:$LD_PRELOAD}"
export DESERT_GLX_SOFTWARE_REBIND="${DESERT_GLX_SOFTWARE_REBIND:-1}"
exec /usr/libexec/desert-original-binaries/picom "$@"
''');original.chmod(0o755)
    meta=payload/'opt/desert-compat';manifest=meta/'helper-manifest.json';rows=json.loads(manifest.read_text())
    # Historical helper-manifest covers16helpers, not the compositor.
    # Preserve that set for exact retained evidence; compositor has its own receipt/hash.
    for row in rows:
        if row['name']=='picom':row.update(runtime_binary='/'+relocated_key,entrypoint='/usr/local/bin/picom',compatibility_launcher=True)
    manifest.write_text(json.dumps(rows,indent=2));hashes['opt/desert-compat/helper-manifest.json']=hashlib.sha256(manifest.read_bytes()).hexdigest()
    (meta/'native-glx-bridge-receipt.json').write_text(json.dumps(receipt,indent=2))
    dynamic=subprocess.run(['readelf','-d',str(target)],check=True,text=True,capture_output=True).stdout
    import re
    needed=sorted(set(n+'()(64bit)' for n in re.findall(r'\(NEEDED\).*?\[(.*?)\]',dynamic)))
    for name in needed:
        if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.so(?:\.[0-9]+)*\(\)\(64bit\)',name):raise ValueError('Invalid native bridge dependency')
    return {'accepted_visual_run_id':receipt['run_id'],'native_bridge_sha256':receipt['library_sha256'],'requires':needed,
            'original_compositor_relocated_unchanged':'/'+relocated_key,'process_local_only':True,
            'hardware_renderer_passthrough':True,'hardware_runtime_tested':False,'production_ready':False}
