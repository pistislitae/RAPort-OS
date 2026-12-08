"""Separate fail-closed contract for still-unverified original tiling and bottom-left corner.
Never use these checks to fabricate a fresh pass of the existing45-behavior scope.
"""
REQUIRED=frozenset(['original_cortile_stays_alive','original_cortile_tiles_two_native_windows',
 'original_cortile_layout_keys_change_actual_geometry','original_cortile_restore_key_restores_geometry',
 'bottom_left_no_daemon_baseline_has_no_overview','original_bottom_left_corner_opens_xfdashboard'])

def assess_remaining(result):
    tests=result.get('remaining_feature_tests',{})
    missing=sorted(REQUIRED-set(tests))
    completed=result.get('status')=='remaining-tests-recorded'
    return {'required_remaining_checks':sorted(REQUIRED),'missing_remaining_checks':missing,
            'remaining_runtime_completed':completed,
            'all_remaining_scoped_checks_passed':completed and not missing and all(v.get('passed') is True for v in tests.values())}
