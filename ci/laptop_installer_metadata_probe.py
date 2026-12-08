#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Real Fedora metadata integration of laptop planner; never an install acceptance.
Only in disposable GitHub Actions Fedora. No target/SELinux facts are fabricated.
"""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import laptop_installer as installer


def main():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Disposable Actions metadata probe only')
    facts = installer.collect()
    if facts['os'].get('ID') != 'fedora' or facts['os'].get('VERSION_ID') != '45':
        raise RuntimeError('Actual Fedora45 metadata required')
    out = Path('artifacts/laptop-installer-metadata')
    out.mkdir(parents=True, exist_ok=True)
    journal = installer.Journal(out / 'commands')
    before = installer.installed_inventory(journal)
    journal.command(['dnf', 'repolist', '--enabled'])
    rows = installer.build_plan(journal, installer.selected_ids('all'), before, include_addon=True)
    candidates = []
    for name in ['7zip', '7zip-plugins', 'kde-connect', 'ffmpeg-free', 'gstreamer1-plugins-ugly-free']:
        search = journal.command(['dnf', 'search', name])
        candidate = installer.probe_rpm(journal, name, before)
        candidate['actual_search_command'] = search['id']
        candidate['functional_equivalence_not_inferred'] = True
        candidates.append(candidate)
    after = installer.installed_inventory(journal)
    if before != after:
        raise RuntimeError('Metadata probe must not install catalogue applications')
    journal.event('probe_finished', metadata_only=True)
    runtime = next(row for row in rows if row['id'] == 'addon-runtime')
    if not all(p['status'] in {'available', 'already_installed'} for p in runtime['packages']):
        raise RuntimeError('Native GTK/GI baseline providers unresolved: inspect DNF formatting/repositories')
    errors = [p for row in rows for p in row['packages'] if p['status'] == 'query_failed']
    if errors:
        raise RuntimeError('Repository query errors: inspect command logs')
    installer.write_json(out / 'result.json', {
        'actual_distribution': facts['os'], 'actual_python': facts['package_versions']['python3'],
        'actual_SELinux_mode': facts['SELinux_mode'],
        'actual_target_fact_match': facts['all_candidate_target_facts_match'],
        'full_target_gate_deliberately_not_bypassed_for_install': True,
        'metadata_only': True, 'catalogue_packages_installed': False,
        'RPM_inventory_unchanged': True, 'features': rows,
        'additional_provider_searches_not_functional_equivalence': candidates,
        'normal_PolicyKit_install_tested': False, 'laptop_installation_accepted': False,
        'full_parity': False,
    })
    print(json.dumps({'actual_planned_entries': len(rows), 'query_errors': len(errors),
                      'metadata_only': True, 'RPM_inventory_unchanged': True}))


if __name__ == '__main__':
    main()
