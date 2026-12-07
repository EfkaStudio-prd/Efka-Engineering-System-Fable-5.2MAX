from dxf_writer import Dxf

d = Dxf()
d.layers.pop('0', None)
d.layer('OUTLINE', 1)
d.layer('HOLES', 2)
d.layer('POCKET', 3)
# Rounded outer plate: 240 x 160, lower-left (0,0), R12.
d.rounded_rect(0, 0, 240, 160, 12, 'OUTLINE')
# Four mounting holes and central bore, all true CIRCLE entities.
for x, y in [(20,20), (220,20), (220,140), (20,140)]:
    d.circle(x, y, 4.5, 'HOLES')
d.circle(120, 80, 21, 'HOLES')
# Two horizontal 40 x 10 overall slots.
d.slot(70, 80, 40, 10, 0, 'HOLES')
d.slot(170, 80, 40, 10, 0, 'HOLES')
# Rounded rectangular pocket: 60 x 30 overall, centered (120,125), R3.
d.rounded_rect(90, 110, 60, 30, 3, 'POCKET')
d.save('plate.dxf')
