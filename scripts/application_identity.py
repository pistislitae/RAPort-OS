#!/usr/bin/env python3
"""Automatic XDG application/icon identity; dry-run by default, explicit reversible apply.
No hard-coded application-to-icon table, Exec execution, generic icon substitution,
root writes, theme/panel replacement or manual class-to-launcher association.
"""
import argparse,base64,configparser,hashlib,json,os,shlex,shutil,stat,tempfile
from pathlib import Path

GENERIC={'application-x-executable','application-default-icon','unknown','image-missing'}

def desktop(path):
    c=configparser.ConfigParser(interpolation=None,strict=False);c.optionxform=str
    try:c.read(path,encoding='utf-8');return c if c.get('Desktop Entry','Type',fallback='')=='Application' else None
    except (OSError,configparser.Error,UnicodeError):return None

def command_identity(value):
    try:words=shlex.split(value)
    except ValueError:return ''
    if words and Path(words[0]).name=='env':
        words=words[1:]
        while words and '=' in words[0] and not words[0].startswith('/'):words.pop(0)
        if words and words[0].startswith('-'):return ''
    if not words or words[0].startswith(('%','-')):return ''
    # Script/interpreter ambiguity is NOT solved by assigning one arbitrary launcher.
    if Path(words[0]).name in {'sh','bash','python','python3','flatpak','snap','exo-open','gio'}:return ''
    return Path(words[0]).name

def catalog(roots):
    result={};masked=set()
    for root in roots:
        root=Path(root)
        if not root.is_dir():continue
        for p in sorted(root.rglob('*.desktop')):
            ident=p.relative_to(root).as_posix().replace('/','-')
            if ident in result or ident in masked:continue
            c=desktop(p)
            if c is None:continue
            e=c['Desktop Entry']
            if e.get('Hidden','false').lower()=='true':masked.add(ident);continue
            result[ident]={'id':ident,'path':str(p),'config':c,'exec':command_identity(e.get('Exec','')),'startup_wm_class':e.get('StartupWMClass',''),'icon':e.get('Icon','')}
    return result

def icon_index(roots):
    result={}
    def rank(value):
        f=Path(value);sizes=[int(x) for x in __import__('re').findall(r'(\d+)x\d+',str(f))]
        return (f.suffix.lower()=='.svg',max(sizes,default=0))
    for root in roots:
        root=Path(root);local={}
        if not root.is_dir():continue
        for p in sorted(root.rglob('*')):
            if p.suffix.lower() in {'.png','.svg','.xpm'} and p.is_file():
                old=local.get(p.stem)
                if old is None or rank(p)>rank(old):local[p.stem]=str(p)
        # Active/user theme precedes inherited/system theme even if parent has SVG.
        for key,value in local.items():result.setdefault(key,value)
    return result

def theme_chain(theme,roots):
    pending=[theme];seen=[]
    while pending:
        name=pending.pop(0)
        if name in seen:continue
        if Path(name).name!=name or name in {'.','..'}:raise ValueError('Unsafe inherited theme')
        seen.append(name)
        if len(seen)>32:raise ValueError('Theme inheritance budget exceeded')
        index=next((Path(r)/name/'index.theme' for r in roots if (Path(r)/name/'index.theme').is_file()),None)
        if index:
            c=configparser.ConfigParser(interpolation=None,strict=False);c.read(index,encoding='utf-8')
            pending.extend(x.strip() for x in c.get('Icon Theme','Inherits',fallback='').split(',') if x.strip())
    if 'hicolor' not in seen:seen.append('hicolor')
    return seen

def choose_icon(entry,custom,native):
    value=entry['icon'];ident=entry['id'][:-8]
    # Respect a valid explicit file chosen by the app/user, not a generic default.
    if value.startswith('/') and Path(value).is_file():return value,'declared-valid-file'
    for name in [value,ident,entry.get('exec',''),entry.get('startup_wm_class',''),*entry.get('identity_aliases',[])]:
        if name and name not in GENERIC and name in custom:return custom[name],'custom-theme-exact-application-identity'
    if value not in GENERIC and value in native:return value,'native-application-icon'
    return None,'unresolved-no-generic-substitution'

