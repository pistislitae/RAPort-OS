#!/usr/bin/env python3
"""Probe Fedora SONAME providers using static metadata from the ISO review."""
import argparse
import json
from pathlib import Path
import subprocess


def query(arguments):
    # Explicit newlines are required because DNF5 does not append them to custom formats.
    command = ['dnf', '-q', 'repoquery', '--available', '--qf', '%{name}-%{version}-%{release}.%{arch}' + chr(10), *arguments]
    try:
        r = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
        return {'query_ok': r.returncode == 0, 'packages': sorted(set(r.stdout.strip().splitlines())) if r.returncode == 0 else []}
    except subprocess.TimeoutExpired:
        return {'query_ok': False, 'packages': [], 'error': 'query timeout'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('report', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    release = Path('/etc/os-release').read_text()
    if 'ID=fedora\n' not in release or 'VERSION_ID=45\n' not in release:
        raise RuntimeError('Probe requires Fedora 45')
    source = json.loads(args.report.read_text())
    sonames = sorted({library for elf in source['elf_components'] for library in elf['needed']})
    providers = {}
    for name in sonames:
        providers[name] = query(['--whatprovides', name + '()(64bit)'])
        print('Probed SONAME', name, 'available:', bool(providers[name]['packages']), flush=True)
    packages = query(['*appmenu*', '*dbusmenu*', '*weather*', '*picom*', '*docklike*', '*xfdashboard*', '*cortile*'])
    components = []
    for elf in source['elf_components']:
        missing = [name for name in elf['needed'] if providers[name]['query_ok'] and not providers[name]['packages']]
        unknown = [name for name in elf['needed'] if not providers[name]['query_ok']]
        components.append({'path': elf['path'], 'required_sonames': elf['needed'],
                           'missing_sonames': missing, 'unknown_sonames': unknown,
                           'has_dynamic_dependency_metadata': bool(elf['needed']),
                           'elf_symbol_versions': elf['required_symbol_versions']})
    report = {'environment': 'Fedora 45 official enabled DNF repositories', 'providers': providers,
              'components': components, 'native_package_candidates': packages,
              'upstream_binary_execution': False,
              'limits': ['SONAME provider existence does not prove symbol/ABI/runtime compatibility',
                         'Packed/static binaries with no dynamic metadata remain unverified',
                         'No package was installed as a substitute and no system path was changed']}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'fedora45-dependency-probe.json').write_text(json.dumps(report, indent=2))
    (args.output / 'os-release.txt').write_text(release)
    print('Native Fedora dependency probe complete.', flush=True)


if __name__ == '__main__':
    main()
