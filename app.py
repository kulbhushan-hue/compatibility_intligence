from __future__ import annotations
import json, os, sqlite3
from pathlib import Path
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from src.importer import bootstrap, inventory, hints, connect
from src.research import assess

load_dotenv(); st.set_page_config(page_title='ISV Compatibility Intelligence',page_icon='🧭',layout='wide')
ROOT=Path(__file__).parent
BOOK=ROOT/os.getenv('ISV_WORKBOOK','data/ISV_Compatibility_assessment_-Data.xlsx')
DB=ROOT/os.getenv('ISV_DB','data/isv_compatibility.db')
st.markdown('''<style>.block-container{padding-top:1.6rem}.hero{padding:1.3rem 1.5rem;border-radius:16px;background:linear-gradient(120deg,#0f2747,#1d4ed8);color:white;margin-bottom:1rem}.small{color:#64748b;font-size:.88rem}.status{border-left:6px solid #2563eb;padding:1rem;background:#fff;border-radius:10px}</style>''',unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>ISV Compatibility Intelligence</h1><p>Evidence-led assessment for IBM z/OS 3.2</p></div>',unsafe_allow_html=True)
try: report=bootstrap(BOOK,DB)
except Exception as e: st.error(f'Workbook setup error: {e}'); st.stop()
rows=inventory(DB); df=pd.DataFrame(rows)
page=st.sidebar.radio('Workspace',['Dashboard','Single Verification','Inventory & Evidence','Export & Settings'])
st.sidebar.caption(f"Workbook: {BOOK.name}\n\nFingerprint: {report['fingerprint'][:12]}…")

if page=='Dashboard':
    con=connect(DB); a=pd.read_sql_query('select * from assessments',con); con.close()
    c1,c2,c3,c4=st.columns(4); c1.metric('Inventory',len(df)); c2.metric('Vendors',df.vendor.nunique()); c3.metric('Assessments',len(a)); c4.metric('Verified',int(a.verified.sum()) if len(a) else 0)
    st.subheader('Inventory by vendor'); st.bar_chart(df.groupby('vendor').size().sort_values(ascending=False))
    if len(a): st.subheader('Assessment outcomes'); st.bar_chart(a.groupby('status').size())
    st.info('Workbook values and historical rows are treated as hints. Only live official evidence can produce a verified result.')

elif page=='Single Verification':
    st.subheader('Verify one installed release')
    vendors=sorted(df.vendor.unique()); v=st.selectbox('Vendor',vendors)
    products=sorted(df[df.vendor==v].product.unique()); p=st.selectbox('Product',products)
    versions=df[(df.vendor==v)&(df.product==p)]
    labels=[f"{r.vrm or '[blank VRM]'} · Excel row {r.source_row}" for _,r in versions.iterrows()]
    choice=st.selectbox('Current version',labels); row=versions.iloc[labels.index(choice)].to_dict()
    st.caption(f"Source: Sheet2 row {row['source_row']}  |  Target: IBM z/OS 3.2")
    st.write({'Vendor':row['vendor'],'Product':row['product'],'VRM':row['vrm'],'Workbook compatibility label':row['raw_compatibility'],'Workbook PTF field':row['raw_ptf']})
    if st.button('Verify compatibility',type='primary',use_container_width=True):
        prog=st.progress(10,text='Selecting source and preparing official search…')
        result=assess(row,hints(DB,row)); prog.progress(85,text='Validating evidence and PTF applicability…')
        con=connect(DB); con.execute('insert into assessments(inventory_id,status,verified,result_json) values(?,?,?,?)',(row['id'],result.status,int(result.verified),result.model_dump_json())); con.commit(); con.close(); prog.progress(100,text='Saved audit result')
        st.session_state.result=result
    if 'result' in st.session_state:
        r=st.session_state.result
        st.markdown(f'<div class="status"><h2>{r.status.replace("_"," ")}</h2><b>{r.original_product} {r.original_version}</b><p>{r.research_summary}</p></div>',unsafe_allow_html=True)
        c1,c2,c3=st.columns(3); c1.metric('Verified','Yes' if r.verified else 'No'); c2.metric('Compatibility',r.compatibility_yes_no_unknown); c3.metric('PTF requirement',r.ptf_requirement_status)
        for e in r.evidence:
            with st.expander(f"Evidence · {e.source_title}"):
                st.write(e.exact_quote_or_table_cell); st.link_button('Open official source',str(e.full_url)); st.json(e.model_dump(mode='json'))
        if r.ptfs: st.subheader('PTFs'); st.dataframe(pd.DataFrame([x.model_dump(mode='json') for x in r.ptfs]),use_container_width=True)
        if r.limitations: st.warning('\n'.join(r.limitations))

elif page=='Inventory & Evidence':
    st.subheader('Selectable inventory from Sheet2')
    search=st.text_input('Search vendor, product, or VRM')
    view=df.copy()
    if search: view=view[view[['vendor','product','vrm']].astype(str).apply(lambda c:c.str.contains(search,case=False,na=False)).any(axis=1)]
    st.dataframe(view[['source_row','vendor','product','vrm','raw_compatibility','raw_ptf','eos','latest_version']],use_container_width=True,height=540)
    st.caption(f"Showing {len(view)} of {len(df)} source records. Duplicates and blank VRMs are preserved.")
else:
    st.subheader('Export and settings')
    con=connect(DB); ass=pd.read_sql_query('select id,inventory_id,created_at,status,verified,result_json from assessments order by id desc',con); con.close()
    st.download_button('Download assessments CSV',ass.to_csv(index=False).encode(),file_name='isv_assessments.csv',mime='text/csv')
    st.download_button('Download assessments JSON',ass.to_json(orient='records',indent=2).encode(),file_name='isv_assessments.json',mime='application/json')
    st.write({'Gemini key configured':bool(os.getenv('GEMINI_API_KEY')),'Model':os.getenv('GEMINI_MODEL','gemini-3.8-flash'),'Workbook rows':len(df),'Historical populated rows':report['data']['populated_rows']})
    st.code('streamlit run app.py')
