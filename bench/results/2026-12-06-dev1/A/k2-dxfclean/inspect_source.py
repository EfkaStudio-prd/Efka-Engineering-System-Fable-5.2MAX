from collections import Counter,defaultdict
import math
p=open('input/messy.dxf').read().splitlines(); pairs=list(zip(p[0::2],p[1::2])); i=0; ents=[]
while i<len(pairs):
    if pairs[i][0]!='0': i+=1; continue
    typ=pairs[i][1]; i+=1
    if typ in ('ENDSEC','EOF'): continue
    d={}; verts=[]
    while i<len(pairs) and pairs[i][0]!='0':
        g,v=pairs[i]
        if typ=='LWPOLYLINE' and g in ('10','20'): pass
        if g=='8': d['layer']=v
        if typ=='LINE' and g in ('10','20','11','21'): d[g]=float(v)
        if typ=='LWPOLYLINE' and g=='10': verts.append([float(v),None])
        elif typ=='LWPOLYLINE' and g=='20' and verts: verts[-1][1]=float(v)
        i+=1
    if typ=='LWPOLYLINE': d['verts']=verts
    ents.append((typ,d))
print('counts',Counter(t for t,d in ents)); print('layers',Counter(d.get('layer') for t,d in ents))
for n,(t,d) in enumerate(ents):
    if t=='LINE': print(n,t,d)
    elif t=='LWPOLYLINE':
        vs=d['verts']; cx=sum(x for x,y in vs)/len(vs); cy=sum(y for x,y in vs)/len(vs); rs=[math.hypot(x-cx,y-cy) for x,y in vs]
        print(n,t,'layer',d['layer'],'n',len(vs),'bbox',min(x for x,y in vs),min(y for x,y in vs),max(x for x,y in vs),max(y for x,y in vs),'centroid',cx,cy,'rmean',sum(rs)/len(rs),'rminmax',min(rs),max(rs))
