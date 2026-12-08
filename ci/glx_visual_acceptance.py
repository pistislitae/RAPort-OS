"""Separate GLX dynamic-visual gate: accessible actions alone are insufficient."""
from remaining_acceptance import SETUP
REQUIRED=frozenset(['home_frame_contains_actual_home_heading','panel_frame_contains_actual_panel_heading','page_pixels_actually_change','original_helper_identity_preserved'])
def assess_glx_visual(result):
    trials=result.get('glx_visual_trials',[])
    setup=result.get('tests',{})
    setup_ok=SETUP<=set(setup) and all(x.get('passed') is True for x in setup.values())
    accepted=[t['variant'] for t in trials if REQUIRED<=set(t.get('checks',{})) and all(x is True for x in t['checks'].values())]
    return {'glx_visual_runtime_completed':result.get('status') in ['glx-visual-tests-recorded','scoped-functional-tests-recorded'],'glx_visual_setup_valid':setup_ok,'accepted_glx_visual_variants':accepted,'all_glx_visual_scoped_checks_passed':result.get('status') in ['glx-visual-tests-recorded','scoped-functional-tests-recorded'] and setup_ok and bool(accepted),'glx_visual_required_checks':sorted(REQUIRED)}
