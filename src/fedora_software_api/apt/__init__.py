"""Original frontend API translated to REAL native RPM/DNF state. No libapt runtime.
Only interfaces observed in the original executable are exposed; unsupported mutations
fail explicitly rather than acting like successful APT operations.
"""
from fedora_bridge import query

class Version:
    def __init__(self,row):
        self.version=row['version'];self.summary=row['summary'];self.description=row['description']
        self.installed_size=row['installed_size'];self.size=self.installed_size
        self.architecture=row['architecture'];self.homepage=row['homepage']
        self.record={'Maintainer':row['maintainer'],'Description':self.description,'Package':row['name'],'Version':self.version}
        self.native_source=row['source']

class Package:
    def __init__(self,row):
        self.name=row['name'];self.fullname=self.name
        self.installed=Version(row['installed']) if row['installed'] else None
        self.candidate=Version(row['candidate']) if row['candidate'] else None
        self.is_installed=self.installed is not None;self.is_upgradable=row['is_upgradable']
        self.versions=[self.candidate] if self.candidate else []

class Cache:
    def __init__(self,*args,**kw):self.open()
    def open(self,*args,**kw):
        result=query('snapshot')
        if result.get('ubuntu_libraries_used') is not False:raise RuntimeError('Native package provenance missing')
        self.native_backend_report={k:v for k,v in result.items() if k!='packages'}
        self._packages={name:Package(row) for name,row in result['packages'].items()}
        if __import__('os').environ.get('DESERT_NATIVE_RPM_BADGES')=='1':
            from native_badge_adapter import activate
            activate(result)
    def __iter__(self):return iter(self._packages.values())
    def __len__(self):return len(self._packages)
    def __contains__(self,name):return name in self._packages
    def __getitem__(self,name):return self._packages[name]
    def keys(self):return self._packages.keys()
    def get(self,name,default=None):return self._packages.get(name,default)
    def close(self):self._packages.clear()
    def update(self,*args,**kw):raise RuntimeError('Use original Software refresh through the authenticated native DNF transaction helper; no fake apt update')
    def commit(self,*args,**kw):raise RuntimeError('No implicit APT commit; native DNF authentication and transaction required')
