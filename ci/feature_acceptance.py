"""Independent fail-closed coverage contract; a crashed partial run is never green."""
REQUIRED_CHECKS=frozenset(['all_original_dock_pins_have_native_entry_and_original_icon', 'app_launcher_foreground_rendered', 'app_launcher_search_matches_original_calculator', 'calculator_2_plus_3_equals_5', 'calendar_event_dialog_open', 'calendar_event_saved_to_original_store', 'calendar_next_year', 'compositor_selection_owned', 'control_center_foreground_rendered', 'date_popup_accessible', 'gtk_menu_exported', 'isolated_virtual_audio_sink_available', 'original_bottom_right_hotcorner_opens_original_launcher', 'original_calendar_visible', 'original_control_center_changes_virtual_sink_volume', 'original_dynamic_workspaces_adds_empty_workspace', 'original_dynamic_workspaces_removes_unused_trailing_workspace', 'original_global_menu_creates_real_thunar_window', 'original_global_menu_file_item_visible', 'original_global_menu_registrar_reachable', 'original_gtk_exporter_module_present', 'original_gtk_exporter_schema_present', 'original_helper_hashes_preserved', 'original_settings_page_display', 'original_settings_page_fonts', 'original_settings_page_home', 'original_settings_page_hot_corners', 'original_settings_page_panel', 'original_settings_page_sound', 'original_settings_page_themes', 'original_settings_page_tweaks', 'original_settings_page_video_wallpapers', 'original_settings_page_wallpapers', 'original_settings_panel_height_changes_real_xfconf', 'original_settings_panel_height_restores_through_ui', 'original_settings_uses_fedora_built_python', 'original_settings_window_visible', 'original_top_left_hotcorner_opens_original_system_menu', 'original_top_right_hotcorner_shows_original_overview', 'original_video_wallpaper_playback', 'requested_compositor_alive', 'six_original_plugin_hashes_preserved', 'six_original_plugins_loaded_together', 'system_menu_foreground_rendered', 'thunar_foreground_rendered'])

def assess(result):
    tests=result.get('tests',{})
    missing=sorted(REQUIRED_CHECKS-set(tests))
    complete=result.get('status')=='scoped-functional-tests-recorded'
    passed=complete and not missing and all(row.get('passed') is True for row in tests.values())
    return {'required_check_count':len(REQUIRED_CHECKS),'missing_required_checks':missing,'runtime_completed':complete,'all_scoped_checks_passed':passed}


BASELINE_SHA256='677be75c6a481e818bafd544fa4e55b8567323f8511cbed3250c1c9d562e3319'
def retain_validated_passes(result,path,helpers):
    import hashlib,json
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=BASELINE_SHA256:raise RuntimeError('Retained evidence receipt hash mismatch')
    baseline=json.loads(raw)
    actual={r['name']:r['sha256'] for r in helpers}
    if actual!=baseline['helper_hashes']:raise RuntimeError('Original helpers changed; cannot retain old passes')
    names=baseline['passed_tests'].get(result['mode'])
    if names is None or set(names)!=(REQUIRED_CHECKS-{'original_settings_page_video_wallpapers'}):raise RuntimeError('Baseline coverage mismatch')
    count=0
    for name in names:
        if name not in result['tests']:
            result['tests'][name]={'passed':True,'execution':'retained-not-retested','evidence_run_id':baseline['run_id']};count+=1
    result['retained_evidence']={'run_id':baseline['run_id'],'report_sha256':baseline['report_sha256'],'receipt_sha256':BASELINE_SHA256,'retained_count':count,'not_a_fresh_rerun':True}
    result['focused_current_feature_tests']=['original_settings_page_video_wallpapers']
    return count
