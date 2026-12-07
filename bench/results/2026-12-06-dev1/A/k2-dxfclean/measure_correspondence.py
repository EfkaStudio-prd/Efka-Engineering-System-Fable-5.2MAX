import math, json

def read_pairs(path):
    s=open(path).read().splitlines(); return list(zip(s[0::2],s[1::2]))

def parse(path):
    p=read_pairs(path); i=0; out=[]
    while i<len(p):
        if p[i][0]!='0': i+=1; continue
        typ=p[i][1]; i+=1
        if typ in ('SECTION','ENDSEC','EOF','TABLE','ENDTAB','LAYER','LTYPE','VERTEX','SEQEND'): continue
        d={}; verts=[]
        while i<len(p) and p[i][0]!='0':
            g,v=p[i]
            if g=='8': d['layer']=v
            elif typ=='LINE' and g in ('10','20','11','21'): d[g]=float(v)
            elif typ=='CIRCLE' and g in ('10','20','40'): d[g]=float(v)
            elif typ=='ARC' and g in ('10','20','40','50','51'): d[g]=float(v)
            elif typ=='LWPOLYLINE' and g=='10': verts.append([float(v),None])
            elif typ=='LWPOLYLINE' and g=='20' and verts: verts[-1][1]=float(v)
            i+=1
        if typ=='LWPOLYLINE': d['verts']=verts
        if typ in ('LINE','LWPOLYLINE','CIRCLE','ARC'): out.append((typ,d))
    return out

def dist_seg(p,a,b):
    x,y=p; x1,y1=a; dx=b[0]-x1; dy=b[1]-y1; den=dx*dx+dy*dy
    if den==0: return math.hypot(x-x1,y-y1)
    t=max(0,min(1,((x-x1)*dx+(y-y1)*dy)/den)); return math.hypot(x-(x1+t*dx),y-(y1+t*dy))

def angle_on(a,s,e):
    # all clean arcs are positive CCW and under 180 deg
    tw=2*math.pi; return ((a-s)%tw) <= ((e-s)%tw)+1e-10

def dist_arc(p,d):
    cx,cy,r=d['10'],d['20'],d['40']; x,y=p
    ang=math.atan2(y-cy,x-cx); s=math.radians(d['50']); e=math.radians(d['51'])
    if angle_on(ang,s,e): return abs(math.hypot(x-cx,y-cy)-r)
    a=(cx+r*math.cos(s),cy+r*math.sin(s)); b=(cx+r*math.cos(e),cy+r*math.sin(e))
    return min(math.hypot(x-a[0],y-a[1]),math.hypot(x-b[0],y-b[1]))

def dist_circle(p,d): return abs(math.hypot(p[0]-d['10'],p[1]-d['20'])-d['40'])

def sample_line(d,n=12):
    a=(d['10'],d['20']); b=(d['11'],d['21']); return [(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n+1)]
def sample_poly(d,n=4):
    v=d['verts']; out=[]
    for j,a in enumerate(v):
        b=v[(j+1)%len(v)]
        for i in range(n): out.append((a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n))
    return out
def sample_arc(d,n=24):
    s=math.radians(d['50']); e=math.radians(d['51']);
    # expected positive, account if wrapping
    sweep=(e-s)%(2*math.pi)
    return [(d['10']+d['40']*math.cos(s+sweep*i/n), d['20']+d['40']*math.sin(s+sweep*i/n)) for i in range(n+1)]
def sample_circle(d,n=96): return [(d['10']+d['40']*math.cos(2*math.pi*i/n),d['20']+d['40']*math.sin(2*math.pi*i/n)) for i in range(n)]

def source_segments(src):
    seg=[]
    for t,d in src:
        if d.get('layer')!='0': continue
        if t=='LINE':
            a=(d['10'],d['20']); b=(d['11'],d['21'])
            if math.hypot(b[0]-a[0],b[1]-a[1])>1e-12: seg.append((a,b))
        elif t=='LWPOLYLINE':
            v=d['verts']
            for j,a in enumerate(v): seg.append(((a[0],a[1]),(v[(j+1)%len(v)][0],v[(j+1)%len(v)][1])))
    return seg

def clean_prims(cln): return [(t,d) for t,d in cln if d.get('layer') in ('OUTLINE','CUT','HOLES')]
def dclean(p,prims):
    z=[]
    for t,d in prims:
        if t=='LINE': z.append(dist_seg(p,(d['10'],d['20']),(d['11'],d['21'])))
        elif t=='ARC': z.append(dist_arc(p,d))
        elif t=='CIRCLE': z.append(dist_circle(p,d))
    return min(z)

def main():
    src=parse('input/messy.dxf'); cln=parse('clean.dxf'); ss=source_segments(src); cp=clean_prims(cln)
    # source samples use source segments, omitting the known zero-length and Defpoints stray.
    sp=[]
    for a,b in ss:
        for i in range(5): sp.append((a[0]+(b[0]-a[0])*i/4,a[1]+(b[1]-a[1])*i/4))
    # clean samples cover every output primitive.
    cpts=[]
    for t,d in cp:
        cpts += sample_line(d) if t=='LINE' else sample_arc(d) if t=='ARC' else sample_circle(d)
    # source distance to clean and clean distance to source segments
    d_sc=[dclean(p,cp) for p in sp]
    d_cs=[min(dist_seg(p,a,b) for a,b in ss) for p in cpts]
    o={'source_entities':len(src),'source_segment_count':len(ss),'source_sample_count':len(sp),'clean_sample_count':len(cpts),'source_to_clean_max':max(d_sc),'clean_to_source_max':max(d_cs),'source_to_clean_mean':sum(d_sc)/len(d_sc),'clean_to_source_mean':sum(d_cs)/len(d_cs)}
    print(json.dumps(o,indent=2,sort_keys=True))
if __name__=='__main__': main()
