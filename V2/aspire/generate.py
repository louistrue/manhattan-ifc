from interior import *
from city import prism
d=Draw('aspire/aspire.jsonl',[-1646.83,-7632.63],[53.456,-29.238],394.6)
boundary=[(86,480),(313,253),(349,253),(577,480),(577,517),(349,744),(313,744),(86,517)]
inside=[(350,253),(350,304),(310,343),(272,343),(270,351),(253,351),(236,376),(235,409),(210,431),(193,444),(196,486),(196,550),(246,600),(254,615),(254,639),(424,639),(441,656)]
def xy(p):return (np.array(p,dtype=float)-[331,499])*[.120,-.120]
def slab(n,g,c,z,h):
 for p in polys(g):
  a,b,_=prism(p,h);a[:,2]+=z;d.add(n,c,a,b)
outer=s.Polygon(xy(boundary));space=s.Polygon(xy([(313,253),*inside,(349,744),(313,744),(86,517),(86,480)])).buffer(0)
print('gross event zone m2',space.area,space.is_valid)
slab('102 | event floor',space,'#b79b7b',-.17,.17)
slab('102 | bulkhead',s.LineString(xy(inside)).buffer(.09,join_style=2),'#d6d5ce',0,4.67)
slab('102 | perimeter beam',outer-outer.buffer(-.37,join_style=2),'#c1c4bf',4.44,.24)
slab('102 | inner soffit',space.buffer(-1),'#e7e6db',6.38,.10)
slab('102 | perimeter soffit',space-space.buffer(-1), '#dbdad2',4.67,1.72)
for x in np.arange(-28,11,2.2):
 for y in np.arange(-28,30,2.2):
  if not space.contains(s.Point(x,y)):continue
  z=6.38 if space.buffer(-1).contains(s.Point(x,y)) else 4.67
  d.tube('102 | downlights','#ffedc3',(x,y,z-.08),(x,y,z),.128,m=12)
for i,(p,q) in enumerate(zip(boundary,boundary[1:]+boundary[:1])):
 a=xy(p);b=xy(q)
 if i in (2,3):continue
 if i==4:a=xy((441,656))
 m=round(np.linalg.norm(b-a)/1.55)
 for k in range(m+1):
  x,y=a+(b-a)*k/m
  d.box('102 | window mullions','#383d42',(x-.05,y-.05,0),(x+.05,y+.05,4.56))
  if k%6==0:d.tube('102 | tapered piers','#b1b2ae',(x,y,0),(x,y,4.55),.32,.22,10)
 for z in [.13,.89,4.04,4.51]:
  d.tube('102 | transoms','#5f6467',(*a,z),(*b,z),.055)
for a,b in [((191,480),(191,565)),((282,642),(389,642))]:
 v=xy(a);w=xy(b)
 for z,h,c in [(.52,3.83,'#32343d'),(.63,3.72,'#506988')]:
  slab('102 | projection panel',s.LineString([v,w]).buffer(.15 if z>.6 else .12,cap_style=2),c,z,h-z)
for i in range(5):
 for j1 in range(5):
  x,y=-18.3+4*i,-8.8+4*j1
  if not space.contains(s.Point(x,y).buffer(1.47)):continue
  d.tube('102 | staged banquet table','#f3efe3',(x,y,.69),(x,y,.77),.89,m=24)
  d.tube('102 | staged linen skirt','#ddd6c8',(x,y,.08),(x,y,.70),.8,.89,m=24)
  for r in np.arange(8)*math.tau/8:
   u=np.array([math.cos(r),math.sin(r)]);w=np.array([-u[1],u[0]])
   a=np.array([x,y])+1.18*u
   for c in (-1,1):
    for h in (-1,1):
     b=a+.17*u*c+.18*w*h;d.tube('102 | chair legs','#594536',(*b,0),(*b,.89 if c==1 else .425),.022)
   d.tube('102 | seat','#775344',(*a,.41),(*a,.46),.24,m=12)
   d.tube('102 | curved back','#775344',(*(a+.17*u+.20*w),.84),(*(a+.17*u-.20*w),.84),.06)
   b=np.array([x,y])+.672*u
   d.tube('102 | place settings','#fffef9',(*b,.772),(*b,.8),.128,m=16)
   d.tube('102 | porcelain', '#eeeade',(*b,.80),(*b,.804),.104,m=16)
   b+=.19*w
   d.tube('102 | stemware','#a3b9c5',(*b,.77),(*b,.864),.009)
   d.tube('102 | stemware','#b4c9d2',(*b,.864),(*b,.941),.019,.042,10)
  d.tube('102 | floral centerpiece','#927754',(x,y,.77),(x,y,1.06),.096,.15,m=12)
  for k in range(9):
   b=[x+.132*math.cos(k*2.4),y+.132*math.sin(k*2.4)]
   d.tube('102 | floral centerpiece','#d99985' if k%2 else '#f6e9df',(*b,1.05),(*b,1.17+.04*(k%3)),.056,.084)
d.close()
