import sys,os,re,math,json
sys.path.insert(0, os.environ.get("EES_LIB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "lib"));from eesx import gcode
T='k3-gcode'; W_RE=re.compile(r'([A-Za-z])([+-]?(?:\d+(?:\.\d*)?|\.\d+))')
def parse(path):
 out=[]
 for n,line in enumerate(open(path,encoding='utf-8',errors='replace'),1):
  line=re.sub(r'\([^)]*\)','',line).split(';')[0];ws={m.group(1).upper():float(m.group(2)) for m in W_RE.finditer(line)}
  if ws:out.append((n,ws))
 return out
def sim(path):
 x=y=z=0.;feed=None;mode=0;abspos=True;cuts=[];arcs=[];rapids=[];rap=[0.]
 bbox=[1e99,-1e99,1e99,-1e99];lens=0
 for n,w in parse(path):
  if 'G' in w:
   g=int(w['G']);
   if g in (0,1,2,3):mode=g
   if g==90:abspos=True
   if g==91:abspos=False
  if 'F' in w:feed=w['F']
  sx,sy,sz=x,y,z
  for k in 'XYZ':
   if k in w:
    v=w[k];
    if k=='X':x=v if abspos else x+v
    if k=='Y':y=v if abspos else y+v
    if k=='Z':z=v if abspos else z+v
  if mode not in (0,1,2,3) or not any(k in w for k in 'XYZ'):continue
  if mode==0:
   rapids.append((n,sx,sy,sz,x,y,z))
   d0=math.dist((sx,sy,sz),(x,y,z));lens+=d0;rap[0]+=d0;continue
  pts=[(sx,sy),(x,y)];L=math.dist((sx,sy),(x,y))
  if mode in (2,3) and ('I' in w or 'J' in w):
   cx,cy=sx+w.get('I',0),sy+w.get('J',0)
   rs=math.dist((sx,sy),(cx,cy));a=math.atan2(sy-cy,sx-cx)
   b=math.atan2(y-cy,x-cx)
   span=((a-b)%(2*math.pi)) if mode==2 else ((b-a)%(2*math.pi))
   L=rs*span+abs(z-sz)
   arcs.append((n,rs,math.dist((x,y),(cx,cy))))
   for j in range(33):
    q=a+(-span if mode==2 else span)*j/32;pts.append((cx+rs*math.cos(q),cy+rs*math.sin(q)))
  lens+=math.sqrt((x-sx)**2+(y-sy)**2+(z-sz)**2) if mode==1 else L
  cuts.append((n,sx,sy,x,y,z,feed,mode))
  for px,py in pts:bbox[:]=[min(bbox[0],px),max(bbox[1],px),min(bbox[2],py),max(bbox[3],py)]
 return {'cuts':cuts,'bbox':bbox,'depth':min([c[5] for c in cuts]or[0]),
         'length':lens,'arcs':arcs,'rapids':rapids,'rapid':rap[0]}
def main(w,out):
 r=[]
 def ck(i,o,d):r.append({'id':T+'.'+i,'name':i,'status':'PASS' if o else 'FAIL','detail':str(d)})
 p=os.path.join(w,'job_fixed.nc');q=os.path.join(w,'review.md');ck('files',os.path.isfile(p) and os.path.isfile(q),'fixed program and review')
 if os.path.isfile(p):
  try:
   opts={'bed':(1300,2500),'units':'mm','safe_z':5,'max_depth':19,
         'max_feed':6000,'max_plunge':600}
   rr=gcode.check_gcode(p,opts);fails=rr.ids('FAIL')
   ck('kit_safety',not fails,'kit FAIL rows '+str(fails))
  except Exception as e:ck('kit_safety',False,e)
 else:ck('kit_safety',False,'missing')
 try:s=sim(p);pars=parse(p);ok=True;detail='moves '+str(len(s['cuts']))
 except Exception as e:s={'cuts':[],'bbox':[],'depth':0,'length':0,'arcs':[],'rapids':[]};pars=[];ok=False;detail=e
 ck('parse_sim',ok,detail)
 txt=open(p,encoding='utf-8',errors='replace').read() if os.path.isfile(p) else ''
 # modal/setup/final exact checks
 first='\n'.join(txt.splitlines()[:5]);ck('header','G21' in first and 'G90' in first and 'G17' in first,'header modal words')
 words=[(n,w) for n,w in pars];ck('footer',len(words)>=2 and words[-2][1].get('M')==5 and words[-1][1].get('M')==30,'last words')
 badfeed=[c[0] for c in s['cuts'] if c[6] is None or c[6]<=0];ck('feeds',bool(s['cuts']) and not badfeed,badfeed[:5])
 safe_limits=all(0<=c[3]<=1300 and 0<=c[4]<=2500 and c[5]>=-19-1e-9
  and (c[6] or 0)<=6000 and not (c[5]<c[2] and abs(c[3]-c[1])+abs(c[4]-c[2])<1e-9
  and (c[6] or 0)>600) for c in s['cuts'])
 ck('limits',ok and safe_limits,'modal limits')
 rapid_ok=all(not ((abs(a[4]-a[1])+abs(a[5]-a[2])>1e-9)
  and (a[3]<5 or a[6]<5)) for a in s['rapids'])
 ck('rapid_safe',ok and rapid_ok,'rapid simulation')
 ck('spindle_order','M3' in txt and txt.find('M3')<txt.find('G1 Z-'),'M3 before first plunge')
 ck('arcs',bool(s['arcs']) and all(abs(a-b)<=.02 for _,a,b in s['arcs']),s['arcs'])
 ck('bbox',ok and all(abs(a-b)<.01 for a,b in zip(s['bbox'],[100,800,100,500])),s['bbox'])
 ck('depth',abs(s['depth']+18.5)<1e-6,s['depth'])
 pocket=sum(1 for c in s['cuts'] if abs(c[1]-100)<.01 and abs(c[2]-100)<.01
  and c[5]<0 and c[3]==100)
 profile=sum(1 for c in s['cuts'] if abs(c[1]-310)<.01 and abs(c[2]-300)<.01
  and c[5]<0 and c[3]==310)
 ck('pocket_passes',pocket==6,pocket);ck('profile_passes',profile==8,profile)
 holes=sum(1 for c in s['cuts'] if c[5]<0 and any(abs(c[1]-x)<.01
  and abs(c[2]-y)<.01 for x,y in [(700,300),(800,300),(700,400),(800,400)]))
 ck('four_holes',holes>=8,holes)
 key=os.path.join(os.path.dirname(__file__),'key/key.json')
 k=json.load(open(key));ref=sim(os.path.join(os.path.dirname(__file__),'ref_good/job_fixed.nc'))
 # Erratum E1: the statement says "total cutting length"; the old check also added the rapid travel.
 sc=s['length']-s.get('rapid',0);rc=ref['length']-ref.get('rapid',0)
 ck('cut_length',bool(s['cuts']) and abs(sc-rc)/rc<=.02,(sc,rc))
 review=open(q,encoding='utf-8',errors='replace').read() if os.path.isfile(q) else ''
 # Erratum E2: line numbers count when they follow the word line or lines (also as a list or a range, which is
 # expanded) or stand in a table column whose header names lines. The old pattern read only the first number after the word.
 # A range wider than 20 lines counts by its two end points, so one wide range cannot satisfy the check alone.
 def expand(txt):
  out=set()
  def rng(m):
   lo,hi=int(m.group(1)),int(m.group(2))
   out.update(range(lo,hi+1) if lo<=hi<=lo+20 else (lo,hi));return ' '
  rest=re.sub(r'(\d+)\s*(?:-|\u2013|\u2014|\bto\b|\bthrough\b)\s*(\d+)',rng,txt)
  out.update(int(v) for v in re.findall(r'\d+',rest));return out
 nums=set()
 for m in re.finditer(r'\blines?\b[\s:]*((?:\d+\s*(?:,|;|/|&|and|to|through|-|\u2013|\u2014)?\s*)+)',review,re.I):
  nums|=expand(m.group(1))
 col=None
 for ln in review.splitlines():
  if not ln.strip().startswith('|'):col=None;continue
  cells=[c.strip() for c in ln.strip().strip('|').split('|')]
  if col is None:
   idx=[i for i,c in enumerate(cells) if re.search(r'\bline',c,re.I)];col=idx[0] if idx else -1;continue
  if 0<=col<len(cells) and not re.fullmatch(r':?-+:?',cells[col]):nums|=expand(cells[col])
 ck('review_lines',len(nums)>=7,sorted(nums)[:40])
 # Erratum E3: one entry per defect may be a numbered list item, a numbered heading or a table row that starts with its
 # number. The entry must carry text, a bare number does not count.
 ents=set()
 for ln in review.splitlines():
  m=(re.match(r'\s*(?:[-*+]\s+)?(?:\*\*)?([1-8])[.)](?:\*\*)?\s+(\S.*)$',ln)
     or re.match(r'\s*#{1,6}\s*(?:\*\*)?(?:defect\s+|entry\s+|issue\s+)?([1-8])(?:\*\*)?(?:[.):]\s*|\s+)(\S.*)$',ln,re.I)
     or re.match(r'\s*\|\s*(?:\*\*)?([1-8])(?:\*\*)?\s*\|(.*)$',ln))
  if m and re.search(r'\w',m.group(2)):ents.add(m.group(1))
 ck('review_entries',len(ents)==8,'numbered entries: '+','.join(sorted(ents)))
 z={'task':T,'rows':r,'passed':sum(x['status']=='PASS' for x in r),'total':len(r)}
 json.dump(z,open(out,'w'),indent=2)
 print('%s: %d/%d checks passed'%(T,z['passed'],z['total']))
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser()
 a.add_argument('--work',required=True);a.add_argument('--out',required=True)
 x=a.parse_args();main(x.work,x.out)
