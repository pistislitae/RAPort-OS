#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Actual rootless DNF5 stored-plan and GTK smoke probe. No app install acceptance."""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import desert_installer_engine as gui
import laptop_installer as core

if os.environ.get('GITHUB_ACTIONS') != 'true' or os.getuid() == 0:
    raise RuntimeError('Disposable ordinary-user Actions probe only')
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
j = core.Journal(out / 'dnf-commands')
before = core.installed_inventory(j)
result = j.command(['/usr/bin/dnf5', *gui.options(), '--assumeyes', 'install', '--no-allow-downgrade',
                    '--store=' + str(out / 'stored-transaction'), 'tree'], timeout=600)
print(result['stdout'])
if result['returncode'] != 0:
    print((j.directory / result['stderr_file']).read_text())
    raise RuntimeError('Actual unprivileged DNF5 --store failed; cannot claim GUI transaction preparation works')
rows = gui.inspect_transaction(out / 'stored-transaction')
assert rows and not any(gui.forbidden(row['name']) for row in rows)
after = core.installed_inventory(j)
assert before == after, 'Stored plan must not install applications'
core.write_json(out / 'stored-plan-probe.json', {
    'stored_transaction_created_as_normal_user': True, 'actual_transaction_rows': rows,
    'transaction_files': gui.tree_digest(out / 'stored-transaction'),
    'RPM_inventory_unchanged': True, 'privileged_replay_not_tested': True,
    'normal_PolicyKit_not_bypassed': True, 'mandatory_Desert_theme_not_supplied': True,
    'full_Pro_or_Desert_parity': False,
})
