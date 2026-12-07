from pathlib import Path
E=[]
def line(layer,x1,y1,x2,y2): E.append(('LINE',layer,[(10,x1),(20,y1),(30,0),(11,x2),(21,y2),(31,0)]))
def circle(layer,x,y,r): E.append(('CIRCLE',layer,[(10,x),(20,y),(30,0),(40,r)]))
def arc(layer,cx,cy,r,a1,a2): E.append(('ARC',layer,[(10,cx),(20,cy),(30,0),(40,r),(50,a1),(51,a2)]))
# exact 600 x 400 panel
line('OUTLINE',0,0,600,0); line('OUTLINE',600,0,600,400); line('OUTLINE',600,400,0,400); line('OUTLINE',0,400,0,0)
for x,y in [(40,40),(560,40),(560,360),(40,360),(300,40),(300,360)]: circle('HOLES',x,y,3)
# rounded rect x=200..400 y=160..240, R20
line('CUT',220,160,380,160)
arc('CUT',380,180,20,270,360)
line('CUT',400,180,400,220)
arc('CUT',380,220,20,0,90)
line('CUT',380,240,220,240)
arc('CUT',220,220,20,90,180)
line('CUT',200,220,200,180)
arc('CUT',220,180,20,180,270)

def fmt(v):
 if isinstance(v,int): return str(v)
 return f'{v:.6f}'
lines=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1009','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','TABLES','0','TABLE','2','LAYER','70','3']
for name in ('OUTLINE','HOLES','CUT'):
 lines += ['0','LAYER','2',name,'70','0','62','7','6','CONTINUOUS']
lines += ['0','ENDTAB','0','ENDSEC','0','SECTION','2','ENTITIES']
for typ,layer,pairs in E:
 lines += ['0',typ,'8',layer]
 for code,val in pairs: lines += [str(code),fmt(val)]
lines += ['0','ENDSEC','0','EOF']
Path('/home/user/work/arena/B/k2-dxfclean/clean.dxf').write_text('\n'.join(lines)+'\n')
print('entities',len(E))
