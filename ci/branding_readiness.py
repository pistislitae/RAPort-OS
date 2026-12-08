"""Fail-closed readiness report only. Does NOT rename assets, edit branding or release."""
import json,sys
from pathlib import Path
REQUIRED_SCOPE=['original_reference_baseline_complete','required_behavior_inventory_user_scope_complete','actual_Fedora_package_dependency_closure_complete','all_required_hardware_login_cases_verified','independent_comparison_evidence_verified']

def assess_branding(ledger):
    blockers=[];policy=ledger.get('conditional_branding',{});scope=ledger.get('equivalence_scope_evidence',{})
    if policy.get('target_name')!='RAPort OS' or policy.get('only_after_full_functional_equivalence') is not True:blockers.append('Conditional user authorization/scope missing')
    for key in REQUIRED_SCOPE:
        if scope.get(key) is not True:blockers.append('Unproven: '+key)
    rows=ledger.get('behaviors',[])
    if not rows:blockers.append('No behavior inventory')
    for row in rows:
        ev=row.get('equivalence_evidence',{})
        if row.get('status')!='accepted_equivalent' or not all(ev.get(k) for k in ['original_reference_run','Fedora_actual_run','verified_comparison_receipt_sha256']):blockers.append('Not independently equivalent: '+str(row.get('behavior')))
    if ledger.get('full_parity') is not True:blockers.append('Full parity remains false')
    return {'requested_future_name':'RAPort OS','branding_change_allowed':not blockers,'blockers':blockers,'branding_change_performed':False,'main_or_release_modified':False,'scope':'Structural prerequisite gate, never a substitute for verified source/reference, runtime, hardware and per-behavior evidence. No rename operation is implemented here.'}
if __name__=='__main__':
    report=assess_branding(json.loads(Path(sys.argv[1]).read_text()));print(json.dumps(report,indent=2));raise SystemExit(0 if report['branding_change_allowed'] else 1)
