"""Static original ELF versus existing RPM JPEG8 symbol comparison, never runtime parity."""
import hashlib,json,re,sys
from pathlib import Path
EXPECTED_SKIPPY_SHA256='03ed3e57b9615da6c082354c8eaa26d80e109309565c111a902ed32a9cdf9601'

def symbols(lines,undefined):
    values=set()
    for line in lines:
        if (' UND ' in line)!=undefined:continue
        fields=line.split()
        if len(fields)<8:continue
        name=fields[7].replace('@@','@')
        if name.startswith('jpeg_'):values.add(name)
    return values

def compare(original_manifest,candidate):
    helper=next((x for x in original_manifest if x.get('name')=='skippy-xd'),{})
    required=symbols(helper.get('undefined_dynamic_symbols',[]),True)
    libraries=candidate.get('actual_RPM_library_inspection',[])
    exports=set().union(*(symbols(x.get('exported_jpeg_symbols',[]),False) for x in libraries)) if libraries else set()
    # Unversioned imports can bind to an exported default symbol, but a versioned
    # original import MUST have that same version on the actual exported symbol.
    present={x for x in required if x in exports or ('@' not in x and any(e.split('@')[0]==x for e in exports))}
    valid_original=helper.get('sha256')==EXPECTED_SKIPPY_SHA256 and helper.get('static_unpack_ok',not helper.get('packed',False)) is True
    valid_candidate=candidate.get('signature_against_repository_supplied_key_passed') is True and bool(candidate.get('RPM_sha256_verified')) and any(x.get('actual_SONAME8') and x.get('actual_LIBJPEG_8_0_version_definition') for x in libraries)
    return {'original_helper_sha256_verified':valid_original,'candidate_signature_and_SONAME_version_prerequisites':valid_candidate,'required_original_JPEG_symbols':sorted(required),'required_symbol_count':len(required),'candidate_export_count':len(exports),'missing_exact_original_versioned_symbols':sorted(required-present),'static_symbol_contract_satisfied':valid_original and valid_candidate and bool(required) and required==present,'original_ELF_executed':False,'community_RPM_installed':False,'original_decode_and_overview_actions_accepted':False,'official_Fedora_repository_compliance':False,'security_acceptance':False,'scope_limit':'Exact static symbol names/versions only. Struct layouts, implementation behavior, corrupt-image handling, full dependency closure, security maintenance, original UI and screenshot equivalence remain unproven.'}

if __name__=='__main__':
    result=compare(json.loads(Path(sys.argv[1]).read_text()),json.loads(Path(sys.argv[2]).read_text()))
    print(json.dumps(result,indent=2))
    if len(sys.argv)>3:Path(sys.argv[3]).write_text(json.dumps(result,indent=2))
    raise SystemExit(0 if result['static_symbol_contract_satisfied'] else 1)
