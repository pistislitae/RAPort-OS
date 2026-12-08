"""Legacy frontend initialization and version API delegated to native Fedora RPM/DNF."""
from fedora_bridge import query,version_compare
_native_initialization=None

def init_system():
    global _native_initialization
    report=query('initialize')
    if report.get('native_rpm_database_opened') is not True or report.get('installed_package_count',0)<=0:
        raise RuntimeError('Native RPM system initialization failed; not an APT success stub')
    _native_initialization=report
    return True