def resolve_pin(pin,entries):
    ident=pin if pin.endswith('.desktop') else pin+'.desktop'
    if ident in entries:
        # A compatibility symlink is not a second application identity.
        path=Path(entries[ident]['path']);resolved=path.resolve()
        same=[k for k,v in entries.items() if Path(v['path'])==resolved]
        return same[0] if len(same)==1 else ident
    token=pin.removesuffix('.desktop');wanted=shutil.which(token)
    matches=[]
    for key,row in entries.items():
        found=shutil.which(row['exec']) if row['exec'] else None
        if row['exec']==token or (wanted and found and Path(wanted).resolve()==Path(found).resolve()):matches.append(key)
    # No fuzzy names, arbitrary first match or hard-coded fallback selection.
    return matches[0] if len(matches)==1 else None

def make_plan(home,roots=None,icon_roots=None,theme=None):
    home=Path(home)
    if roots is None:
        data=os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share').split(':')
        roots=[Path(os.environ.get('XDG_DATA_HOME',str(home/'.local/share')))/'applications',*[Path(x)/'applications' for x in data if x and Path(x).is_absolute()]]
    if theme is None:
        theme='RAPort-Dark'
        profile=home/'.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml'
        if profile.is_file():
            import xml.etree.ElementTree as E
            node=E.parse(profile).getroot().find("./property[@name='Net']/property[@name='IconThemeName']")
            if node is not None:theme=node.get('value',theme)
    if Path(theme).name!=theme or theme in {'.','..'}:raise ValueError('Unsafe icon theme')
    icon_roots=icon_roots or [home/'.local/share/icons',home/'.icons',Path('/usr/local/share/icons'),Path('/usr/share/icons')]
    chain=theme_chain(theme,icon_roots)
    custom_names=[name for name in chain if name not in {'hicolor','Adwaita','gnome','default'}]
    custom=icon_index([Path(root)/name for name in custom_names for root in icon_roots])
    native=icon_index([Path(root)/name for name in chain for root in icon_roots]+[Path('/usr/share/pixmaps')])
    entries=catalog(roots);apps=[];changes={};aliases={}
    for ident,row in entries.items():aliases.setdefault(str(Path(row['path']).resolve()),[]).append(ident.removesuffix('.desktop'))
    for row in entries.values():row['identity_aliases']=aliases[str(Path(row['path']).resolve())]
    for ident,row in entries.items():
        icon,origin=choose_icon(row,custom,native)
        # Emit themed icon stems (never absolute theme paths with '/') so both Docklike
        # and App Grid (gtk_image_new_from_icon_name) resolve icons through GtkIconTheme.
        themed_icon=Path(icon).stem if (icon and origin=='custom-theme-exact-application-identity') else (Path(icon).stem if (icon and origin=='declared-valid-file' and Path(icon).stem in native and Path(native[Path(icon).stem]).resolve()==Path(icon).resolve()) else icon)
        apps.append({'desktop_id':ident,'source':row['path'],'exec_identity':row['exec'],'StartupWMClass':row['startup_wm_class'],'declared_icon':row['icon'],'selected_icon':themed_icon,'resolved_icon_path':icon,'icon_source':origin})
        if themed_icon and themed_icon!=row['icon']:
            c=row['config'];c['Desktop Entry']['Icon']=themed_icon
            import io
            buf=io.StringIO();c.write(buf,space_around_delimiters=False)
            changes['.local/share/applications/'+ident]=buf.getvalue()
    pins=[]
    for rc in sorted((home/'.config/xfce4/panel').glob('docklike-*.rc')):
        c=configparser.ConfigParser(interpolation=None);c.optionxform=str;c.read(rc)
        if not c.has_section('user') or not c.has_option('user','pinned'):continue
        before=[x for x in c.get('user','pinned').split(';') if x];after=[]
        for pin in before:
            resolved=resolve_pin(pin,entries);pins.append({'pin':pin,'desktop_id':resolved,'resolved':resolved is not None})
            after.append(resolved.removesuffix('.desktop') if resolved else pin)
        if before!=after:
            import io
            c.set('user','pinned',';'.join(after)+';');buf=io.StringIO();c.write(buf,space_around_delimiters=False);changes[rc.relative_to(home).as_posix()]=buf.getvalue()
    return {'schema':1,'theme_inheritance':chain,'theme':theme,'applications':apps,'pins':pins,'changes':changes,'all_pins_resolved':bool(pins) and all(x['resolved'] for x in pins),'generic_default_invented':False,'manual_per_app_mapping':False,'all_live_window_groups_or_icons_accepted':False,'full_parity':False}

