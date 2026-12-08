"""Exercise original remaining components with real native windows and input, no replacement UI."""
from pathlib import Path
import hashlib,json,os,re,signal,time,tomllib

def rectangles(probe,ids):
    wanted={int(x,16) for x in ids};result={}
    for line in probe.run(['wmctrl','-lG']).stdout.splitlines():
        cols=line.split(None,7)
        if len(cols)>=7 and int(cols[0],16) in wanted:
            result[cols[0]]=list(map(int,cols[2:6]))
    return result

def tiled(rects):
    if len(rects)!=2:return False
    (x,y,w,h),(a,b,c,d)=rects.values()
    overlap=max(0,min(x+w,a+c)-max(x,a))*max(0,min(y+h,b+d)-max(y,b))
    return min(w,c)>200 and min(h,d)>200 and overlap<100 and w*h+c*d>900000

def original_key(probe,keys,name):
    value=keys.get(name,'')
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_+-]{1,80}',value):return False
    parts=value.split('-')
    mapping={'Control':'ctrl','Shift':'shift','Alt':'alt','Super':'Super_L','Mod4':'Super_L'}
    probe.key('+'.join(mapping.get(x,x) for x in parts));return True

RETAINED_RECEIPT_SHA256='57517deb1513c258eb8559cd3212894f8771e8df564260d120b26aa4bf99e085'
def load_retained_remaining(probe):
    raw=Path(__file__).with_name('remaining-retained-baseline.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RETAINED_RECEIPT_SHA256:raise RuntimeError('Retained remaining evidence changed')
    b=json.loads(raw);helpers=json.loads(Path('/opt/desert-compat/helper-manifest.json').read_text())
    if {r['name']:r['sha256'] for r in helpers}!=b['helper_hashes']:raise RuntimeError('Original helpers changed; cannot carry prior corner results')
    probe.result['retained_remaining_evidence']={'run_id':b['run_id'],'report_sha256':b['report_sha256'],'receipt_sha256':RETAINED_RECEIPT_SHA256,'not_a_fresh_rerun':True}
    return {k:{'passed':True,'execution':'retained-not-retested','evidence_run_id':b['run_id']} for k in b['passed_remaining_checks']}

def run_remaining(probe,failed_only=False):
    tests=load_retained_remaining(probe) if failed_only else {};probe.result['remaining_feature_tests']=tests
    def check(name,passed,**details):tests[name]={'passed':bool(passed),'execution':'current','details':details}
    # The fixture is Fedora applications, not fake panel screenshots or rewritten geometry.
    help_text=probe.run(['mousepad','--help']).stdout
    processes=[]
    for index in range(2):
        file=Path.home()/('original-tiling-fixture-'+str(index)+'.txt');file.write_text('Native Fedora window fixture '+str(index)+'\n')
        args=['mousepad']+(['--disable-server'] if '--disable-server' in help_text else ['--new-window'])+[str(file)]
        processes.append(probe.spawn(args,'remaining-mousepad-'+str(index)))
    time.sleep(3)
    ids=[line.split()[0] for line in probe.run(['wmctrl','-lx']).stdout.splitlines() if 'mousepad' in line.lower()]
    probe.result['tiling_fixture_processes']=[{'pid':p.pid,'exit_code_before_tiler':p.poll()} for p in processes]
    def diagnostic(stage):
        data=probe.run(['wmctrl','-lxG']).stdout+'\n'+probe.run(['xprop','-root','_NET_CLIENT_LIST','_NET_ACTIVE_WINDOW','_NET_CURRENT_DESKTOP']).stdout
        (probe.out/('tiling-windows-'+stage+'.txt')).write_text(data)
    diagnostic('before')
    for i,ident in enumerate(ids):
        probe.run(['wmctrl','-ir',ident,'-b','remove,maximized_vert,maximized_horz'])
        probe.run(['wmctrl','-ir',ident,'-e',f'0,{300+i*120},{200+i*100},600,500'])
    time.sleep(1);before=rectangles(probe,ids)
    proc=probe.spawn(['/usr/local/bin/cortile'],'original-cortile');time.sleep(4)
    config=Path.home()/'.config/cortile/config.toml'
    diagnostic('after-cortile-start')
    cfg=tomllib.loads(config.read_text()) if config.is_file() else {}
    if config.is_file():(probe.out/'original-cortile-generated-config.toml').write_bytes(config.read_bytes())
    keys=cfg.get('keys',{})
    check('original_cortile_stays_alive',proc.poll() is None and bool(cfg),pid=proc.pid,exit_code=proc.poll(),generated_config_present=config.is_file())
    enabled=original_key(probe,keys,'enable');left_key=original_key(probe,keys,'layout_vertical_left');time.sleep(3)
    diagnostic('left');left=rectangles(probe,ids)
    check('original_cortile_tiles_two_native_windows',len(ids)==2 and proc.poll() is None and tiled(left),fixture_window_ids=ids,before=before,after=left,enable_key_sent=enabled,left_layout_key_sent=left_key)
    right_key=original_key(probe,keys,'layout_vertical_right');time.sleep(2);diagnostic('right');right=rectangles(probe,ids)
    changed=left.keys()==right.keys() and any(abs(left[k][0]-right[k][0])>100 for k in left)
    check('original_cortile_layout_keys_change_actual_geometry',right_key and tiled(right) and changed,left=left,right=right)
    if tiled(right):probe.shot('14-original-cortile','Original unchanged cortile tiling two real Fedora windows after original layout key')
    restored_key=original_key(probe,keys,'restore');time.sleep(2);diagnostic('restored');restored=rectangles(probe,ids)
    restore_ok=len(before)==2 and before.keys()==restored.keys() and all(abs(a-b)<20 for k in before for a,b in zip(before[k],restored[k]))
    check('original_cortile_restore_key_restores_geometry',restored_key and restore_ok,before=before,restored=restored)
    log=Path('/tmp/cortile.log')
    if log.is_file():(probe.out/'original-cortile-detail.log').write_bytes(log.read_bytes())
    probe.result['tiling_fixture_processes_after']=[{'pid':p.pid,'exit_code':p.poll()} for p in processes]
    if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
    for ident in ids:probe.run(['wmctrl','-ic',ident])
    if failed_only:
        (probe.out/'remaining-original-features.json').write_text(json.dumps(tests,indent=2));return
    # Separate actual original daemon's bottom-left action from Cortile's own corner support.
    def overview_ids():return sorted(line.split()[0] for line in probe.run(['wmctrl','-lx']).stdout.splitlines() if 'xfdashboard' in line.lower())
    probe.run(['xdotool','mousemove','960','540']);time.sleep(.4)
    initial=overview_ids();probe.run(['xdotool','mousemove','0','1079']);time.sleep(2);baseline=overview_ids()
    no_popup=baseline==initial and not baseline
    check('bottom_left_no_daemon_baseline_has_no_overview',no_popup,before=initial,after=baseline)
    probe.run(['xdotool','mousemove','960','540']);time.sleep(.4)
    daemon=probe.spawn(['/usr/local/bin/desert-corners','--daemon'],'remaining-original-corners');time.sleep(2)
    probe.run(['xdotool','mousemove','0','1079']);time.sleep(3);actual=overview_ids()
    passed=no_popup and bool(actual) and daemon.poll() is None
    check('original_bottom_left_corner_opens_xfdashboard',passed,window_ids=actual,daemon_exit_code=daemon.poll(),original_action='xfdashboard')
    if passed:probe.shot('15-original-bottom-left-overview','Original bottom-left corner daemon opens native Fedora xfdashboard; complete visual-theme parity not asserted')
    probe.key('Escape')
    if daemon.poll() is None:os.killpg(daemon.pid,signal.SIGTERM)
    (probe.out/'remaining-original-features.json').write_text(json.dumps(tests,indent=2))
