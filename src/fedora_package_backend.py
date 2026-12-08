#!/usr/bin/python3 -I
"""Native Fedora RPM/DNF backend for the unchanged original Software frontend.
Not libapt, not a Debian package installer, and never a success-only compatibility stub.
"""
import json,os,re,subprocess,sys
from pathlib import Path

ENV={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8','HOME':os.environ.get('HOME','/root')}
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9+_.-]{0,180}\Z')
PROTECTED={'rpm','dnf','dnf5','glibc','systemd','fedora-release','xfce4-session','desert-original-evaluation'}

def native_run(args,**kw):return subprocess.run(args,env=ENV,check=True,**kw)
def evr(header):
    return (str(header['epoch'] or '0'),str(header['version']),str(header['release']))
def version(label):return (label[0]+':' if label[0]!='0' else '')+label[1]+'-'+label[2]
def split_version(value):
    epoch,sep,value2=value.partition(':')
    if not sep:epoch,value2='0',epoch
    ver,sep,release=value2.rpartition('-')
    if not sep:ver,release=value2,''
    return epoch,ver,release

def installed_snapshot():
    import rpm
    packages={}
    ts=rpm.TransactionSet()
    for h in ts.dbMatch():
        name=str(h['name']);label=evr(h)
        if name in packages and rpm.labelCompare(label,tuple(packages[name]['label']))<=0:continue
        packages[name]={'name':name,'label':list(label),'version':version(label),'architecture':str(h['arch']),
          'summary':str(h['summary'] or ''),'description':str(h['description'] or ''),'installed_size':int(h['size'] or 0),
          'homepage':str(h['url'] or ''),'maintainer':str(h['packager'] or h['vendor'] or ''),'source':'native Fedora RPM database','installed':True}
    if not packages:raise RuntimeError('Empty native RPM database; refusing fabricated package catalog')
    return packages

def available_candidates():
    # Native DNF formatting, no translated package-name guesses or Ubuntu lists.
    # Cache-only: an offline desktop may expose installed metadata without pretending
    # repositories are reachable. A separate refresh is a real native DNF operation.
    query=r'%{name}|%{epoch}|%{version}|%{release}|%{arch}|%{summary}\n'
    p=native_run(['/usr/bin/dnf5','--cacheonly','--setopt=cachedir=/var/cache/libdnf5','repoquery','--available','--latest-limit=1','--queryformat',query],capture_output=True,text=True,timeout=75)
    result={}
    import rpm
    for line in p.stdout.splitlines():
        fields=line.split('|',5)
        if len(fields)!=6:continue
        name,epoch,ver,release,arch,summary=fields
        if not NAME.fullmatch(name):continue
        label=(epoch if epoch not in ['','(none)','None'] else '0',ver,release)
        if name in result and rpm.labelCompare(label,tuple(result[name]['label']))<=0:continue
        result[name]={'name':name,'label':list(label),'version':version(label),'architecture':arch,'summary':summary,
                      'description':summary,'installed_size':0,'homepage':'','maintainer':'','source':'native Fedora DNF repository metadata','installed':False}
    if not result:raise RuntimeError('DNF returned no parseable available package metadata')
    return result

def snapshot():
    installed=installed_snapshot();errors=[]
    try:available=available_candidates()
    except (subprocess.SubprocessError,OSError,RuntimeError) as e:
        available={};errors.append({'operation':'native DNF cache-only available catalog','error':str(e),'native_stderr':str(getattr(e,'stderr',''))[-4000:],'not_accepted':True})
    packages={}
    import rpm
    for name in installed.keys()|available.keys():
        current=installed.get(name);candidate=available.get(name) or current
        packages[name]={'name':name,'installed':current,'candidate':candidate,
          'is_upgradable':bool(current and rpm.labelCompare(tuple(candidate['label']),tuple(current['label']))>0)}
    return {'backend':'Fedora native RPM/DNF; original UI labels may still say APT','ubuntu_libraries_used':False,
      'packages':packages,'available_catalog_loaded':bool(available),'errors':errors}

def transaction_plan(args):
    if not args:raise ValueError('Missing package operation')
    command=None;upgrade=False;names=[];i=0
    while i<len(args):
        arg=args[i]
        if arg in ['-y','--yes','--assume-yes','--auto-remove','--allow-downgrades']:pass
        elif arg=='--only-upgrade':upgrade=True
        elif arg=='-o':
            i+=1
            if i>=len(args) or args[i]!='APT::Status-Fd=1':raise ValueError('Unsupported frontend option')
        elif arg=='--':
            names.extend(args[i+1:]);break
        elif arg.startswith('-'):raise ValueError('Unsupported frontend flag: '+arg)
        elif command is None:command=arg
        else:names.append(arg)
        i+=1
    if command in ['install','purge','remove']:
        if not names or len(names)>64 or not all(NAME.fullmatch(n) for n in names):
            raise ValueError('Only explicit native RPM package names are supported; no Debian files, URLs, options or shell strings')
        if command in ['purge','remove'] and any(n in PROTECTED or n.startswith('kernel') for n in names):raise ValueError('Protected Fedora core package')
        action='upgrade' if command=='install' and upgrade else ('install' if command=='install' else 'remove')
        return ['/usr/bin/dnf5','-y',action,'--',*names]
    if command=='update' and not names:return ['/usr/bin/dnf5','-y','makecache','--refresh']
    raise ValueError('Operation has no verified native mapping: '+command)

def transaction(args):
    plan=transaction_plan(args)
    if os.getuid()!=0:raise PermissionError('Native transaction needs normal PolicyKit authentication; no implicit privilege escalation')
    print('Fedora native DNF transaction, not APT: '+' '.join(plan),flush=True)
    # Real DNF result is authoritative. Never print success/progress completion first.
    p=subprocess.run(plan,env={**ENV,'HOME':'/root'})
    if p.returncode==0:print('pmstatus:fedora-dnf:100:Native DNF transaction completed',flush=True)
    return p.returncode

def main():
    op=sys.argv[1] if len(sys.argv)>1 else ''
    if 'ID=fedora' not in Path('/etc/os-release').read_text():raise RuntimeError('Native Fedora backend requires Fedora userland')
    if op=='initialize':
        import rpm
        installed=installed_snapshot();result={'native_rpm_database_opened':True,'installed_package_count':len(installed),'native_rpm_version':getattr(rpm,'__version__','unknown'),'backend':'Fedora RPM/DNF'}
    elif op=='snapshot':result=snapshot()
    elif op=='compare':
        import rpm
        if len(sys.argv)!=4:raise ValueError('Two native RPM versions required')
        result=rpm.labelCompare(split_version(sys.argv[2]),split_version(sys.argv[3]))
    elif op=='transaction-plan':result={'command':transaction_plan(sys.argv[2:])}
    elif op=='transaction':return transaction(sys.argv[2:])
    else:raise ValueError('Unknown native backend operation')
    print(json.dumps(result));return 0
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:print('Fedora backend error: '+str(e),file=sys.stderr);sys.exit(1)
