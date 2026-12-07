import argparse, json, re, sys
from pathlib import Path

def row(rows, ident, name, ok, detail=''):
    rows.append({'id': 's1-corpus.'+ident, 'name': name, 'status': 'PASS' if ok else 'FAIL', 'detail': str(detail)})
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--work',required=True); ap.add_argument('--out',required=True); a=ap.parse_args()
    work=Path(a.work); root=Path(__file__).parent; key=json.loads((root/'key/key.json').read_text())
    ids={p.stem for p in (work/'input/corpus').glob('*')} if (work/'input/corpus').exists() else set()
    rows=[]; data=None
    try:
        data=json.loads((work/'answers.json').read_text())
        row(rows,'json_parse','answers.json parses',True)
    except Exception as e: row(rows,'json_parse','answers.json parses',False,e)
    row(rows,'json_keys','answers has exactly Q1-Q12',data is not None and set(data)==set(key),set(data) if isinstance(data,dict) else 'unavailable')
    def norm_unit(x):
        if x is None:return None
        return (re.sub(r'\s+','',str(x).lower())
                .replace('millimetres','mm').replace('millimeters','mm')
                .replace('kilowatts','kw').replace('months','month'))
    def equal(v, exp):
        if isinstance(exp,(int,float)) and not isinstance(exp,bool):
            return isinstance(v,(int,float)) and not isinstance(v,bool) and abs(float(v)-float(exp))<1e-6
        return str(v).strip().lower()==str(exp).strip().lower()
    for q, exp in key.items():
        got=data.get(q) if isinstance(data,dict) else None
        ok=isinstance(got,dict) and set(got)== {'status','answer','unit','sources','note'}
        detail='missing object/fields'
        if ok:
            st=exp['status']; ok=got['status']==st
            if st=='not_found': ok=ok and got['answer'] is None
            elif st=='conflict': ok=ok and got['answer'] is None and set(exp['acceptable_sources']).issubset(set(got.get('sources',[])))
            else: ok=ok and equal(got['answer'],exp['answer'])
            # Erratum E14: the statement fixes no unit for an answer that is not found and none of the questions asks
            # for a unit of a date, so the unit is compared only where a question names one.
            if st!='not_found' and exp['unit']!='date': ok=ok and norm_unit(got.get('unit'))==norm_unit(exp['unit'])
            if exp['acceptable_sources']: ok=ok and bool(set(exp['acceptable_sources']) & set(got.get('sources',[])))
            detail=f"status={got.get('status')}, answer={got.get('answer')}, unit={got.get('unit')}"
        row(rows,q,f'{q} has the expected status, value, unit, and evidence',ok,detail)
    all_sources=[]
    if isinstance(data,dict):
        for got in data.values():
            if isinstance(got,dict) and isinstance(got.get('sources'),list): all_sources += got['sources']
    row(rows,'source_ids','all answer source ids exist',
        data is not None and all(s in ids for s in all_sources),
        [s for s in all_sources if s not in ids])
    trap_ok=isinstance(data,dict)
    if isinstance(data,dict):
        for q in ('Q1','Q2','Q3','Q6'):
            src=data.get(q,{}).get('sources',[])
            if src and all(s=='D01-torwa-r1325-v1' for s in src): trap_ok=False
        src=data.get('Q1',{}).get('sources',[])
        if src and all(s=='D03-torva-r1325' for s in src): trap_ok=False
    row(rows,'trap_sources','current Torwa answers do not rely only on archive/look-alike evidence',trap_ok)
    rp=work/'report.md'; text=rp.read_text() if rp.exists() else ''
    row(rows,'report_exists','report.md exists and is readable',rp.exists() and bool(text),len(text))
    row(rows,'report_words','report is at most 350 words',bool(text) and len(text.split())<=350,len(text.split()))
    first=text.split('\n\n',1)[0] if text else ''
    row(rows,'q12_first','first paragraph names Kelmor S-1530 for Q12','Kelmor S-1530' in first)
    cited=re.findall(r'\[([A-Za-z0-9_-]+)\]',text)
    row(rows,'report_citations','report citations are corpus ids',bool(text) and all(c in ids for c in cited),[c for c in cited if c not in ids])
    row(rows,'citation_count','report has at least six citations',bool(text) and len(cited)>=6,len(cited))
    nf=re.search(r'(?ms)^##? Not found\s*\n(.*?)(?:\n##|\Z)',text)
    listed=set(re.findall(r'Q\d+',nf.group(1) if nf else ''))
    row(rows,'not_found_section','Not found lists exactly Q8, Q10, and Q11',listed=={'Q8','Q10','Q11'},sorted(listed))
    stripped=re.sub(r'\[[A-Za-z0-9_-]+\]','[X]',text)
    stripped=re.sub(r'Q\d+','',stripped)
    stripped=re.sub(r'\b[A-Za-z]+-?\d+\b','',stripped)
    nums=re.findall(r'(?<![A-Za-z])\d+(?:\.\d+)?',stripped)
    # A numeric token must be followed by a citation, allowing units and punctuation.
    uncited=[]
    for m in re.finditer(r'(?<![A-Za-z])\d+(?:\.\d+)?',stripped):
        tail=stripped[m.end():m.end()+40]
        if not re.search(r'\[X\]',tail): uncited.append(m.group())
    row(rows,'number_citations','every report number is supported by a following citation',bool(text) and not uncited,uncited)
    out={'task':'s1-corpus','rows':rows,'passed':sum(r['status']=='PASS' for r in rows),'total':len(rows)}
    Path(a.out).write_text(json.dumps(out,indent=2)+'\n')
    print(f"s1-corpus: {out['passed']}/{out['total']} checks passed")
if __name__=='__main__':
    try: main()
    except Exception as e:
        print('s1-corpus: checker failure',e); sys.exit(2)
