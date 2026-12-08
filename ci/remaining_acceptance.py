"""Separate fail-closed contract for still-unverified original tiling and bottom-left corner.
Never use these checks to fabricate a fresh pass of the existing45-behavior scope.
"""
REQUIRED=frozenset(['original_cortile_stays_alive','original_cortile_tiles_two_native_windows',
 'original_cortile_layout_keys_change_actual_geometry','original_cortile_restore_key_restores_geometry',
 'bottom_left_no_daemon_baseline_has_no_overview','original_bottom_left_corner_opens_xfdashboard'])

SETUP=frozenset(['original_gtk_exporter_module_present','original_gtk_exporter_schema_present','compositor_selection_owned','requested_compositor_alive','isolated_virtual_audio_sink_available','six_original_plugin_hashes_preserved','six_original_plugins_loaded_together','original_helper_hashes_preserved','all_original_dock_pins_have_native_entry_and_original_icon'])

def assess_remaining(result):
    tests=result.get('remaining_feature_tests',{})
    missing=sorted(REQUIRED-set(tests))
    completed=result.get('status')=='remaining-tests-recorded'
    setup=result.get('tests',{})
    setup_missing=sorted(SETUP-set(setup))
    setup_ok=not setup_missing and all(x.get('passed') is True for x in setup.values())
    return {'required_remaining_checks':sorted(REQUIRED),'missing_remaining_checks':missing,
            'remaining_runtime_completed':completed,'missing_remaining_setup_checks':setup_missing,'remaining_setup_checks_passed':setup_ok,
            'all_remaining_scoped_checks_passed':completed and setup_ok and not missing and all(v.get('passed') is True for v in tests.values())}
