#!/usr/bin/env python3
"""MIT-licensed Fedora profile/rollback adapter, NOT a replacement DesertOS UI.
Run as the target user from a TTY after logging out of XFCE. Never overwrites symlinks.
"""
import argparse,hashlib,json,os,shutil,stat,subprocess,time,uuid
from pathlib import Path

SOURCE=Path('/opt/desert-compat/profile')
PROFILE_PREFIXES=tuple('.config/'+name+'/' for name in ['xfce4','gtk-3.0','xfdashboard','cortile','skippy-xd','desert-hotcorners','desert-wallpapers','desert-settings','desert-dynamic-workspaces'])

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe_destination(home,relative):
    rel=Path(relative)
    if rel.is_absolute() or '..' in rel.parts or not any(str(rel).startswith(p) for p in PROFILE_PREFIXES):raise ValueError('Unapproved profile path')
    p=home/rel
    for item in [p,*p.parents]:
        if item==home:break
        if item.is_symlink():raise ValueError('Refusing existing symlink in profile destination')
    return p

def state_dir(home):
    p=home/'.local/state/desert-original-evaluation'
    for parent in [p,*p.parents]:
        if parent==home:break
        if parent.is_symlink():raise ValueError('Refusing symlink in backup directory')
    p.mkdir(parents=True,exist_ok=True);p.chmod(0o700)
    for entry in ['active.json','transactions']:
        if (p/entry).is_symlink():raise ValueError('Refusing symlink in evaluation state')
    return p

def quiescent():
    if os.getuid()==0:raise RuntimeError('Run as your ordinary Fedora account, never root')
    for process in ['xfce4-session','xfconfd']:
        if subprocess.run(['pgrep','-u',str(os.getuid()),'-x',process],stdout=subprocess.DEVNULL).returncode==0:
            raise RuntimeError('Log out of XFCE first; apply/rollback from a TTY so xfconfd cannot overwrite your changes')

def apply(home,source=SOURCE):
    home=Path(home).resolve();source=Path(source);state=state_dir(home)
    active=state/'active.json'
    if active.exists():raise RuntimeError('An evaluation profile is already active; rollback before reapplying')
    originals=[]
    for src in sorted(source.rglob('*')):
        if src.is_symlink():raise ValueError('Unexpected source symlink')
        if src.is_file():
            rel=src.relative_to(source).as_posix();dst=safe_destination(home,rel)
            if dst.exists() and not dst.is_file():raise ValueError('Profile target is not a regular file')
            originals.append((src,rel,dst))
    if not originals:raise RuntimeError('No original profile files found')
    tx=state/'transactions'/(str(time.time_ns())+'-'+uuid.uuid4().hex[:8]);tx.mkdir(parents=True,mode=0o700)
    records=[]
    # Snapshot every destination before making the first profile change.
    for src,rel,dst in originals:
        row={'path':rel,'existed':dst.exists(),'source_sha256':digest(src)}
        if dst.exists():
            name=hashlib.sha256(rel.encode()).hexdigest();backup=tx/name
            shutil.copyfile(dst,backup);backup.chmod(0o600)
            row.update(backup=name,original_sha256=digest(dst),original_mode=stat.S_IMODE(dst.stat().st_mode))
        records.append(row)
    (tx/'manifest.json').write_text(json.dumps({'complete':False,'files':records},indent=2));(tx/'manifest.json').chmod(0o600)
    try:
        for (src,rel,dst),row in zip(originals,records):
            data=src.read_bytes()
            if src.suffix in {'.xml','.rc','.desktop','.css','.ini'}:data=data.replace(b'/home/compat',str(home).encode()).replace(b'/home/desert',str(home).encode())
            dst.parent.mkdir(parents=True,exist_ok=True);temp=dst.with_name(dst.name+'.desert-new-'+uuid.uuid4().hex)
            temp.write_bytes(data);temp.chmod(0o600);os.replace(temp,dst);row['applied_sha256']=digest(dst)
        manifest={'complete':True,'files':records}
        (tx/'manifest.json').write_text(json.dumps(manifest,indent=2))
        active.write_text(json.dumps({'transaction':tx.name},indent=2));active.chmod(0o600)
    except Exception:
        for row in records:
            dst=safe_destination(home,row['path'])
            if row['existed']:
                shutil.copyfile(tx/row['backup'],dst);dst.chmod(row['original_mode'])
            elif dst.is_file():dst.unlink()
        raise
    return {'applied_files':len(records),'backup_transaction':tx.name,'original_ui_replaced':False,'component_autostarts_enabled':False}

def rollback(home,force=False):
    home=Path(home).resolve();state=state_dir(home);active=state/'active.json'
    if not active.exists():raise RuntimeError('No active evaluation profile')
    name=json.loads(active.read_text())['transaction']
    if Path(name).name!=name:raise ValueError('Invalid transaction name')
    tx=state/'transactions'/name
    if tx.is_symlink() or (tx/'manifest.json').is_symlink():raise ValueError('Refusing symlink in transaction')
    manifest=json.loads((tx/'manifest.json').read_text())
    for row in manifest['files']:
        dst=safe_destination(home,row['path'])
        if dst.exists() and not dst.is_file():raise ValueError('Rollback target is not a regular file')
        if row['existed']:
            backup=row['backup']
            if len(backup)!=64 or any(c not in '0123456789abcdef' for c in backup) or (tx/backup).is_symlink():raise ValueError('Invalid backup path')
        if not force and (not dst.is_file() or digest(dst)!=row['applied_sha256']):raise RuntimeError('Profile changed since apply; preserve your edits or use --force explicitly')
        if row['existed'] and digest(tx/row['backup'])!=row['original_sha256']:raise RuntimeError('Backup hash mismatch; refusing restoration')
    for row in manifest['files']:
        dst=safe_destination(home,row['path'])
        if row['existed']:
            shutil.copyfile(tx/row['backup'],dst);dst.chmod(row['original_mode'])
        elif dst.exists():dst.unlink()
    active.unlink()
    return {'restored_files':sum(r['existed'] for r in manifest['files']),'removed_new_profile_files':sum(not r['existed'] for r in manifest['files']),'backup_retained':True}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['apply','rollback','status']);p.add_argument('--yes',action='store_true');p.add_argument('--force',action='store_true');args=p.parse_args()
    home=Path.home()
    if args.action=='status':
        active=home/'.local/state/desert-original-evaluation/active.json';print(json.dumps({'active':active.exists()}));return
    if not args.yes:p.error('Use --yes only after reviewing the evaluation warning and logging out of XFCE')
    quiescent()
    print(json.dumps(apply(home) if args.action=='apply' else rollback(home,args.force),indent=2))

if __name__=='__main__':main()
