from studio import *
levels=j.loads(Path('extension/esbstack/levels.json').read_bytes())
p=next(x for x in levels if x['level']==42)
z=p['z']+15.28
xmin,ymin=np.min(p['outline'],axis=0)
scale=.0363
print('4205 tracing scale',scale,p)
d=Studio('suite','Empire State Building',[xmin+.32,ymin+.3],z)
def P(x,y,h):return ((x-101)*scale,(500-y)*scale,h)
def box(n,c,x,y,X,Y,h=0,H=2.64):
 d.box('42 Suite 4205 | '+n,c,P(x,Y,h),P(X,y,H))
wall='#e6e3d9';oak='#bb8861';stone='#394756';ink='#283239';metal='#837f76'
box('carpet','#817f79',102,164,651,499,.002,.016)
for x,y,X,Y in [(101,164,335,167),(399,164,631,167),(629,165,632,314),(632,313,652,316),(207,167,210,213),(207,237,210,244),(207,268,210,317),(104,238,182,241),(104,314,210,317),(397,193,400,333),(398,331,407,334),(456,331,503,334),(398,311,502,314),(500,166,503,333),(594,166,597,183),(594,208,597,236),(538,233,631,236),(538,215,594,217),(282,183,285,186),(331,166,335,186)]:
 box('partitions',wall,x,y,X,Y,.016)
def chair(x,y,dx=0,dy=1,c=stone):
 box('task seating',c,x-7,y-7,x+7,y+7,.42,.49)
 box('backs',c,x+dx*6-(1 if dx else 7),y+dy*6-(1 if dy else 7),x+dx*6+(1 if dx else 7),y+dy*6+(1 if dy else 7),.48,.88)
 box('pedestals',ink,x-1,y-1,x+1,y+1,.02,.42)
 box('chair base',ink,x-6,y-1,x+6,y+1,.025,.055)
 box('chair base',ink,x-1,y-6,x+1,y+6,.025,.055)
def desk(x,y,X,Y):
 box('worktops','#dfc6a5',x,y,X,Y,.71,.757)
 for a in [x+1,X-2]:
  for b in [y+1,Y-2]:box('frames',metal,a,b,a+1,b+1,.02,.71)
for x,ys in [(114,[412]),(231,[412,463]),(253,[412]),(380,[412,463]),(402,[412,463]),(528,[412,463]),(550,[412,463])]:
 for y in ys:
  side=-1 if x in (231,380,528) else 1
  desk(x,y-25,x+21,y+25)
  chair(x+10+side*18,y,-side,0)
  u=x+10-side*6
  box('displays',ink,u,y-8,u+1,y+8,.86,1.21)
  box('stands',metal,u,y-1,u+1,y+1,.75,.86)
  box('keyboards',stone,x+9,y-6,x+14,y+6,.757,.77)
for y in [190,291]:
 desk(162,y-22,183,y+22);chair(151,y,-1,0,oak);chair(196,y,1,0,oak)
desk(433,199,467,263)
for y in [210,231,252]:
 for x in [424,476]:chair(x,y,1 if x>450 else -1,0,'#567572')
for y in [190,272]:chair(450,y,0,1 if y>220 else -1,'#567572')
for x,y in [(267,281),(321,259),(311,318)]:chair(x,y,c='#60797c')
d.cyl('42 Suite 4205 | low table',oak,*P(301,282,.398),.45,.49)
for x,y,X,Y in [(538,236,629,254),(611,254,629,296),(537,296,629,321)]:
 box('millwork',oak,x,y,X,Y,.02,.89);box('quartz',wall,x,y,X,Y,.89,.93)
for x in [551,581,610]:chair(x,329)
for x in [129,164]:
 box('phone booths',stone,x,317,x+27,342,.016,2.27)
 box('phone booth glass','#85999e',x+2,342,x+25,343,.041,2.21)
for x in range(130,620,70):
 for y in [202,288,370,444]:box('pendants','#fff7d2',x,y,x+33,y+2,2.58,2.63)
# Suspended acoustic tile ceiling, perimeter mullions and switchable furniture layers.
box('suspended ceiling',wall,102,164,651,499,2.655,2.70)
for x in range(106,651,17):box('ceiling grid','#c2c2bc',x,165,x+.5,498,2.645,2.654)
for y in range(167,497,34):box('ceiling grid','#c2c2bc',103,y,650,y+.5,2.645,2.654)
for x in range(109,645,46):
 box('south sill',wall,x,496,min(651,x+46),499,.016,.72)
 box('bronze reveals',ink,x,495,x+2,500,.72,2.65)
 box('lower sash',metal,x,495,min(651,x+46),498,.72,.75)
for y in range(166,493,46):
 box('west sill',wall,102,y,106,min(499,y+46),.016,.72)
 box('bronze reveals',ink,101,y,107,y+2,.72,2.65)
for x,y,o in [(208,213,1),(208,244,-1),(398,167,1),(595,183,-1)]:
 for dy in [0,23]:box('jambs',metal,x-1,y+dy,x+2,y+dy+1,.02,2.19)
 box('headers',wall,x-1,y,x+2,y+24,2.19,2.655)
 box('door leaves',oak,min(x,x+o*21),y,max(x,x+o*21),y+1.25,.03,2.185)
 for t in [-.6,1.85]:box('handles',metal,x+o*18-1,y+t,x+o*18+1,y+t+.45,.91,1.10)
for x,y in [(240,337),(493,350),(529,212)]:
 d.cyl('42 Suite 4205 | planters','#52463c',*P(x,y,.02),.41,.18,.216)
 for i in range(16):
  a=i*math.pi/8
  d.tube('42 Suite 4205 | foliage',['#51643e','#45583d','#72864d'][i%3],P(x,y,.415),P(x+8*math.sin(a),y+8*math.cos(a),.78+.18*math.sin(3*a)),.05,.006)
d.cam('Suite 4205',P(597,359,1.59),P(256,392,1.23),82)
d.finish()
