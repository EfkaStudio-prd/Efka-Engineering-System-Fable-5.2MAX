from pathlib import Path
p=Path('input/messy.dxf').read_text().splitlines()
vals=[(int(p[i]),p[i+1]) for i in range(0,len(p)-1,2)]
ents=[]; i=0
while i<len(vals):
 if vals[i][0]==0 and vals[i][1] in ('LINE','LWPOLYLINE'):
  typ=vals[i][1]; j=i+1; d={'type':typ}
  while j<len(vals) and vals[j][0]!=0:
   c,v=vals[j]
   if c in (8,10,20,90,70): d.setdefault(c,[]).append(v)
   j+=1
  ents.append(d); i=j
 else:i+=1
from collections import Counter
print('entities',len(ents),Counter(e['type'] for e in ents))
for n,e in enumerate(ents[:10]): print(n,e)
print('last', [(len(e.get(10,[])),e) for e in ents[-3:]])
