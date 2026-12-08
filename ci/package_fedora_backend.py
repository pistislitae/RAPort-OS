"""Package the real native backend without changing original application bytes."""
import hashlib,json,shutil
from pathlib import Path

def package_backend(payload,source=Path('/project/src')):
    root=payload/'opt/desert-compat/software-native-api';shutil.copytree(source/'fedora_software_api',root,ignore=shutil.ignore_patterns('__pycache__'))
    libexec=payload/'usr/libexec';libexec.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source/'fedora_package_backend.py',libexec/'desert-fedora-package-backend.py')
    for name,operation in [('backend',''),('transaction',' transaction')]:
        p=libexec/('desert-fedora-package-'+name)
        p.write_text('#!/bin/sh\n# Never run native system Python against an embedded app ABI.\nunset PYTHONHOME PYTHONPATH LD_LIBRARY_PATH LD_PRELOAD\nexec /usr/bin/python3 -I /usr/libexec/desert-fedora-package-backend.py'+operation+' "$@"\n');p.chmod(0o755)
    launcher=payload/'usr/local/bin/desert-software';s=launcher.read_text();line='exec /usr/libexec/desert-original-binaries/desert-software "$@"'
    assert s.count(line)==1
    s=s.replace(line,'export PYTHONPATH="/opt/desert-compat/software-native-api:$PYTHONPATH"\nexport DESERT_FEDORA_SOFTWARE_BACKEND=1\n'+line);launcher.write_text(s)
    hashes={p.relative_to(payload).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in [*root.rglob('*'),*(libexec.glob('desert-fedora-package-*'))] if p.is_file()}
    meta=payload/'opt/desert-compat';(meta/'native-software-backend-hashes.json').write_text(json.dumps(hashes,indent=2))
    return {'native_backend':'RPM/DNF with native AppStream/Flatpak; original UI ELF unchanged','ubuntu_libraries_used':False,'root_helper_auto_authorizes':False,'local_DEB_and_legacy_repo_operations_accepted':False,'complete_software_functionality_accepted':False}
