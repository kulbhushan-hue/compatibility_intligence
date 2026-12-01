from src.research import deterministic_validate

def row(v='V12'): return {'id':2,'source_row':3,'vendor':'Broadcom Inc.','product':'Allocate DASD Space and Placement','vrm':v}
def test_blank_is_insufficient():
    r=deterministic_validate({'status':'NOT_VERIFIED','research_summary':'x'},row(''))
    assert r.status=='VERSION_DETAIL_INSUFFICIENT' and not r.verified
def test_unofficial_yes_is_rejected():
    p={'status':'COMPATIBLE_NO_PTF_CONFIRMED','verified':True,'compatibility_yes_no_unknown':'YES','research_summary':'x','evidence':[{'official_vendor':'Broadcom Inc.','source_title':'blog','full_url':'https://example.com/x','is_official_domain':True,'exact_quote_or_table_cell':'yes','product_match':True,'version_match':True,'os_match':True}]}
    r=deterministic_validate(p,row()); assert r.status=='NOT_VERIFIED' and not r.verified
