#!/usr/bin/env python3
"""Disposable Actions-only REAL DNF transactions on a tiny isolated local RPM fixture.
This proves backend transactions, not original Software UI/PolicyKit end-to-end.
"""
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
BACKEND='/usr/libexec/desert-fedora-package-backend';TX='/usr/libexec/desert-fedora-package-transaction'
NAME='desert-native-dnf-transaction-fixture'

def main():
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.getuid()!=0 or 'ID=fedora' not in Path('/etc/os-release').read_text():raise RuntimeError('Disposable root Fedora Actions test only')
    report={'real_native_DNF':True,'synthetic_RPM_fixture_only':True,'original_UI_PolicyKit_transaction_accepted':False,'checks':{}}
    logs=[]
    def run(args,check=True):
        p=subprocess.run(args,capture_output=True,text=True,env={k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','LD_'))});logs.append({'argv':args,'returncode':p.returncode,'stdout':p.stdout[-18000:],'stderr':p.stderr[-6000:]})
        if check and p.returncode:raise RuntimeError('Native command failed: '+repr(args)+'\n'+p.stderr[-2000:])
        return p
    def check(name,passed):
        report['checks'][name]=bool(passed)
        if not passed:raise RuntimeError('Real transaction check failed: '+name)
    repo_file=Path('/etc/yum.repos.d/desert-native-dnf-fixture.repo')
    if repo_file.exists():raise RuntimeError('Refusing preexisting fixture repo')
    before=set(run(['rpm','-qa']).stdout.splitlines())
    scratch=Path(tempfile.mkdtemp(prefix='desert-native-dnf-'));repo=scratch/'repo';repo.mkdir();top=scratch/'rpmbuild'
    for name in ['BUILD','BUILDROOT','SPECS','SOURCES','RPMS','SRPMS']:(top/name).mkdir(parents=True,exist_ok=True)
    def build(version):
        spec=f'''Name: {NAME}
Version: {version}
Release: 1
Summary: Disposable native DNF backend transaction test fixture
License: MIT
BuildArch: noarch
AutoReqProv: no
%global debug_package %{{nil}}
%description
Synthetic fixture only; not original software app/catalog parity evidence.
%install
mkdir -p %{{buildroot}}/usr/share/desert-native-dnf-fixture
printf '{version}\\n' > %{{buildroot}}/usr/share/desert-native-dnf-fixture/version
%files
/usr/share/desert-native-dnf-fixture/version
'''
        f=top/'SPECS/fixture.spec';f.write_text(spec);run(['rpmbuild','--define','_topdir '+str(top),'-bb',str(f)])
        rpm=next((top/'RPMS').rglob('*-'+version+'-1.noarch.rpm'));shutil.copy2(rpm,repo/rpm.name);run(['createrepo_c','--update',str(repo)])
    fixture=Path('/usr/share/desert-native-dnf-fixture/version')
    try:
        build('1.0');repo_file.write_text('[desert-native-dnf-fixture]\nname=Disposable native backend test\nbaseurl=file://'+str(repo)+'\nenabled=1\ngpgcheck=0\nmetadata_expire=0\n')
        run([TX,'install',NAME]);check('native_dnf_installs_actual_rpm',fixture.is_file() and fixture.read_text().strip()=='1.0' and run(['rpm','-q',NAME],False).returncode==0)
        snapshot=json.loads(run([BACKEND,'snapshot']).stdout);row=snapshot['packages'][NAME]
        check('native_rpm_query_returns_installed_fixture',row['installed']['version']=='1.0-1' and row['installed']['source']=='native Fedora RPM database')
        build('2.0');run([TX,'update']);run([TX,'install','--only-upgrade',NAME])
        check('native_dnf_updates_actual_rpm',fixture.is_file() and fixture.read_text().strip()=='2.0')
        run([TX,'purge','--auto-remove',NAME]);check('native_dnf_removes_actual_rpm',not fixture.exists() and run(['rpm','-q',NAME],False).returncode!=0)
        compare=json.loads(run([BACKEND,'compare','2:1.0-1','1:99-99']).stdout);check('native_rpm_epoch_version_comparison',compare>0)
        check('unrelated_native_packages_preserved',before==set(run(['rpm','-qa']).stdout.splitlines()))
    except Exception as e:report['error']=str(e)
    finally:
        if run(['rpm','-q',NAME],False).returncode==0:run(['/usr/bin/dnf5','-y','remove','--',NAME],False)
        repo_file.unlink(missing_ok=True);shutil.rmtree(scratch)
        expected={'native_dnf_installs_actual_rpm','native_rpm_query_returns_installed_fixture','native_dnf_updates_actual_rpm','native_dnf_removes_actual_rpm','native_rpm_epoch_version_comparison','unrelated_native_packages_preserved'}
        report['all_native_transaction_checks_passed']=set(report['checks'])==expected and all(report['checks'].values())
        out=Path('/opt/desert-packages');(out/'native-backend-transaction-status.json').write_text(json.dumps(report,indent=2));(out/'native-backend-transaction-log.json').write_text(json.dumps(logs,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
