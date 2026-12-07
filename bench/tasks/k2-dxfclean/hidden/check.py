import sys,os,math,re,json
sys.path.insert(0, os.environ.get("EES_LIB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "lib"));from eesx import dxf
T='k2-dxfclean'
def main(w,out):
 r=[]
 def ck(i,o,d):r.append({'id':T+'.'+i,'name':i,'status':'PASS' if o else 'FAIL','detail':str(d)})
 p=os.path.join(w,'clean.dxf')
 s=os.path.join(w,'input','messy.dxf')
 q=os.path.join(w,'clean_report.md')
 ck('files',all(os.path.isfile(x) for x in [p,s,q]),'three files')
 d=dxf.parse_dxf(p) if os.path.isfile(p) else None
 src=dxf.parse_dxf(s) if os.path.isfile(s) else None
 es=d.entities if d and not d.error else []
 ss=src.entities if src and not src.error else []
 ck('parse',bool(d and not d.error),'clean DXF parse')
 ck('units',bool(d and d.headers.get('$INSUNITS')=='4'),getattr(d,'headers',{}).get('$INSUNITS'))
 layers=sorted(set(e.get('layer') for e in es));ck('layers',layers==['CUT','HOLES','OUTLINE'],layers)
 types={};lc={}
 for e in es:types[e['type']]=types.get(e['type'],0)+1;lc[e['layer']]=lc.get(e['layer'],0)+1
 ck('counts',types=={'LINE':8,'ARC':4,'CIRCLE':6},types);ck('layer_counts',lc=={'OUTLINE':4,'HOLES':6,'CUT':8},lc)
 cir=[e for e in es if e['type']=='CIRCLE']
 want=sorted([(40,40,3),(560,40,3),(560,360,3),(40,360,3),(300,40,3),(300,360,3)])
 got=sorted((e['cx'],e['cy'],e['r']) for e in cir)
 ck('holes',len(cir)==6 and all(math.dist(a,b)<=.05 for a,b in zip(got,want)),got)
 ck('entities_allowed',bool(es) and bool(es) and all(e['type'] in ('LINE','ARC','CIRCLE') for e in es),'only basic entities')
 def ep(e):
  if e['type']=='LINE':return [(e['x1'],e['y1']),(e['x2'],e['y2'])]
  if e['type']=='ARC':
   return [(e['cx']+e['r']*math.cos(math.radians(e['start'])),
            e['cy']+e['r']*math.sin(math.radians(e['start']))),
           (e['cx']+e['r']*math.cos(math.radians(e['end'])),
            e['cy']+e['r']*math.sin(math.radians(e['end'])))]
  return []
 def closed(layer):
  a=sum((ep(e) for e in es if e['layer']==layer),[]);return bool(a) and all(sum(math.dist(x,y)<=.01 for y in a)==2 for x in a)
 ck('panel_closed',closed('OUTLINE'),'endpoint graph');ck('cut_closed',closed('CUT'),'endpoint graph')
 ar=[e for e in es if e['layer']=='CUT' and e['type']=='ARC']
 ck('corner_arcs',len(ar)==4 and all(abs(e['r']-20)<=.1 for e in ar),[(e['r'],e['start'],e['end']) for e in ar])
 def ln(e):return math.hypot(e['x2']-e['x1'],e['y2']-e['y1']) if e['type']=='LINE' else 0
 sig={(e['type'],tuple(round(e.get(k,0),5) for k in ('x1','y1','x2','y2','cx','cy','r','start','end'))) for e in es}
 ck('no_duplicates',bool(es) and len(sig)==len(es),'unique signatures')
 ck('no_zero',bool(es) and all(ln(e)>1e-8 for e in es if e['type']=='LINE' ) and all(e.get('r',1)>0 for e in es),'positive geometry')
 ck('no_short',bool(es) and all(ln(e)>=.3 for e in es if e['type']=='LINE'),'minimum straight length')
 ck('defpoints_gone',bool(es) and not any(e.get('layer')=='Defpoints' for e in es),'layers')
 # distances to source / clean: primitive distance, arcs sampled densely
 def segdist(p,a,b):
  dx,dy=b[0]-a[0],b[1]-a[1];t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy or 1);t=max(0,min(1,t));return math.dist(p,(a[0]+t*dx,a[1]+t*dy))
 source_segs=[]
 for e in ss:
  if e['type']=='LINE' and e.get('layer')!='Defpoints' and math.hypot(e['x2']-e['x1'],e['y2']-e['y1'])>1e-8:
   source_segs.append(((e['x1'],e['y1']),(e['x2'],e['y2'])))
 clean_segs=[]
 for e in es:
  if e['type']=='LINE':clean_segs.append(((e['x1'],e['y1']),(e['x2'],e['y2'])))
  elif e['type']=='ARC':
   n=30;pts=[];sw=(e['end']-e['start'])%360
   for i in range(n+1):
    a=math.radians(e['start']+sw*i/n);pts.append((e['cx']+e['r']*math.cos(a),e['cy']+e['r']*math.sin(a)))
   clean_segs += list(zip(pts,pts[1:]))
 def samples(segs):
  return [p for a,b in segs for p in (a,b,((a[0]+b[0])/2,(a[1]+b[1])/2))]
 a=max((min(segdist(p,x,y) for x,y in source_segs) for p in samples(clean_segs)),default=999)
 b=max((min(segdist(p,x,y) for x,y in clean_segs) for p in samples(source_segs)),default=999)
 ck('source_closeness',max(a,b)<=.1,'clean-to-source %.4f, source-to-clean %.4f'%(a,b))
 txt=open(q,encoding='utf-8',errors='replace').read() if os.path.isfile(q) else '';nums=re.findall(r'(?<![A-Za-z])\d+(?:\.\d+)?',txt)
 ck('report_counts',('330' in txt and '18' in txt),'before/after text')
 ck('report_duplicates',bool(re.search(r'Duplicate[^\n]*2',txt,re.I)),'duplicates field')
 # Erratum E6: the count may be written as 1 or as one, before or after the words zero-length, but it must be the
 # value of that field: no other digit, full stop or semicolon may stand between the label and the value.
 zero_ok=bool(re.search(r'\b(?:1|one)\b\s+zero[- ]length|zero[- ]length[^\n\d.;]{0,40}?\b(?:1|one)\b(?!\s*(?:hundred|thousand|dozen)|[.,]?\d)',txt,re.I))
 ck('report_zero',zero_ok,'zero field')
 # Erratum E5: the first number after the phrase, not the last number on the line; largest or maximum, shift or correction.
 shift=-1
 for m in re.finditer(r'(?:largest|maximum|max\.?)\s[^\n|]{0,40}?(?:shift|correction|deviation|displacement)[^\n\d]{0,60}?(\d+\.\d+)',txt,re.I):
  shift=float(m.group(1));break
 ck('report_shift',abs(shift-.03)<=.02,shift)
 z={'task':T,'rows':r,'passed':sum(x['status']=='PASS' for x in r),'total':len(r)}
 json.dump(z,open(out,'w'),indent=2)
 print('%s: %d/%d checks passed'%(T,z['passed'],z['total']))
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser()
 a.add_argument('--work',required=True);a.add_argument('--out',required=True)
 x=a.parse_args();main(x.work,x.out)
