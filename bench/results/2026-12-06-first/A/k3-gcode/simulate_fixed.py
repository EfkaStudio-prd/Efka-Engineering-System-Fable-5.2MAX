import math,re
from pathlib import Path
lines=Path('job_fixed.nc').read_text().splitlines()
x=y=0.0; z=0.0; abs_mode=True; motion=None; feed=None
moves=[]; plunge_depths=[]; pocket_xy=[]; profile_xy=[]; holes=[]
for lineno,line in enumerate(lines,1):
    toks=re.findall(r'([A-Z])\s*([-+]?\d*\.?\d+)',line.upper())
    if not toks: continue
    d={k:float(v) for k,v in toks if k not in ('G','M','T','S','F','I','J')}
    gs=[int(float(v)) for k,v in toks if k=='G']
    if 20 in gs: pass
    if 90 in gs: abs_mode=True
    if 91 in gs: abs_mode=False
    for g in gs:
        if g in (0,1,2,3): motion=g
    old=(x,y,z)
    # G-code words are modal; update target axes.
    nx=x; ny=y; nz=z
    if 'X' in d: nx=d['X'] if abs_mode else x+d['X']
    if 'Y' in d: ny=d['Y'] if abs_mode else y+d['Y']
    if 'Z' in d: nz=d['Z'] if abs_mode else z+d['Z']
    if 'F' in dict(toks): feed=float(dict(toks)['F'])
    if motion in (0,1,2,3) and (nx,ny,nz)!=old:
        moves.append((lineno,motion,old,(nx,ny,nz),float(dict(toks)['I']) if 'I' in dict(toks) else 0,float(dict(toks)['J']) if 'J' in dict(toks) else 0,feed))
        if motion==1 and nx==x and ny==y and nz<z: plunge_depths.append((lineno,nx,ny,nz))
        if motion in (1,2,3) and (nx!=x or ny!=y):
            if 99.9<=min(x,nx) and max(x,nx)<=200.1 and 99.9<=min(y,ny) and max(y,ny)<=160.1: pocket_xy.append((lineno,motion,old,(nx,ny,nz)))
            if min(x,nx)>=299.9 and max(x,nx)<=600.1 and min(y,ny)>=299.9 and max(y,ny)<=500.1: profile_xy.append((lineno,motion,old,(nx,ny,nz)))
            if (x,y) in [(700,300),(800,300),(700,400),(800,400)] or (nx,ny) in [(700,300),(800,300),(700,400),(800,400)]: holes.append((lineno,old,(nx,ny,nz)))
    x,y,z=nx,ny,nz

def move_len(m):
    ln,mo,o,e,I,J,F=m; x0,y0,z0=o; x1,y1,z1=e
    if mo==1:
        return math.dist(o,e)
    cx=x0+I; cy=y0+J; r=math.hypot(x0-cx,y0-cy); r2=math.hypot(x1-cx,y1-cy)
    a0=math.atan2(y0-cy,x0-cx); a1=math.atan2(y1-cy,x1-cx)
    sweep=(a1-a0)%(2*math.pi) if mo==3 else (a0-a1)%(2*math.pi)
    return r*sweep + abs(z1-z0)
cut=[m for m in moves if m[1] in (1,2,3)]
print('cutting moves',len(cut),'cut length mm',sum(move_len(m) for m in cut))
print('plunge depths',plunge_depths)
print('pocket XY moves',len(pocket_xy),'profile XY moves',len(profile_xy))
print('pocket passes',len([p for p in plunge_depths if 99.9<=p[1]<=100.1 and 99.9<=p[2]<=100.1]))
print('profile passes',len([p for p in plunge_depths if 309.9<=p[1]<=310.1 and 299.9<=p[2]<=300.1]))
# sample exact arc extents for cutting moves and endpoints for lines
pts=[]
for m in cut:
 ln,mo,o,e,I,J,F=m; pts += [(o[0],o[1]),(e[0],e[1])]
 if mo in (2,3):
  cx=o[0]+I;cy=o[1]+J;r=math.hypot(o[0]-cx,o[1]-cy)
  a0=math.atan2(o[1]-cy,o[0]-cx); a1=math.atan2(e[1]-cy,e[0]-cx)
  sweep=(a1-a0)%(2*math.pi) if mo==3 else (a0-a1)%(2*math.pi)
  for i in range(1,101):
   a=a0+(sweep*i/100)*(1 if mo==3 else -1);pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
print('cut XY bbox',min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts))
print('deepest',min(m[3][2] for m in cut),'max feed',max(m[6] for m in cut),'plunge max',max(m[6] for m in cut if m[3][0]==m[2][0] and m[3][1]==m[2][1] and m[3][2]!=m[2][2]))
ref=6*(2*(100+60))+8*(2*(300-20)+2*(200-20)+2*math.pi*10)+4*(5+18.5+0) # note vertical reference adjusted below
# Exact path reference matching fixed traversal: pocket vertical 51; profile vertical sum; holes 94
profile_depths=[2.312,4.625,6.938,9.25,11.56,13.88,16.19,18.5]
ref=6*320+8*(2*(300-20)+2*(200-20)+2*math.pi*10)+51+sum(5+d for d in profile_depths)+4*23.5
print('reference total',ref,'difference pct',100*(sum(move_len(m) for m in cut)-ref)/ref)
