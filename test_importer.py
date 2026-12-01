from pathlib import Path
from src.importer import inspect_workbook, bootstrap, inventory
ROOT=Path(__file__).parents[1]
def test_exact_workbook_and_inventory(tmp_path):
    book=ROOT/'data/ISV_Compatibility_assessment_-Data.xlsx'; r=inspect_workbook(book)
    assert list(r)[:3]==['Sheet1','Sheet2','data']; assert r['Sheet2']['populated_rows']==241
    db=tmp_path/'t.db'; bootstrap(book,db); rows=inventory(db)
    assert len(rows)==241; assert rows[1]['source_row']==3
    assert rows[1]['vendor']=='Broadcom Inc.' and rows[1]['product']=='Allocate DASD Space and Placement' and rows[1]['vrm']=='V12'
def test_blank_versions_preserved(tmp_path):
    book=ROOT/'data/ISV_Compatibility_assessment_-Data.xlsx'; db=tmp_path/'t.db'; bootstrap(book,db)
    assert any(r['vrm']=='' for r in inventory(db))