def safe(home,rel):
    p=Path(rel)
    allowed=(p.parts[:3]==('.local','share','applications') and len(p.parts)==4 and p.suffix=='.desktop') or (p.parts[:3]==('.config','xfce4','panel') and len(p.parts)==4 and p.name.startswith('docklike-') and p.suffix=='.rc')
    if p.is_absolute() or '..' in p.parts or not allowed:raise ValueError('Unapproved identity path')
    dest=home/p
    for x in [dest,*dest.parents]:
        if x==home:break
        if x.is_symlink():raise ValueError('Refusing destination symlink')
    return dest

def state_path(home):
    p=home/'.local/state/desert-application-identity'
    for q in [p,*p.parents]:
        if q==home:break
        if q.is_symlink():raise ValueError('Refusing state symlink')
    return p

def apply(home,plan):
    home=Path(home);state=state_path(home)
    if state.exists():raise RuntimeError('Identity transaction already exists; rollback before reapplying')
    records=[]
    for rel,text in plan['changes'].items():
        dst=safe(home,rel)
        if dst.exists() and not dst.is_file():raise ValueError('Nonregular identity destination')
        records.append({'path':rel,'before':base64.b64encode(dst.read_bytes()).decode() if dst.exists() else None,'mode':stat.S_IMODE(dst.stat().st_mode) if dst.exists() else None,'applied_sha256':hashlib.sha256(text.encode()).hexdigest()})
    state.mkdir(parents=True,mode=0o700);manifest=state/'transaction.json';manifest.write_text(json.dumps({'complete':False,'records':records},indent=2));manifest.chmod(0o600)
    try:
        for row in records:
            dst=safe(home,row['path']);dst.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w',dir=dst.parent,prefix='.identity-',delete=False) as f:f.write(plan['changes'][row['path']]);temp=Path(f.name)
            temp.chmod(row['mode'] or 0o600);os.replace(temp,dst)
        manifest.write_text(json.dumps({'complete':True,'records':records},indent=2))
    except Exception:
        rollback(home,force=True);raise
    return {'changed_files':len(records),'per_user_only':True,'transaction':str(manifest),'full_parity':False}

def rollback(home,force=False):
    home=Path(home);state=state_path(home);manifest=state/'transaction.json'
    if manifest.is_symlink():raise ValueError('Refusing transaction symlink')
    rows=json.loads(manifest.read_text())['records']
    for r in rows:
        dst=safe(home,r['path'])
        if not force and (not dst.is_file() or hashlib.sha256(dst.read_bytes()).hexdigest()!=r['applied_sha256']):raise RuntimeError('Identity file edited; refusing to erase user changes')
    for r in rows:
        dst=safe(home,r['path'])
        if r['before'] is None:
            if dst.exists():dst.unlink()
        else:dst.write_bytes(base64.b64decode(r['before']));dst.chmod(r['mode'])
    manifest.unlink();state.rmdir();return {'restored_files':len(rows)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--force',action='store_true');p.add_argument('--output');a=p.parse_args()
    if os.getuid()==0:raise SystemExit('Run as your ordinary desktop user, not root')
    home=Path.home()
    if a.apply and a.rollback:raise SystemExit('Choose only one action')
    if a.rollback:r=rollback(home,a.force)
    else:
        r=make_plan(home)
        if a.apply:r['apply_result']=apply(home,r)
    text=json.dumps(r,indent=2)
    if a.output:Path(a.output).write_text(text)
    else:print(text)
if __name__=='__main__':main()
