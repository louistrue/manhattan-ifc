"""42nd Street study. Execute from V2 with SKY_OUTPUT and SKY_INPUT set."""
from civic import batch,frame
from snapshot import *
from math import sin,cos,tau,pi
O,R=frame('gct')
t,save=batch('gct','Tiffany-and-Commerce',O,R[0,:2])
stone='#c4b9aa';light='#e1d5c4';dark='#998e7e';gold='#c29244';cream='#fff2ce'
def ell(c,P,A,B=None):
 p=np.array(P);U=np.eye(3)
 if B is not None:
  W=np.array(B)-p;h=np.linalg.norm(W);p=p+W*.5;W/=h
  I=np.cross(W,[0,1,0] if abs(W[1])<.9 else [1,0,0]);I/=np.linalg.norm(I)
  U=np.array([I,np.cross(W,I),W]);A=(A,A,h*.56)
 rings=[]
 for a in np.linspace(-1.55,1.55,11):
  ring=[p+(np.array([cos(a)*cos(b),cos(a)*sin(b),sin(a)])*A)@U for b in np.arange(16)*tau/16]
  if rings:t.ring_strip(c,rings[-1],ring)
  rings.append(ring)
 t.sheet(c,rings[0][::-1]);t.sheet(c,rings[-1])
def polar(r,a,y):return np.array([r*sin(a),-64-y,37.8+r*cos(a)])
def disc(c,o,r):
 t.sheet(c,[o+[r*sin(a),0,r*cos(a)] for a in np.arange(80)*tau/80])
def line(c,a,b,w):t.brace(c,a,b,w)
def ring(c,r,y,w):
 for i in range(120):line(c,polar(r,i*tau/120,y),polar(r,(i+1)*tau/120,y),w)
disc(stone,polar(0,0,.18),2.72)
disc('#d1b962',polar(0,0,.21),1.983)
disc('#609aa0',polar(0,0,.23),1.11)
for r,y,w,c in [(2.66,.22,.19,light),(2.39,.25,.13,stone),(2.19,.28,.1,dark),(2.04,.26,.092,gold),(1.97,.27,.026,cream),(1.11,.28,.06,gold)]:
 ring(c,r,y,w)
for i in range(32):
 a=i*tau/32
 for j1 in range(7):
  def ray(j):return polar(.18+.13*j,a+.068*sin(j*1.65),.276)
  line('#d2a148',ray(j1),ray(j1+1),.085-.009*j1)
for i,num in enumerate('XII I II III IIII V VI VII VIII IX X XI'.split()):
 a=i*tau/12
 for c,r,y in [(gold,.379,.255),('#823843',.34,.268)]:disc(c,polar(1.54,a,y),r)
 line(gold,polar(1.12,a+pi/12,.28),polar(1.965,a+pi/12,.28),.05)
 for j1,ch in enumerate(num):
  mid=(j1-(len(num)-1)/2)*.115
  def p(x,z):return polar(1.54+z,a,.292)+np.array([cos(a),0,-sin(a)])*(mid+x)
  for x,X in {'I':[(0,0)],'V':[(0,-.056),(0,.056)],'X':[(-.055,.055),(.055,-.055)]}[ch]:
   line(cream,p(x,-.21),p(X,.21),.031)
for a,r,w in [(5.11,1.18,.106),(5.47,1.82,.065)]:
 line('#604a2d',polar(-.41,a,.35),polar(r,a,.35),w+.036)
 line(gold,polar(-.41,a,.42),polar(r,a,.42),w)
ell(gold,(0,-64.47,37.8),(.18,.12,.18))
for sign in (-1,1):
 for z in [37.85,38.09,38.27]:
  for i in range(17):
   def ledge(x):return (sign*(2.75+.34*x),-63.78,z-.057*x-.003*x*x)
   line(light,ledge(i),ledge(i+1),.22)
 for i in range(28):
  x=2.15+.205*i
  ell(stone,(x*sign,-63.9,35.23+.23*cos(i*1.34)),(.26,.26,.36))
 for i in range(12):
  ell(stone,(sign*.51,-62.35,42.65),.26,(sign*(5.6-.23*i),-62.54,43.43-.19*i))
def figure(x,y,z,k,sign,standing):
 def p(a,b,h):return np.array([x+sign*k*a,y+k*b,z+k*h])
 def link(A,B,r):ell(stone,p(*A),k*r,p(*B))
 ell(stone,p(0,0,0),np.array([.77,.52,.72])*k)
 ell(stone,p(0,.03,1.04),np.array([.83,.57,1.38])*k)
 ell(light,p(0,-.12,1.63),np.array([1.08,.57,.58])*k)
 link((0,0,1.75),(-.08,0,2.48),.32)
 ell(stone,p(-.08,-.05,2.72),np.array([.48,.51,.61])*k)
 ell(dark,p(-.07,.11,3.02),np.array([.55,.52,.39])*k)
 ell(light,p(-.09,-.54,2.7),np.array([.085,.1,.14])*k)
 for s in (-1,1):
  link((.05*s-.09,-.53,2.87),(.29*s-.09,-.46,2.84),.054)
  knee=(s*.78,-.54,-1.22) if standing else (s*1.4,-.75,.04)
  heel=(s*.92,-.43,-3.37) if standing else (s*1.93,-.64,-1.15)
  link((s*.38,0,.04),knee,.415);link(knee,heel,.277)
  link(heel,(heel[0]+.07,heel[1]-.59,heel[2]-.08),.18)
  elbow=(s*1.88,-.16,1.52 if s>0 else 2.03) if standing else (s*1.53,-.12,.5)
  wrist=(s*2.97,-.52,2.47 if s>0 else 2.86) if standing else (s*1.02,-.76,1.02 if s<0 else 2.27)
  link((s*.81,0,1.73),elbow,.295);link(elbow,wrist,.206)
  ell(stone,p(*wrist),np.array([.26,.22,.2])*k)
  for j1 in range(5):link((s*.32,0,.51-j1*.11),(s*(.75+.08*j1),-.43,-.53-j1*.14),.108)
 if standing:
  for s in (-1,1):link((s*.46,0,3.06),(s*.84,0,3.57),.124)
  line(dark,p(1.8,-.5,.6),p(3.42,-.5,3.34),.1)
figure(0,-62.87,44.52,1.13,1,True)
for s in (-1,1):figure(s*4.97,-62.97,38.81,.88,s,False)
with d:
 entries=d.execute("select key from geometry where layer='gct' and name like '%Transportation sculpture silhouette%'").fetchall()
 assert len(entries)==1,entries
 d.executemany('delete from storeys where key=?',entries)
 d.executemany('delete from geometry where key=?',entries)
 save()
 # Check numerical validity after round trip to site coordinates.
 for packet, in d.execute("select packet from geometry where layer='gct' and key like 'gct-sky-Tiffany-%'"):
  a=(np.array(j.loads(packet)[4])-O)@R.T
  assert np.isfinite(a).all()
