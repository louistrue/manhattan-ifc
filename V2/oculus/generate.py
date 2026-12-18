from interior import *
from osm import ways
for k,tag,v in ways('../wtc.osm'):
 if k=='278033606':center=np.asarray(s.Polygon(v).minimum_rotated_rectangle.centroid.coords[0]);break
d=Draw('oculus/oculus.jsonl',center,[.794,-.608],3.1)
print(d.o,d.M)
W='#f3f1e9';S='#d2d1cc';G='#7392a2';A='#394248';B='#bbbcb7';floor=-34*.3048;mid=-5.16;top=floor+160*.3048
def pt(t,a,b,z):return (a*math.cos(t),b*math.sin(t),z)
def slab(z,a,b,innera,innerb,depth,name):
 for i in range(144):
  t=i*math.tau/144;q=t+math.tau/144
  f=lambda t,z:pt(t,a,b,z)
  g=lambda t,z:pt(t,innera,innerb,z)
  d.quad(name,W,g(t,z),f(t,z),f(q,z),g(q,z))
  d.quad(name,S,g(t,z-depth),g(q,z-depth),f(q,z-depth),f(t,z-depth))
  d.quad(name,W,g(t,z),g(q,z),g(q,z-depth),g(t,z-depth))
  if innera>1:
   d.tube(name+' | brushed handrail',B,g(t,z+1.13),g(q,z+1.13),.046)
   d.tube(name+' | baluster',S,g(t,z),g(t,z+1.13),.04)
   for h in [.2,.45,.68,.92]:d.tube(name+' | rail',S,g(t,z+h),g(q,z+h),.016,m=4)
slab(mid,55,18.6,42.8,12.2,.68,'Upper gallery')
slab(-.07,54.1,18.15,47,15.74,.65,'Street level fascia')
d.box('Concourse | white marble',S,(-54,-18,floor-.3),(54,18,floor))
for x in range(-53,53):
 for y in range(-17,17):
  if ((x+.5)/54)**2+((y+.5)/18)**2>1.045:continue
  c=['#e4e1d9','#e8e5df','#dfdeda','#e4e3dd','#e1e1da'][(x*5311+y*63+x*y)%5]
  d.quad('Piazza | paving',c,(x+.006,y+.006,floor+.01),(x+.994,y+.006,floor+.01),(x+.994,y+.994,floor+.01),(x+.006,y+.994,floor+.01))
for z,h in [(floor,mid-floor),(mid,-mid)]:
 for i in range(112):
  t=i*math.tau/112;q=t+math.tau/112
  def at(t,z,r=0):return pt(t,53.34+r,17.53+r,z)
  if abs(math.sin(t))<.2:continue
  d.tube('Gallery | white shell',W,at(t,z),at(t,z+h),.32,.49,10)
  for j1 in range(3):
   a=t+j1*(q-t)/3;b=a+(q-t)/3
   c=['#7a898f','#576971','#334954','#6a7a80','#51646b'][(3*i+j1)%5]
   d.quad('Retail gallery | shopfront',c,at(a,z,.1),at(a,z+h,.1),at(b,z+h,.1),at(b,z,.1))
   d.tube('Storefront | bronze mullions',A,at(a,z,.05),at(a,z+h,.05),.033)
  for dz in [.19,3.04,h-.43]:d.tube('Retail | transom',B,at(t,z+dz),at(q,z+dz),.055)
  d.tube('Illuminated shop frieze','#ffefd0',at(t,z+h-.68),at(q,z+h-.68),.102)
for side in [-1,1]:
 last=None
 for x in np.linspace(-.997,.997,65):
  f=math.sqrt(1-x*x);a=x*53.34
  points=[]
  for i in range(19):
   t=i/18;angle=t*1.49
   p=(a*(1-.053*t),side*((17.53*f-1.04)*math.cos(angle)+1.04),top*(.27+.73*f)*math.sin(angle))
   points.append(p)
   if i:
    d.tube('Vault | tapered primary rib',W,points[i-1],p,.51-.27*t,.50-.27*t,8)
    if last is not None:
     d.quad('Clerestory | diffuse glazing','#b8d1dc',last[i-1],last[i],p,points[i-1])
     if i%3==0:d.tube('Clerestory | seams',S,last[i],p,.065)
  if last:
   d.tube('Skylight | spine',W,last[-1],points[-1],.28)
   if side==1:
    o=last[-1];p=points[-1]
    d.quad('Operable skylight','#e3f5ff',o,p,(p[0],-p[1],p[2]),(o[0],-o[1],o[2]))
    d.tube('Skylight | struts',W,p,(p[0],-p[1],p[2]),.079)
  last=points
 for z,Z,offset in [(0,mid,0),(mid,floor,12.3)]:
  x=side*(52.5-offset);X=x-side*3.1
  d.box('Cantilever | landing',W,(min(x,X),-4,z-.53),(max(x,X),4,z))
  count=32;pitch=.301
  for k in range(count):
   a=X-side*k*pitch;b=a-side*pitch;h=z+(k+1)*(Z-z)/count
   for y,w in [(0,1.62),(2.52,.61),(-2.52,.61)]:
    d.box('Stairs' if y==0 else 'Escalator treads',S if y==0 else A,(min(a,b),y-w,h-.28),(max(a,b),y+w,h))
    d.box('Nosings',B,(b-.03,y-w,h),(b+.03,y+w,h+.015))
  for y in (-3.24,-1.76,1.76,3.24):
   a=(X,y,z);b=(X-side*count*pitch,y,Z)
   d.tube('Inclined stringer',W,a,b,.19)
   d.tube('Escalator | handrail',A,np.array(a)+[0,0,1],np.array(b)+[0,0,1],.066)
   for t in np.linspace(0,1,14):
    p=np.array(a)*(1-t)+np.array(b)*t
    d.tube('Inclined baluster',B,p,p+[0,0,1],.03)
d.close()
