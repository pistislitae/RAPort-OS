"""Scope original Software backend execution translation to this process only."""
import os,subprocess
if os.environ.get('DESERT_FEDORA_SOFTWARE_BACKEND')=='1':
    from fedora_bridge import translate
    _original_popen=subprocess.Popen
    class FedoraPackagePopen(_original_popen):
        def __init__(self,args,*rest,**kw):
            super().__init__(translate(args,shell=kw.get('shell',False)),*rest,**kw)
    subprocess.Popen=FedoraPackagePopen

    if os.environ.get("DESERT_NATIVE_BADGE_DIAGNOSTICS"):
        from native_badge_diagnostics import install
        install()
