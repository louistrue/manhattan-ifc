"""Geometry controls and estimated transitions. See docs/audit for sources and uncertainty."""
from snapshot import *
from towers import rect,GRID,GLASS,CPS,MIRROR,BRICK,ART,WHITE,SILVER,ROCK
def refine(t):
 k=t.slug
 def keep(h):
  t.bands=[b for b in t.bands if b[1]<=h]
 def straight(m,z,Z,xy):
  t.section(m,[(x,y,z) for x,y in xy],[(x,y,Z) for x,y in xy])
 def step(m,x,y,z,tiers):
  for top,w,h in tiers:
   t.prism(m,[(z,w,h,x,y),(top,w,h,x,y)])
   z=top
 if k=='cps220':
  keep(15);t.parts.clear()
  # The long arm of the municipal L runs across 58th Street.
  step(CPS,13.9,25,15,[(54,21.8,22.9),(63,19.8,21),(69,16.3,17)])
  step(CPS,-6,-10.8,15,[(213,39.624,16.764),(242,35,16),(267,30,15.4),(283,24,14),(289.56,18,13)])
  for x in (-14,2):
   for y in (-16,-5):
    t.mast('#d9cbb3',[(283,.65),(289.56,.4)],x,y,8)
 if k=='park432':
  keep(13)
  x,y=-11.9,16.7
  w=93*.3048
  start=13
  for lo,hi in [(86,95.5),(152,161.5),(217,226.5),(281,290.5),(347,356.5),(425.5,425.5)]:
   step(GRID,x,y,start,[(lo,w,w)])
   if lo==hi:break
   inner=s.orient_polygons(s.box(x-7,y-7,x+7,y+7).buffer(1.6,quad_segs=4))
   straight(GRID,lo,hi,list(inner.exterior.coords)[:-1])
   for i in range(7):
    for j in range(7):
     if i in (0,6) or j in (0,6):
      step(GRID,x+(i-3)*(w-1.04)/6,y+(j-3)*(w-1.04)/6,lo,[(hi,1.04,1.04)])
   start=hi
 if k=='wtc4':
  keep(19)
  outline=[(0,1),(.768,1),(.768,.903),(.822,.922),(1,0),(.23,0),(.23,.099),(.177,.078)]
  w=math.sqrt(44000*.3048**2*1.35/s.Polygon(outline).area)
  # Use the same notch coordinates across the step to avoid thin sliver terraces.
  for lo,hi,x in [(19,230,0),(230,297.7896,.411)]:
   outline[0]=(x,1)
   straight(MIRROR,lo,hi,[((u-.5)*w-2.8,(v-.5)*w/1.35) for u,v in reversed(outline)])
  assert abs(t.area(110).area-4087.73376)<.1
  assert .74<t.area(260).area/t.area(110).area<.79
 if k=='wtc3':
  keep(19);t.parts.clear()
  step(GLASS,-2,0,19,[(62.48,78,53)])
  for lo,hi,S,N in [(62.48,218.85,0,1),(218.85,284.99,.172,1),(284.99,328.8792,.172,.824)]:
   outline=[(.075,N),(.928,N),(.928,.76),(1,.76),(1,.236),(.928,.236),(.928,S),(.075,S),(.075,.236),(0,.236),(0,.76),(.075,.76)]
   straight(MIRROR,lo,hi,[((u-.5)*63-3,(v-.5)*48) for u,v in reversed(outline)])
  for sx in (-1,1):
   x=-3+sx*31.91
   for sy in (-1,1):
    t.brace(SILVER,(x,sy*12.45,62.48),(x,sy*12.45,328.88),1.13)
    zz=np.linspace(62.48,328.88,13)
    for i,(lo,hi) in enumerate(zip(zz,zz[1:])):
     a,b=(12.45,0) if i%2 else (0,12.45)
     t.brace('#c1cdd0',(x,sy*a,lo),(x,sy*b,hi),.81)
     t.brace('#758491',(x+sx*.46,sy*a,lo),(x+sx*.46,sy*b,hi),.09)
 if k=='centralpark':
  keep(37)
  t.prism(towers.NORDSTROM,[(37,45,45,-7,1,1.8),(91,43,40,-7,1,1.8)])
  t.prism(MIRROR,[(91,49,40,-1.466,1,1.8),(307,46,37,-2,1,1.8),(391,41,35,-3,1,1.8)])
  t.prism(MIRROR,[(391,37,33,-4,0,1.8),(449,33,29,-5,-1,1.8),(472.44,33,29,-5,-1,1.8)])
  assert abs(t.area(91).bounds[2]-t.area(90.999).bounds[2]-8.534)<.001
 if k=='woolworth':
  t.bands=[b for b in t.bands if b[1]<=120 or b[0]>=213]
  step(ART,14.8,-.6,120,[(175,25.6032,26.2128),(197,21.0312,21.6408),(213,21.0312,18.5928)])
  for z,w,h in [(175,25.6,26.21),(197,21.03,21.64),(213,21.03,18.59)]:
   for side in (-1,1):
    for i in (-3,-2,-1,0,1,2,3):
     x=14.8+i*w/7
     t.mast('#d7cfbd',[(z-3,.43),(z+.6,.36),(z+2.7,.055)],x,-.6+side*h/2,6)
 if k=='aspire':
  t.mast('#888f92',[(541.29,.115),(546.2016,.043)],0,0,8)
  for i in range(24):
   a=i*math.tau/24
   t.brace('#9aa9ad',(13*math.cos(a),13*math.sin(a),417),(11.6*math.cos(a),11.6*math.sin(a),423),.23)
 if k=='one57':
  keep(278)
  levels=[(278,31.1,28.5,-1,1.3,2)]
  for a,b in zip([(278,31.1,28.5,-1,1.3,2),(295,27.8,28.5,-2.6,1.3,3)],[(295,27.8,28.5,-2.6,1.3,3),(306.15,13,12.5,-2.6,5.3,3)]):
   for theta in np.linspace(0,math.pi/2,11)[1:]:
    levels.append((a[0]+(b[0]-a[0])*math.sin(theta),*(u+(v-u)*(1-math.cos(theta)) for u,v in zip(a[1:],b[1:]))))
  t.prism(towers.ONE57,levels)
 if k=='steinway':
  for lo,hi,a,b,m in t.bands:
   if lo>=21 and m==towers.STEINWAY:
    for q in (a,b):
     q[:,0]*=18.288/19
     q[:,1]+=15-q[:,1].max()
 if k=='west53':
  for i,b in enumerate([b for b in t.bands if b[0]>=14]):
   a,h=b[2:4]
   for j in range(4):
    p,q=a[j-1],a[j];r,u=h[j-1],h[j]
    off=np.cross(q-p,r-p);off=.39*off/np.linalg.norm(off)
    t.brace('#3b474f',q+off,u+off,.58)
    t.brace('#abb3b3',p+(q-p)*(.21 if (i+j)%2 else .73)+off,r+(u-r)*(.76 if (i+j)%2 else .26)+off,.43)
 if k=='chrysler':
  for sx in (-1,1):
   for sy in (-1,1):
    for z,dx,dy,L in [(111,13,18.3,3.4),(189.8,13,15.8,5.8)]:
     o=np.array([2.95+sx*dx,-1.9+sy*dy,z])
     u=np.array([sx,sy,0])/math.sqrt(2);v=np.array([-sy,sx,0])/math.sqrt(2)
     for sign in [-1,1]:
      for m in range(5):
       t.brace(SILVER,o+v*sign*(2.286-.28*m)+[0,0,.3*m],o+u*(L-.35*m)+[0,0,1.3+.22*m],.23)
     if z>150:
      t.brace('#aebbc1',o+u*4+[0,0,2.15],o+u*6.15+[0,0,1.8],.8)
      t.brace('#879397',o+u*6+[0,0,1.75],o+u*6.05+[0,0,1.06],.45)
