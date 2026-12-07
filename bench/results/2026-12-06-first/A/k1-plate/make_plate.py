import math
from pathlib import Path

OUT = Path('plate.dxf')
ents=[]

def line(layer,x1,y1,x2,y2):
    ents.append(('LINE',layer,dict(x1=x1,y1=y1,x2=x2,y2=y2)))
def arc(layer,cx,cy,r,a1,a2):
    ents.append(('ARC',layer,dict(cx=cx,cy=cy,r=r,a1=a1,a2=a2)))
def circle(layer,cx,cy,r):
    ents.append(('CIRCLE',layer,dict(cx=cx,cy=cy,r=r)))

def rounded_rect(layer,x0,y0,w,h,r):
    # Boundary in CCW order: bottom, lower-right, right, upper-right, top, upper-left, left, lower-left.
    line(layer,x0+r,y0,x0+w-r,y0)
    arc(layer,x0+w-r,y0+r,r,-90,0)
    line(layer,x0+w,y0+r,x0+w,y0+h-r)
    arc(layer,x0+w-r,y0+h-r,r,0,90)
    line(layer,x0+w-r,y0+h,x0+r,y0+h)
    arc(layer,x0+r,y0+h-r,r,90,180)
    line(layer,x0,y0+h-r,x0,y0+r)
    arc(layer,x0+r,y0+r,r,180,270)

def slot(layer,cx,cy,length,width):
    r=width/2
    straight=length-2*r
    line(layer,cx-length/2+r,cy-r,cx+length/2-r,cy-r)
    arc(layer,cx+length/2-r,cy,r,-90,90)
    line(layer,cx+length/2-r,cy+r,cx-length/2+r,cy+r)
    arc(layer,cx-length/2+r,cy,r,90,270)

# Outer plate, specified at (0,0), 240 x 160, R12.
rounded_rect('OUTLINE',0,0,240,160,12)
# Four true through mounting circles and one true bore circle.
for cx,cy in [(20,20),(220,20),(220,140),(20,140)]: circle('HOLES',cx,cy,4.5)
circle('HOLES',120,80,21)
# Two horizontal 40 x 10 slots.
slot('HOLES',70,80,40,10)
slot('HOLES',170,80,40,10)
# Rounded rectangular pocket, 60 x 30, R3, centered at (120,125).
rounded_rect('POCKET',90,110,60,30,3)

# Write AutoCAD R12 ASCII DXF (AC1009). All geometry is planar at Z=0.
out=[]
def p(code,val): out.extend([str(code),str(val)])
out += ['0','SECTION','2','HEADER']
p(9,'$ACADVER'); p(1,'AC1009')
p(9,'$INSUNITS'); p(70,4)
p(9,'$EXTMIN'); p(10,0); p(20,0); p(30,0)
p(9,'$EXTMAX'); p(10,240); p(20,160); p(30,0)
out += ['0','ENDSEC','2','TABLES']
out += ['0','TABLE','2','LAYER','70','3']
for name in ['OUTLINE','HOLES','POCKET']:
    out += ['0','LAYER','2',name,'70','0','62','7','6','CONTINUOUS']
out += ['0','ENDTAB','0','ENDSEC','0','SECTION','2','ENTITIES']
for typ,layer,d in ents:
    out += ['0',typ,'8',layer]
    if typ=='LINE':
        p(10,d['x1']); p(20,d['y1']); p(30,0)
        p(11,d['x2']); p(21,d['y2']); p(31,0)
    elif typ=='ARC':
        p(10,d['cx']); p(20,d['cy']); p(30,0); p(40,d['r']); p(50,d['a1']); p(51,d['a2'])
    else:
        p(10,d['cx']); p(20,d['cy']); p(30,0); p(40,d['r'])
out += ['0','ENDSEC','0','EOF']
OUT.write_text('\n'.join(out)+'\n', encoding='ascii')
print(f'wrote {OUT} with {len(ents)} entities')
