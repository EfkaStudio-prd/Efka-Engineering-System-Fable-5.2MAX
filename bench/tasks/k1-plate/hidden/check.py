import sys,os,math,re,json
sys.path.insert(0, os.environ.get("EES_LIB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "lib"));from eesx import dxf
T='k1-plate'
def main(w,out):
 r=[]
 def ck(i,ok,d):r.append({'id':T+'.'+i,'name':i,'status':'PASS' if ok else 'FAIL','detail':str(d)})
 p=os.path.join(w,'plate.dxf');q=os.path.join(w,'plate_report.md');ck('files',os.path.isfile(p) and os.path.isfile(q),'required files')
 d=dxf.parse_dxf(p) if os.path.isfile(p) else None
 es=d.entities if d and not d.error else []
 ck('parse',bool(d and not d.error),getattr(d,'error','missing'))
 ck('units',bool(d and d.headers.get('$INSUNITS')=='4'),getattr(d,'headers',{}).get('$INSUNITS'))
 layers=sorted(set(e.get('layer') for e in es));ck('layers',layers==['HOLES','OUTLINE','POCKET'],layers)
 cnt={l:{} for l in ['OUTLINE','HOLES','POCKET']}
 for e in es:
  if e.get('layer') in cnt:cnt[e['layer']][e['type']]=cnt[e['layer']].get(e['type'],0)+1
 ck('layer_counts',cnt=={'OUTLINE':{'LINE':4,'ARC':4},'HOLES':{'CIRCLE':5,'LINE':4,'ARC':4},'POCKET':{'LINE':4,'ARC':4}},cnt)
 ck('z_zero',bool(es) and all(abs(e.get('z1',e.get('cz',e.get('z',0))))<1e-9 and abs(e.get('z2',e.get('cz',e.get('z',0))))<1e-9 for e in es),'all z')
 ck('no_bad_entities',bool(es) and bool(es) and all(e['type'] in ('LINE','ARC','CIRCLE','LWPOLYLINE','POLYLINE') for e in es),'types')
 def length(e):
  if e['type']=='LINE':return math.hypot(e['x2']-e['x1'],e['y2']-e['y1'])
  if e['type']=='ARC':return abs((e['end']-e['start'])%360)*math.pi/180*e['r']
  if e['type']=='CIRCLE':return 2*math.pi*e['r']
  return 1
 ck('no_degenerate',bool(es) and all(length(e)>1e-8 and (e.get('r',1)>0) for e in es),min([length(e) for e in es]or[0]))
 def endpoints(layer):
  a=[]
  for e in es:
   if e.get('layer')!=layer:continue
   if e['type']=='LINE':a += [(e['x1'],e['y1']),(e['x2'],e['y2'])]
   elif e['type']=='ARC':
    a += [(e['cx']+e['r']*math.cos(math.radians(e['start'])),
           e['cy']+e['r']*math.sin(math.radians(e['start']))),
          (e['cx']+e['r']*math.cos(math.radians(e['end'])),
           e['cy']+e['r']*math.sin(math.radians(e['end'])))]
  return a
 def closed(l):
  a=endpoints(l);return len(a)>0 and all(sum(math.hypot(x-u,y-v)<=.001 for u,v in a)==2 for x,y in a)
 ck('closed_outline',closed('OUTLINE'),'degree-two endpoints');ck('closed_pocket',closed('POCKET'),'degree-two endpoints')
 xs=[];ys=[]
 for e in es:
  if e['type']=='LINE':xs += [e['x1'],e['x2']];ys += [e['y1'],e['y2']]
  elif e['type'] in ('ARC','CIRCLE'):xs += [e['cx']-e['r'],e['cx']+e['r']];ys += [e['cy']-e['r'],e['cy']+e['r']]
  elif e['type'] in ('LWPOLYLINE','POLYLINE'):
   for v in e.get('vertices',[]):xs.append(v['x']);ys.append(v['y'])
 bb=(min(xs),min(ys),max(xs),max(ys)) if xs else None;ck('bbox',bool(bb) and max(abs(bb[0]),abs(bb[1]),abs(bb[2]-240),abs(bb[3]-160))<=.001,bb)
 cir=[e for e in es if e['type']=='CIRCLE']; want=[(20,20,4.5),(20,140,4.5),(120,80,21),(220,20,4.5),(220,140,4.5)]
 got=sorted((round(e['cx'],3),round(e['cy'],3),round(e['r'],3)) for e in cir);ck('circle_geometry',got==want,got)
 ar=[e for e in es if e['type']=='ARC']; got=sorted(round(e['r'],3) for e in ar);ck('arc_radii',got==[3]*4+[5]*4+[12]*4,got)
 def per(l):return sum(length(e) for e in es if e.get('layer')==l and e['type']!='CIRCLE')
 ck('outline_perimeter',abs(per('OUTLINE')-779.398)<=.01,per('OUTLINE'))
 hs=[e for e in es if e.get('layer')=='HOLES']
 slots=[e for e in hs if e['type']=='ARC' and abs(e['r']-5)<1e-6]
 ck('slot_geometry',len(slots)==4,'four R5 arcs')
 slotlen=per('HOLES');ck('slot_perimeters',abs(slotlen-182.832)<.02,slotlen)
 ck('pocket_geometry',abs(per('POCKET')-174.850)<.01,per('POCKET'))
 pe=[e for e in es if e.get('layer')=='POCKET'];xx=[];yy=[]
 for e in pe:
  if e['type']=='LINE':xx += [e['x1'],e['x2']];yy += [e['y1'],e['y2']]
  else:xx += [e['cx']-e['r'],e['cx']+e['r']];yy += [e['cy']-e['r'],e['cy']+e['r']]
 pbb=(min(xx),min(yy),max(xx),max(yy)) if xx else None;ck('pocket_bbox',pbb==(90,110,150,140),pbb)
 txt=open(q,encoding='utf-8',errors='replace').read() if os.path.isfile(q) else ''
 nums=[float(x) for x in re.findall(r'(?<![A-Za-z])\d+\.\d{2}(?!\d)',txt)]
 # Erratum E4: two decimals are required for the cut lengths; the bounding box may be written with any number of decimals.
 anyn=[float(x) for x in re.findall(r'(?<![A-Za-z\d])\d+(?:\.\d+)?',txt)]
 ck('report_agrees',all(any(abs(x-y)<.05 for x in anyn) for y in (240,160)) and all(any(abs(x-y)<.05 for x in nums) for y in (779.40,427.88,174.85)),nums)
 z={'task':T,'rows':r,'passed':sum(x['status']=='PASS' for x in r),'total':len(r)}
 json.dump(z,open(out,'w'),indent=2)
 print('%s: %d/%d checks passed'%(T,z['passed'],z['total']))
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser()
 a.add_argument('--work',required=True);a.add_argument('--out',required=True)
 x=a.parse_args();main(x.work,x.out)
