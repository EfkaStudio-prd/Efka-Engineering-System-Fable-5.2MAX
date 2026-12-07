from dxf_writer import Dxf

d = Dxf(); d.layers.pop('0', None)
d.layer('OUTLINE', 1); d.layer('HOLES', 2); d.layer('CUT', 3)
# Exact panel contour, closing the two source gaps/overshoot.
d.line(0,0,600,0,'OUTLINE')
d.line(600,0,600,400,'OUTLINE')
d.line(600,400,0,400,'OUTLINE')
d.line(0,400,0,0,'OUTLINE')
# Replace six 48-segment polylines (including two duplicated) by true circles.
for x,y in [(40,40),(560,40),(560,360),(40,360),(300,40),(300,360)]:
    d.circle(x,y,3,'HOLES')
# Exact x=200..400, y=160..240 rounded rectangle, R20.
d.line(220,160,380,160,'CUT')
d.arc(380,180,20,-90,0,'CUT')
d.line(400,180,400,220,'CUT')
d.arc(380,220,20,0,90,'CUT')
d.line(380,240,220,240,'CUT')
d.arc(220,220,20,90,180,'CUT')
d.line(200,220,200,180,'CUT')
d.arc(220,180,20,180,270,'CUT')
d.save('clean.dxf')
