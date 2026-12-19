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
disc('#2c5964',polar(0,0,.23),1.11)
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
for a,r,w in [(4.95,1.18,.106),(3.82,1.82,.065)]:
 line('#604a2d',polar(-.41,a,.35),polar(r,a,.35),w+.036)
 line(gold,polar(-.41,a,.42),polar(r,a,.42),w)
ell(gold,(0,-64.47,37.8),(.18,.12,.18))
from relief import sculpture
sculpture(t)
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
