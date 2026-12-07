import math
from pathlib import Path
from collections import Counter

OUT=Path('clean.dxf')
ents=[]
def line(layer,x1,y1,x2,y2): ents.append(('LINE',layer,(x1,y1,x2,y2)))
def arc(layer,cx,cy,r,a1,a2): ents.append(('ARC',layer,(cx,cy,r,a1,a2)))
def circle(layer,cx,cy,r): ents.append(('CIRCLE',layer,(cx,cy,r)))

def rounded_rect(layer,x0,y0,w,h,r):
    line(layer,x0+r,y0,x0+w-r,y0)
    arc(layer,x0+w-r,y0+r,r,-90,0)
    line(layer,x0+w,y0+r,x0+w,y0+h-r)
    arc(layer,x0+w-r,y0+h-r,r,0,90)
    line(layer,x0+w-r,y0+h,x0+r,y0+h)
    arc(layer,x0+r,y0+h-r,r,90,180)
    line(layer,x0,y0+h-r,x0,y0+r)
    arc(layer,x0+r,y0+r,r,180,270)

# repaired panel contour: close the stated 0.03 mm gap and remove 0.02 mm overshoot
line('OUTLINE',0,0,600,0); line('OUTLINE',600,0,600,400)
line('OUTLINE',600,400,0,400); line('OUTLINE',0,400,0,0)
# six true diameter-6 circles
for cx,cy in [(40,40),(560,40),(560,360),(40,360),(300,40),(300,360)]: circle('HOLES',cx,cy,3)
# analytic rounded rectangle, x=200..400, y=160..240, R20
rounded_rect('CUT',200,160,200,80,20)

out=[]
def p(c,v): out.extend([str(c),str(v)])
out += ['0','SECTION','2','HEADER','9','$ACADVER','1','AC1009','9','$INSUNITS','70','4','0','ENDSEC']
out += ['0','SECTION','2','TABLES','0','TABLE','2','LAYER','70','3']
for name in ('OUTLINE','HOLES','CUT'):
    out += ['0','LAYER','2',name,'70','0','62','7','6','CONTINUOUS']
out += ['0','ENDTAB','0','ENDSEC','0','SECTION','2','ENTITIES']
for typ,layer,d in ents:
    out += ['0',typ,'8',layer]
    if typ=='LINE':
      p(10,d[0]);p(20,d[1]);p(30,0);p(11,d[2]);p(21,d[3]);p(31,0)
    elif typ=='ARC':
      p(10,d[0]);p(20,d[1]);p(30,0);p(40,d[2]);p(50,d[3]);p(51,d[4])
    else:
      p(10,d[0]);p(20,d[1]);p(30,0);p(40,d[2])
out += ['0','ENDSEC','0','EOF']
OUT.write_text('\n'.join(out)+'\n',encoding='ascii')
print('wrote',OUT,'entities',len(ents),Counter(t for t,_,_ in ents))
