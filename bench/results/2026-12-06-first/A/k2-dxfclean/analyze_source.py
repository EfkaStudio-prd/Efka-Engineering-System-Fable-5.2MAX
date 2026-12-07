from pathlib import Path
from collections import Counter
raw=Path('input/messy.dxf').read_text().splitlines(); vals=[(int(raw[i]),raw[i+1]) for i in range(0,len(raw)-1,2)]
ents=[]; i=0
while i<len(vals):
 if vals[i][0]==0 and vals[i][1] in ('LINE','LWPOLYLINE'):
  typ=vals[i][1]; j=i+1; pairs=[]
  while j<len(vals) and vals[j][0]!=0: pairs.append(vals[j]); j+=1
  d={'type':typ,'pairs':pairs}; ents.append(d); i=j
 else:i+=1
lines=[]; polys=[]
for e in ents:
 d={};
 for c,v in e['pairs']: d.setdefault(c,[]).append(v)
 if e['type']=='LINE': lines.append((d.get(8,[''])[0], tuple(map(float,(d.get(10,['0'])[0],d.get(20,['0'])[0]))),tuple(map(float,(d.get(11,['0'])[0],d.get(21,['0'])[0])))))
 else: polys.append((d.get(8,[''])[0],list(zip(map(float,d.get(10,[])),map(float,d.get(20,[])))),d.get(70,['0'])[0]))
print('line count',len(lines),'poly count',len(polys))
print('layers',Counter([x[0] for x in lines]+[x[0] for x in polys]))
print('first lines',lines[:6]); print('last lines',lines[-6:])
for i,(lay,pts,closed) in enumerate(polys): print('poly',i,'layer',lay,'n',len(pts),'closed',closed,'bbox',min(x for x,y in pts),max(x for x,y in pts),min(y for x,y in pts),max(y for x,y in pts))
for i,L in enumerate(lines):
 lay,a,b=L
 if i<4 or i>=len(lines)-2: continue
 if not (190<=min(a[0],b[0])<=410 and 190<=max(a[0],b[0])<=410 and 150<=min(a[1],b[1])<=250 and 150<=max(a[1],b[1])<=250):
  print('non-inner',i,L)
print('inner candidate count',sum(1 for i,L in enumerate(lines[4:-2],4) if 190<=min(L[1][0],L[2][0])<=410 and 190<=max(L[1][0],L[2][0])<=410 and 150<=min(L[1][1],L[2][1])<=250 and 150<=max(L[1][1],L[2][1])<=250))
