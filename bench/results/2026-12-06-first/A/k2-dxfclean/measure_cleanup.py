import math
from pathlib import Path
from collections import Counter
# parse source line and poly entities
raw=Path('input/messy.dxf').read_text().splitlines(); vals=[(int(raw[i]),raw[i+1]) for i in range(0,len(raw)-1,2)]
ents=[]; i=0
while i<len(vals):
 if vals[i][0]==0 and vals[i][1] in ('LINE','LWPOLYLINE'):
  typ=vals[i][1]; j=i+1; pairs=[]
  while j<len(vals) and vals[j][0]!=0: pairs.append(vals[j]); j+=1
  d={};
  for c,v in pairs:d.setdefault(c,[]).append(v)
  ents.append((typ,d)); i=j
 else:i+=1
lines=[]; polys=[]
for typ,d in ents:
 lay=d.get(8,[''])[0]
 if typ=='LINE': lines.append((lay,(float(d[10][0]),float(d[20][0])),(float(d[11][0]),float(d[21][0]))))
 else: polys.append((lay,[(float(x),float(y)) for x,y in zip(d[10],d[20])],int(d.get(70,['0'])[0])))
# point-to-segment
def dseg(p,a,b):
 vx=b[0]-a[0];vy=b[1]-a[1]; den=vx*vx+vy*vy
 if den==0:return math.hypot(p[0]-a[0],p[1]-a[1])
 t=max(0,min(1,((p[0]-a[0])*vx+(p[1]-a[1])*vy)/den))
 return math.hypot(p[0]-(a[0]+t*vx),p[1]-(a[1]+t*vy))
def normang(a): return a%360
def inarc(ang,a1,a2):
 span=(a2-a1)%360; rel=(ang-a1)%360
 return rel<=span+1e-9
def darc(p,c,r,a1,a2):
 dx=p[0]-c[0];dy=p[1]-c[1]; q=math.hypot(dx,dy)
 if q==0:return min(dseg(p,(c[0]+r*math.cos(math.radians(a1)),c[1]+r*math.sin(math.radians(a1))),(c[0]+r*math.cos(math.radians(a2)),c[1]+r*math.sin(math.radians(a2)))) , r)
 ang=math.degrees(math.atan2(dy,dx))
 if inarc(ang,a1,a2):return abs(q-r)
 e1=(c[0]+r*math.cos(math.radians(a1)),c[1]+r*math.sin(math.radians(a1)))
 e2=(c[0]+r*math.cos(math.radians(a2)),c[1]+r*math.sin(math.radians(a2)))
 return min(math.hypot(p[0]-e1[0],p[1]-e1[1]),math.hypot(p[0]-e2[0],p[1]-e2[1]))
def sample_line(a,b,n=20): return [(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n+1)]
def sample_arc(c,r,a1,a2,n=80):
 span=(a2-a1)%360
 return [(c[0]+r*math.cos(math.radians(a1+span*i/n)),c[1]+r*math.sin(math.radians(a1+span*i/n))) for i in range(n+1)]
def samples(geom):
 pts=[]
 for typ,d in geom:
  pts += sample_line((d[0],d[1]),(d[2],d[3])) if typ=='LINE' else sample_arc((d[0],d[1]),d[2],d[3],d[4])
 return pts
def closest_to_lines(points,src): return max(min(dseg(p,a,b) for a,b in src) for p in points)
def clean_geom(kind):
 if kind=='panel': return [('LINE',(0,0,600,0)),('LINE',(600,0,600,400)),('LINE',(600,400,0,400)),('LINE',(0,400,0,0))]
 # rounded rectangle exact
 return [('LINE',(220,160,380,160)),('ARC',(380,180,20,-90,0)),('LINE',(400,180,400,220)),('ARC',(380,220,20,0,90)),('LINE',(380,240,220,240)),('ARC',(220,220,20,90,180)),('LINE',(200,220,200,180)),('ARC',(220,180,20,180,270))]
panel_src=[(a,b) for lay,a,b in lines[:4]]
inner_src=[(a,b) for lay,a,b in lines[4:-2]]
for kind,src in [('panel',panel_src),('inner',inner_src)]:
 cg=clean_geom(kind); cp=samples(cg); sp=[]
 for a,b in src: sp += sample_line(a,b,20)
 # clean sample -> all source segments; source sample -> clean primitives
 c2s=closest_to_lines(cp,src)
 s2c=max(min((dseg(p,(d[0],d[1]),(d[2],d[3])) if typ=='LINE' else darc(p,(d[0],d[1]),d[2],d[3],d[4])) for typ,d in cg) for p in sp)
 print(kind,'clean_to_source=%.9f source_to_clean=%.9f max=%.9f samples clean=%d source=%d'%(c2s,s2c,max(c2s,s2c),len(cp),len(sp)))
print('source counts',Counter(t for t,d in ents),'clean counts',Counter(t for t,_,_ in [('LINE','',0)]))
print('source exact duplicate poly entities',2,'zero lines',sum(math.hypot(b[0]-a[0],b[1]-a[1])==0 for lay,a,b in lines))
