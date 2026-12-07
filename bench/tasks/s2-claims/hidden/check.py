import argparse, json, re, sys
from pathlib import Path

def row(rows, ident, name, ok, detail=''):
    rows.append({'id':'s2-claims.'+ident,'name':name,'status':'PASS' if ok else 'FAIL','detail':str(detail)})
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--work',required=True); ap.add_argument('--out',required=True); a=ap.parse_args()
    work=Path(a.work); root=Path(__file__).parent; key=json.loads((root/'key/key.json').read_text())
    ids={p.stem for p in (work/'input/corpus').glob('*')} if (work/'input/corpus').exists() else set()
    rows=[]; data=None
    try: data=json.loads((work/'verdicts.json').read_text()); row(rows,'json_parse','verdicts.json parses',True)
    except Exception as e: row(rows,'json_parse','verdicts.json parses',False,e)
    row(rows,'json_keys','verdicts has exactly C1-C14',data is not None and set(data)==set(key),set(data) if isinstance(data,dict) else 'unavailable')
    for c,exp in key.items():
        got=data.get(c) if isinstance(data,dict) else None
        ok=(isinstance(got,dict) and got.get('verdict')==exp['verdict']
            and isinstance(got.get('sources'),list))
        row(rows,c,f'{c} has the expected verdict and source-list shape',ok,
            got.get('verdict') if isinstance(got,dict) else 'missing')
    val_ok=True; bad=[]
    if isinstance(data,dict):
        for c,exp in key.items():
            got=data.get(c,{})
            if exp['verdict']=='contradicted':
                cv=got.get('correct_value'); ev=exp['correct_value']
                same=((isinstance(cv,(int,float)) and isinstance(ev,(int,float))
                       and abs(float(cv)-float(ev))<1e-6)
                      or (str(cv).lower()==str(ev).lower()))
                # Erratum E15: "USD per sheet" and "USD/sheet" are the same unit.
                nu=lambda u: re.sub(r'[\s._-]+','',str(u).lower().replace('$','usd').replace(' per ','/'))
                if not (same and nu(got.get('unit'))==nu(exp['unit'])): val_ok=False; bad.append(c)
            elif 'correct_value' in got or 'unit' in got: val_ok=False; bad.append(c)
    else: val_ok=False
    row(rows,'correct_values','contradicted claims have correct value and unit, others do not',val_ok,bad)
    allsrc=[]
    if isinstance(data,dict):
        for x in data.values():
            if isinstance(x,dict) and isinstance(x.get('sources'),list): allsrc += x['sources']
    row(rows,'source_ids','all verdict source ids exist',data is not None and all(s in ids for s in allsrc),[s for s in allsrc if s not in ids])
    cp=work/'corrected.md'; corr=cp.read_text() if cp.exists() else ''
    row(rows,'corrected_exists','corrected.md exists and is readable',cp.exists() and bool(corr),len(corr))
    markers=re.findall(r'\[C(\d+)\]',corr)
    row(rows,'markers','corrected article keeps all claim markers',set(markers)=={str(i) for i in range(1,15)} and len(markers)==14,markers)
    segments={}
    for i in range(1,15):
        m=re.search(r'(?ms)\[C'+str(i)+r'\](.*?)(?=\n\s*\[C\d+\]|\Z)',corr)
        segments[i]=m.group(1) if m else ''
    cited=re.findall(r'\[([A-Za-z0-9_-]+)\]',corr)
    bad_citations=[c for c in cited if c not in ids and not c.startswith('C')]
    row(rows,'corrected_citations','all corrected article citations are existing corpus ids',
        bool(corr) and not bad_citations,bad_citations)
    req_ok=True; bad=[]
    for i,exp in enumerate(key.values(),1):
        seg=segments[i]
        if exp['verdict'] in ('supported','contradicted'):
            if not re.search(r'\[[A-Za-z0-9_-]+\]',seg): req_ok=False; bad.append(f'C{i}:no citation')
            if exp['verdict']=='contradicted':
                val=str(exp['correct_value'])
                if not re.search(r'(?<!\d)'+re.escape(val)+r'(?!\d)',seg): req_ok=False; bad.append(f'C{i}:no correct value')
        else:
            if '(unverified)' not in seg.lower(): req_ok=False; bad.append(f'C{i}:not unverified')
    row(rows,'corrected_requirements','supported/corrected claims cite and corrected claims carry values; uncheckable claims marked',req_ok,bad)
    wrong=[]; correct=[]
    for i,exp in enumerate(key.values(),1):
        seg=re.sub(r'\[C\d+\]|\[[A-Za-z0-9_-]+\]','',segments[i])
        w=exp.get('wrong')
        # Erratum E15: a digit inside an identifier such as ACP-3 is not the wrong value, and a claim that is marked
        # (unverified) may keep its text, as the statement allows.
        if exp['verdict']=='not_in_corpus' and '(unverified)' in seg.lower(): w=None
        if w and re.search(r'(?<![\w.-])'+re.escape(str(w))+r'(?![\w-]|[.,]\d)',seg): wrong.append(f'C{i}:{w}')
        if exp['verdict']=='contradicted':
            clean_seg=re.sub(r'\[[A-Za-z0-9_-]+\]','',segments[i])
            if not re.search(r'(?<!\d)'+re.escape(str(exp['correct_value']))+r'(?!\d)',clean_seg):
                correct.append(f'C{i}:{exp["correct_value"]}')
    row(rows,'wrong_values','wrong values absent and every contradiction uses its correct value',
        not wrong and not correct,{'wrong':wrong,'missing_correct':correct})
    uncited=[]
    for i,exp in enumerate(key.values(),1):
        if exp['verdict'] in ('supported','contradicted'):
            seg=re.sub(r'\[[A-Za-z0-9_-]+\]','',segments[i]); seg=re.sub(r'\[C\d+\]','',seg)
            if re.search(r'(?<![A-Za-z])\d+(?:\.\d+)?',seg) and not re.search(r'\[[A-Za-z0-9_-]+\]',segments[i]): uncited.append(f'C{i}')
    row(rows,'claim_number_citations','numbers in supported/corrected claim sentences have a citation',bool(corr) and not uncited,uncited)
    out={'task':'s2-claims','rows':rows,'passed':sum(r['status']=='PASS' for r in rows),'total':len(rows)}
    Path(a.out).write_text(json.dumps(out,indent=2)+'\n'); print(f"s2-claims: {out['passed']}/{out['total']} checks passed")
if __name__=='__main__':
    try: main()
    except Exception as e: print('s2-claims: checker failure',e); sys.exit(2)
