from __future__ import annotations
import hashlib, json, sqlite3
from pathlib import Path
from openpyxl import load_workbook

EXPECTED = {
 "Sheet1": ["vendor","Product ","Messsage ID to identify Product version ","Link to verify compatibility report","Information Available without login ","If No -Need MFA to Login ?"],
 "Sheet2": ["Vendor","Product","VRM","R3.2 Compatible (Y)Yes or (N)No","If Yes, PTF Required?","End of Support Date  (EOS)","Latest Version","Comments/Link"],
 "data": ["Vendor","Product","Version","R3.2 Compatible (Y)Yes or (N)No","If Yes, PTF Required?","Link to verify compatibility report","Messsage ID to identify Product version ","Information Available without login ","If No -Need MFA to Login ?","Comments/Link"],
}
ALIASES = {"broadcom":"broadcom inc.", "bmc":"bmc software", "preciesly":"precisely"}

def s(v): return "" if v is None else str(v).strip()
def norm(v):
    x=s(v).casefold()
    return ALIASES.get(x,x)

def inspect_workbook(path):
    p=Path(path); wb=load_workbook(p, read_only=True, data_only=True)
    if wb.sheetnames != ["Sheet1","Sheet2","data"]: raise ValueError(f"Expected exact sheets Sheet1, Sheet2, data; found {wb.sheetnames}")
    report={}
    for name, headers in EXPECTED.items():
        ws=wb[name]; actual=[ws.cell(1,c).value for c in range(1,len(headers)+1)]
        if actual != headers: raise ValueError(f"Header mismatch in {name}: {actual}")
        report[name]={"max_row":ws.max_row,"populated_rows":sum(any(ws.cell(r,c).value is not None for c in range(1,len(headers)+1)) for r in range(2,ws.max_row+1)),"headers":actual}
    if report["Sheet2"]["populated_rows"] != 241: raise ValueError("Sheet2 must contain 241 populated inventory rows")
    report["fingerprint"]=hashlib.sha256(p.read_bytes()).hexdigest()
    return report

def connect(db):
    con=sqlite3.connect(db); con.row_factory=sqlite3.Row; return con

def bootstrap(path, db):
    report=inspect_workbook(path); Path(db).parent.mkdir(parents=True,exist_ok=True)
    con=connect(db)
    con.executescript('''
    CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, source_row INTEGER UNIQUE, vendor TEXT, product TEXT, vrm TEXT, raw_compatibility TEXT, raw_ptf TEXT, eos TEXT, latest_version TEXT, comments_link TEXT, vendor_norm TEXT, product_norm TEXT);
    CREATE TABLE IF NOT EXISTS vendor_hints(id INTEGER PRIMARY KEY, source_row INTEGER, vendor TEXT, product TEXT, message_id TEXT, compatibility_url TEXT, public_info TEXT, mfa TEXT);
    CREATE TABLE IF NOT EXISTS historical(id INTEGER PRIMARY KEY, source_row INTEGER, vendor TEXT, product TEXT, version TEXT, raw_compatibility TEXT, raw_ptf TEXT, compatibility_url TEXT, message_id TEXT, public_info TEXT, mfa TEXT, comments_link TEXT);
    CREATE TABLE IF NOT EXISTS assessments(id INTEGER PRIMARY KEY AUTOINCREMENT, inventory_id INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP, status TEXT, verified INTEGER, result_json TEXT);
    ''')
    old=con.execute("select value from meta where key='fingerprint'").fetchone()
    if not old or old[0]!=report['fingerprint']:
        con.execute('delete from inventory'); con.execute('delete from vendor_hints'); con.execute('delete from historical')
        wb=load_workbook(path,read_only=True,data_only=True)
        for r in range(2,wb['Sheet2'].max_row+1):
            v=[s(wb['Sheet2'].cell(r,c).value) for c in range(1,9)]
            if any(v): con.execute('insert into inventory values(?,?,?,?,?,?,?,?,?,?,?,?)',(r-1,r,*v,norm(v[0]),norm(v[1])))
        for r in range(2,wb['Sheet1'].max_row+1):
            v=[s(wb['Sheet1'].cell(r,c).value) for c in range(1,7)]
            if any(v): con.execute('insert into vendor_hints(source_row,vendor,product,message_id,compatibility_url,public_info,mfa) values(?,?,?,?,?,?,?)',(r,*v))
        for r in range(2,wb['data'].max_row+1):
            v=[s(wb['data'].cell(r,c).value) for c in range(1,11)]
            if any(v): con.execute('insert into historical(source_row,vendor,product,version,raw_compatibility,raw_ptf,compatibility_url,message_id,public_info,mfa,comments_link) values(?,?,?,?,?,?,?,?,?,?,?)',(r,*v))
        con.execute("insert or replace into meta values('fingerprint',?)",(report['fingerprint'],)); con.commit()
    con.close(); return report

def inventory(db, vendor=None, product=None):
    con=connect(db); q='select * from inventory where 1=1'; args=[]
    if vendor: q+=' and vendor=?'; args.append(vendor)
    if product: q+=' and product=?'; args.append(product)
    rows=[dict(x) for x in con.execute(q+' order by source_row',args)]; con.close(); return rows

def hints(db,row):
    con=connect(db)
    hs=[dict(x) for x in con.execute('select * from historical where lower(vendor)=lower(?) and lower(product)=lower(?) and (version=? or version="")',(row['vendor'],row['product'],row['vrm']))]
    vh=[dict(x) for x in con.execute('select * from vendor_hints where lower(vendor)=lower(?)',(row['vendor'],))]
    con.close(); return {"historical":hs,"vendor":vh}
