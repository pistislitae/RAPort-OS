#!/usr/bin/env python3
"""Read-only Fedora/Xfce target facts. No root, network, identifiers or changes.
Run as your ordinary logged-in desktop user: python3 laptop_preflight.py
Output is local JSON on stdout; inspect it before choosing to share it.
This is NOT an installer or a hardware/port-parity acceptance test.
"""
import json,os,platform,shlex,shutil,subprocess
from pathlib import Path

def query(argv):
    try:
        p=subprocess.run(argv,capture_output=True,text=True,timeout=10,check=False)
        return p.stdout.strip() if p.returncode==0 else None
    except (OSError,subprocess.TimeoutExpired):return None

def release(path=Path('/etc/os-release')):
    result={}
    try:
        for line in path.read_text().splitlines():
            key,sep,value=line.partition('=')
            if sep and key in ['ID','VERSION_ID','VARIANT_ID','NAME','VARIANT']:
                try:tokens=shlex.split(value)
                except ValueError:continue
                if len(tokens)==1:result[key]=tokens[0]
    except OSError:pass
    return result

def collect():
    info=release()
    desktop=os.environ.get('XDG_CURRENT_DESKTOP','unknown')
    session=os.environ.get('XDG_SESSION_TYPE','unknown')
    # Package versions are deliberately limited; do not expose a package inventory.
    versions={name:query(['rpm','-q','--qf','%{VERSION}-%{RELEASE}.%{ARCH}',name]) for name in ['xfce4-session','xfce4-panel','xfwm4','python3','glibc','selinux-policy-targeted']}
    memory=None
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemTotal:'):memory=round(int(line.split()[1])/1024**2,1);break
    except (OSError,ValueError,IndexError):pass
    storage={}
    for label,path in [('system','/'),('home',str(Path.home()))]:
        try:
            usage=shutil.disk_usage(path);storage[label]={'total_GiB':round(usage.total/1024**3,1),'free_GiB':round(usage.free/1024**3,1)}
        except OSError:storage[label]={'unavailable':True}
    devices=[]
    raw=query(['lspci','-mm'])
    for line in (raw or '').splitlines():
        try:fields=shlex.split(line)
        except ValueError:continue
        # Discard bus addresses/subsystem IDs and all identifiers; model names only.
        if len(fields)>=4 and any(x in fields[1].lower() for x in ['vga','3d controller','display controller']):
            devices.append({'class':fields[1],'vendor':fields[2],'model':fields[3]})
    known={'Fedora':info.get('ID')=='fedora','Xfce_session':any(x.casefold()=='xfce' for x in desktop.split(':')),'X11_session':session=='x11','x86_64':platform.machine()=='x86_64','Fedora45_candidate_only':info.get('VERSION_ID')=='45'}
    return {'purpose':'read-only laptop target preflight, NOT installation or full parity acceptance','read_only':True,'network_requests':0,'requires_root':False,'identifiers_intentionally_omitted':['username','hostname','machine-id','serial numbers','MAC/IP addresses','disk UUIDs','full package inventory'],'os':info,'architecture':platform.machine(),'desktop':desktop,'session_type':session,'package_versions':versions,'SELinux_mode':query(['getenforce']),'RAM_GiB_approximate':memory,'storage':storage,'graphics_model_names_only':devices,'candidate_target_prerequisites':known,'all_candidate_target_facts_match':all(known.values()),'physical_hardware_login_and_SELinux_acceptance':False,'installation_authorized_by_this_report':False,'full_parity':False,'note':'Unknown/mismatching target facts must not be bypassed. Even all matching facts do not prove runtime, boot, GPU or login acceptance.'}

if __name__=='__main__':print(json.dumps(collect(),indent=2))
