import math, re, json

def parse_word(line, letter):
    m=re.search(r'(?i)(?:^|\s)'+letter+r'([-+]?\d*\.?\d+)', line)
    return float(m.group(1)) if m else None

def main():
    x=y=z=None; feed=None; abs_mode=False; plane=None; spindle=False; cut=[]; rapids=[]; depths=[]; pocket=profile=0; holes=0; prev_cut_xy=None; xy=[]
    lines=open('job_fixed.nc').read().splitlines()
    for no,line in enumerate(lines,1):
        u=line.upper()
        if 'G90' in u: abs_mode=True
        if 'G17' in u: plane='XY'
        if 'M3' in u: spindle=True
        if 'M5' in u: spindle=False
        g=next((int(a) for a in re.findall(r'G(\d+)',u) if int(a) in (0,1,2,3)),None)
        if g is None: continue
        ox,oy,oz=x,y,z
        nx=parse_word(line,'X'); ny=parse_word(line,'Y'); nz=parse_word(line,'Z'); nf=parse_word(line,'F')
        if nf is not None: feed=nf
        x=nx if nx is not None else x; y=ny if ny is not None else y; z=nz if nz is not None else z
        if ox is None: ox=x
        if oy is None: oy=y
        if oz is None: oz=z
        # classify XY cut moves, including arcs, only when Z below safe and XY endpoint changes.
        xy_move=(nx is not None or ny is not None)
        if g in (1,2,3) and z is not None and z<5 and xy_move:
            cut.append((no,g,ox,oy,x,y,z,feed))
            xy.extend([(x,y),(ox,oy)])
        elif g in (1,2,3) and z is not None and z<5 and nz is not None:
            # vertical cutting/plunge; its current XY location is part of the cutting envelope
            cut.append((no,g,ox,oy,x,y,z,feed))
            xy.append((x,y))
            depths.append(z)
        elif g==0 and xy_move and z is not None and z<5:
            rapids.append(no)
        if g==1 and nz is not None and nz<0:
            depths.append(nz)
            if 100<= (x or 0) <=200 and 100<=(y or 0)<=160: pocket+=1
            elif 300<= (x or 0) <=600 and 300<=(y or 0)<=500: profile+=1
            elif (x,y) in [(700,300),(800,300),(700,400),(800,400)]: holes+=1
    # line-length integration by modal endpoints; arcs use I/J centers and radius, recalc separately
    # Use the checker FACTS-equivalent geometric length for all cutting moves.
    total=0; x=y=z=None; feed=None
    for no,line in enumerate(lines,1):
        u=line.upper(); g=next((int(a) for a in re.findall(r'G(\d+)',u) if int(a) in (0,1,2,3)),None)
        if g is None: continue
        nx=parse_word(line,'X'); ny=parse_word(line,'Y'); nz=parse_word(line,'Z'); ni=parse_word(line,'I'); nj=parse_word(line,'J')
        ox,oy,oz=x,y,z; x=nx if nx is not None else x; y=ny if ny is not None else y; z=nz if nz is not None else z
        if ox is None: ox=x
        if oy is None: oy=y
        if oz is None: oz=z
        if g in (1,2,3) and z is not None and z<5:
            if g==1: total += math.sqrt((x-ox)**2+(y-oy)**2+(z-oz)**2)
            elif g in (2,3):
                cx=ox+(ni or 0); cy=oy+(nj or 0); r=math.hypot(ox-cx,oy-cy); a0=math.atan2(oy-cy,ox-cx); a1=math.atan2(y-cy,x-cx); sweep=(a1-a0)%(2*math.pi) if g==3 else (a0-a1)%(2*math.pi); total += abs(sweep)*r
    out={'lines':len(lines),'xy_cut_bbox':[min(p[0] for p in xy),min(p[1] for p in xy),max(p[0] for p in xy),max(p[1] for p in xy)],'deepest_z':min(depths),'pocket_passes':pocket,'profile_passes':profile,'hole_plunges':holes,'rapid_below_safe_lines':rapids,'cut_length_mm':total}
    print(json.dumps(out,indent=2))
if __name__=='__main__': main()
