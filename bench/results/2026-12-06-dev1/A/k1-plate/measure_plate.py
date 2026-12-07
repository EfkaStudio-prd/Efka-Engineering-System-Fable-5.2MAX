import math, json
from collections import defaultdict

def pairs(path):
    a=open(path).read().splitlines()
    return list(zip(a[0::2], a[1::2]))

def parse(path):
    p=pairs(path); ents=[]; i=0
    while i < len(p):
        if p[i] != ('0','POLYLINE') and p[i] != ('0','CIRCLE'):
            i+=1; continue
        typ=p[i][1]; i+=1
        if typ=='CIRCLE':
            d={}
            while i<len(p) and p[i][0]!='0': d[p[i][0]]=float(p[i][1]) if p[i][0] in ('10','20','40') else p[i][1]; i+=1
            ents.append((typ,d)); continue
        layer=None; verts=[]
        while i<len(p) and p[i] != ('0','SEQEND'):
            if p[i]==('0','VERTEX'):
                i+=1; d={}
                while i<len(p) and p[i][0]!='0':
                    d[p[i][0]] = float(p[i][1]) if p[i][0] in ('10','20','42') else p[i][1]
                    i+=1
                verts.append((d['10'],d['20'],d.get('42',0.0)))
            else:
                if p[i][0]=='8': layer=p[i][1]
                i+=1
        i += (i<len(p))
        ents.append((typ,{'layer':layer,'verts':verts}))
    return ents

def edge_len(a,b,bulge):
    x1,y1=a; x2,y2=b; c=math.hypot(x2-x1,y2-y1)
    if abs(bulge)<1e-12: return c
    theta=4*math.atan(bulge)
    r=c*(1+bulge*bulge)/(4*abs(bulge))
    return abs(theta)*r

def main(path):
    ents=parse(path); by=defaultdict(float); counts=defaultdict(int); pts=[]
    for typ,d in ents:
        if typ=='CIRCLE':
            layer=d.get('8') or d.get('layer')
            # parser stores group 8 as string? CIRCLE d has 8 string
            by[layer]+=2*math.pi*d['40']; counts[layer]+=1
            cx,cy,r=d['10'],d['20'],d['40']; pts += [(cx-r,cy-r),(cx+r,cy+r)]
        else:
            layer=d['layer']; v=d['verts']; counts[layer]+=1
            for j,a in enumerate(v):
                b=v[(j+1)%len(v)]; by[layer]+=edge_len(a[:2],b[:2],a[2]); pts += [(a[0],a[1])]
            # Known extrema from bulged edges are not required for this independent
            # bbox because all extrema are at vertices or cardinal rounded corners;
            # add exact extrema for each circular bulge.
            for j,a in enumerate(v):
                b=v[(j+1)%len(v)]; bul=a[2]
                if abs(bul)<1e-12: continue
                x1,y1=a[:2]; x2,y2=b[:2]; chord=math.hypot(x2-x1,y2-y1)
                theta=4*math.atan(bul); r=chord*(1+bul*bul)/(4*abs(bul))
                mx=(x1+x2)/2; my=(y1+y2)/2
                # center lies on left normal from start for positive bulge
                nx=-(y2-y1)/chord; ny=(x2-x1)/chord
                h=math.sqrt(max(0,r*r-(chord/2)**2)); sign=1 if bul>0 else -1
                cx=mx+sign*nx*h; cy=my+sign*ny*h
                a0=math.atan2(y1-cy,x1-cx); sweep=theta
                for ang in (a0,a0+sweep): pts.append((cx+r*math.cos(ang),cy+r*math.sin(ang)))
                for q in (0,math.pi/2,math.pi,3*math.pi/2):
                    delta=(q-a0)%(2*math.pi) if sweep>=0 else (a0-q)%(2*math.pi)
                    if delta <= abs(sweep)+1e-9: pts.append((cx+r*math.cos(q),cy+r*math.sin(q)))
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    out={'bbox':[min(xs),min(ys),max(xs),max(ys)],'counts':dict(counts),'lengths':dict(by),'entity_total':len(ents)}
    print(json.dumps(out,indent=2,sort_keys=True))
    return out
if __name__=='__main__': main('plate.dxf')
