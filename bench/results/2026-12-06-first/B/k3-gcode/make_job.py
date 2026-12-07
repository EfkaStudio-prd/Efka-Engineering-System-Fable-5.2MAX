from pathlib import Path
L=[]
def add(s): L.append(s)
def pocket():
 for z in [-1,-2,-3,-4,-5,-6]:
  add(f'G0 X100 Y100')
  add(f'G1 Z{z} F300')
  add('G1 X200 Y100 F1200')
  add('G1 X200 Y160 F1200')
  add('G1 X100 Y160 F1200')
  add('G1 X100 Y100 F1200')
  add('G0 Z5')
def profile():
 for z in [-2.312,-4.625,-6.938,-9.25,-11.56,-13.88,-16.19,-18.5]:
  add('G0 X310 Y300')
  add(f'G1 Z{z} F300')
  add('G1 X590 Y300 F1500')
  add('G3 X600 Y310 I0 J10 F1500')
  add('G1 X600 Y490 F1500')
  add('G3 X590 Y500 I-10 J0 F1500')
  add('G1 X310 Y500 F1500')
  add('G3 X300 Y490 I0 J-10 F1500')
  add('G1 X300 Y310 F1500')
  add('G3 X310 Y300 I10 J0 F1500')
  add('G0 Z5')
def holes():
 for x,y in [(700,300),(800,300),(700,400),(800,400)]:
  add(f'G0 X{x} Y{y}')
  add('G1 Z-9.25 F250')
  add('G1 Z-18.5 F250')
  add('G0 Z5')
add('%'); add('G21 G90 G17'); add('G54'); add('T1 M6'); add('S18000'); add('M3'); add('G0 Z5')
pocket(); profile(); holes(); add('M5'); add('M30'); add('%')
Path('/home/user/work/arena/B/k3-gcode/job_fixed.nc').write_text('\n'.join(L)+'\n')
print('lines',len(L))
