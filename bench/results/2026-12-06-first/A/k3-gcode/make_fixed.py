from pathlib import Path
src=Path('input/job.nc').read_text().splitlines()
out=[]
for idx,raw in enumerate(src,1):
    s=raw.strip()
    if idx==1 and s=='%':
        out += ['%','G21','G90','G17']
        continue
    if idx==5: # retain initial safe-Z rapid after spindle setup below
        pass
    if idx==6: s='G0 X50 Y50 Z5'
    if idx==7: s='G0 X1290 Y100'  # corrected in-bed travel, still at safe Z
    if idx==11 and s=='M3': continue # moved before the first motion
    if idx==17: s='G1 Z-2 F300'
    if idx==24: s='G1 Z-3 F300'
    if idx==54: s='G3 X600 Y310 I0 J10 F1500'
    # Make feed explicit on every cutting move, rather than relying on modal state.
    if s.startswith('G1 ') and ' F' not in (' '+s+' '):
        s += ' F1200' if idx <= 49 else ' F1500'
    if s.startswith('G3 ') and ' F' not in (' '+s+' '):
        s += ' F1500'
    # Start spindle before the initial safe positioning and any cutting.
    if idx==4: # after S18000
        out.append(s); out.append('M3'); continue
    # Do not carry source end marker before proper termination.
    if idx==155 and s=='%':
        out += ['M5','M30','%']
        continue
    out.append(s)
Path('job_fixed.nc').write_text('\n'.join(out)+'\n',encoding='ascii')
print('wrote job_fixed.nc',len(out),'lines')
