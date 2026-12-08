"""Test the ORIGINAL helper's observed one-shot native action, not fictitious daemon uptime.
Automatic geolocation/day-night/scheduling/greeter remain separate unaccepted behaviors.
"""
import hashlib,json,os,signal,subprocess
from pathlib import Path
from native_extra_apps import retained_theme
from remaining_acceptance import SETUP
REQUIRED=frozenset(['original_theme_helper_uses_real_native_ephem','original_one_shot_changes_all_native_theme_channels','original_one_shot_changes_all_native_gsettings','original_helper_elf_preserved','theme_test_restores_preexisting_user_values'])

def assess_theme_actions(result):
    checks=result.get('native_theme_action_checks',{});setup=result.get('tests',{})
    ok=result.get('status')=='native-theme-action-tests-recorded' and SETUP<=set(setup) and all(c.get('passed') is True for c in setup.values())
    return {'all_native_theme_action_scoped_checks_passed':ok and REQUIRED<=set(checks) and all(v.get('passed') is True for v in checks.values()),
            'native_theme_action_limits':['Actual original one-shot theme changes and preservation/restoration only, not geolocation accuracy, day/night decision, scheduler or privileged LightDM/Plymouth actions','Previous keep-alive gate47983109689 stays failed; diagnostic showed it tested the wrong process-lifetime model. New independent counterfactual action checks are mandatory.']}

def run_theme_actions(probe):
    checks={};probe.result['native_theme_action_checks']=checks
    probe.result['retained_gtk_selector_checks']=retained_theme(probe)
    def check(name,value,**detail):checks[name]={'passed':bool(value),'execution':'current','detail':detail}
    channels=[('xsettings','/Net/ThemeName'),('xsettings','/Net/IconThemeName'),('xfwm4','/general/theme')]
    gkeys=['color-scheme','gtk-theme','icon-theme']
    def read_x():return {c+':'+k:probe.run(['xfconf-query','-c',c,'-p',k]).stdout.strip() for c,k in channels}
    def read_g():return {k:probe.run(['gsettings','get','org.gnome.desktop.interface',k]).stdout.strip().strip("'") for k in gkeys}
    def set_x(values):
        return all([probe.run(['xfconf-query','-c',c,'-p',k,'-s',values[c+':'+k]]).returncode==0 for c,k in channels])
    def set_g(values):
        return all([probe.run(['gsettings','set','org.gnome.desktop.interface',k,values[k]]).returncode==0 for k in gkeys])
    before_x,before_g=read_x(),read_g();helper=Path('/usr/libexec/desert-original-binaries/desert-theme-daemon')
    meta=json.loads(Path('/opt/desert-compat/helper-manifest.json').read_text());expected=next(x['sha256'] for x in meta if x['name']=='desert-theme-daemon')
    env={**os.environ,'DESERT_SETTINGS_DIAGNOSTICS':'1'}
    def invoke(name):
        p=probe.spawn(['/usr/local/bin/desert-theme-daemon'],name,env=env)
        try:p.wait(timeout=20)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
            return None
        return p.returncode
    try:
        first=invoke('theme-action-discover');chosen_x,chosen_g=read_x(),read_g();chosen=chosen_x['xsettings:/Net/ThemeName']
        if first!=0 or chosen not in ['DESERT','DESERT-Dark']:raise RuntimeError('Original helper did not complete a recognizable native theme action')
        opposite='DESERT' if chosen=='DESERT-Dark' else 'DESERT-Dark'
        fixture_x={k:opposite for k in chosen_x};fixture_g={k:('prefer-light' if opposite=='DESERT' else 'prefer-dark') if k=='color-scheme' else opposite for k in gkeys}
        initialized=set_x(fixture_x) and set_g(fixture_g) and read_x()==fixture_x and read_g()==fixture_g
        exit_code=invoke('theme-action-counterfactual');after_x,after_g=read_x(),read_g()
        check('original_one_shot_changes_all_native_theme_channels',initialized and exit_code==0 and all(after_x[k]==chosen_x[k] and after_x[k]!=fixture_x[k] for k in fixture_x),before=fixture_x,observed=after_x,initial_helper_selection=chosen_x,exit_code=exit_code)
        check('original_one_shot_changes_all_native_gsettings',initialized and exit_code==0 and all(after_g[k]==chosen_g[k] and after_g[k]!=fixture_g[k] for k in fixture_g),before=fixture_g,observed=after_g,initial_helper_selection=chosen_g)
        log=(probe.out/'theme-action-counterfactual.log').read_text()
        check('original_theme_helper_uses_real_native_ephem',"/opt/desert-native-python-abi-probe/lib/python3.14/site-packages/ephem/_libastro" in log and exit_code==0,native_ephem_extension_loaded=True if 'ephem/_libastro' in log else False)
        check('original_helper_elf_preserved',hashlib.sha256(helper.read_bytes()).hexdigest()==expected,expected_sha256=expected)
        probe.result['native_theme_action_scope']={'selection_reference':'Observed original helper output, not an independently verified solar/location policy','fake_location_or_time_injected':False,'long_running_daemon_required':False,'original_software_not_retested':True}
    finally:
        restore_x=set_x(before_x);restore_g=set_g(before_g);restored=restore_x and restore_g
        check('theme_test_restores_preexisting_user_values',restored and read_x()==before_x and read_g()==before_g,before_x=before_x,after_restore_x=read_x(),before_g=before_g,after_restore_g=read_g())
