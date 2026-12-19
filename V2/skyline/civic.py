"""Additional street relief. Local coordinates follow the source generators."""
from snapshot import *
import runpy
frame=runpy.run_path('audit/civic/probe.py')['frame']
from atelier.generate_atelier import RUNS,BASE,GROUND_HEAD,TOP
from math import cos,sin,pi,tau,sqrt
def batch(k,part,O,U):
 t=towers.Tower.__new__(towers.Tower)
 from collections import defaultdict
 t.parts=defaultdict(lambda:([],[]))
 u,v=np.asarray(U)/math.hypot(*U)
 def save():
  for i,(c,(pts,f)) in enumerate(t.parts.items()):
   a=np.array(pts)@np.array([[u,v,0],[-v,u,0],[0,0,1]])+O
   for start in range(0,len(f),7200):
    key=f'{k}-sky-{part.replace(chr(32),chr(45))}-{i}-{start}'
    put(d,k,key,k+' | '+part,c,a,f[start:start+7200])
 return t,save
def civic():
 t,save=batch('oculus','Tapered exterior wings',[-1496.38858,-7793.02654,3.1],[.794,-.608])
 for side in (-1,1):
  for x in np.linspace(-.997,.997,65)[1:-1]:
   f=sqrt(1-x*x);a=x*53.34
   def root(u):
    return np.array([a*(1-.053*u),side*((17.53*f-1.04)*cos(u*1.49)+1.04),126*.3048*(.27+.73*f)*sin(u*1.49)])
   A=root(7/18);B=root(9/18)
   tip=np.array([a*1.27,side*(10+23*f),20+24*f+side*3*x])
   rings=[]
   for u in (0,.28,.65,1):
    P=A+(tip-A)*u;Q=B+(tip-B)*u
    w=.045+.28*(1-u);Q=Q+[0,0,.08*u]
    rings.append([P+[w,0,0],Q+[w,0,0],Q-[w,0,0],P-[w,0,0]])
   for r,q in zip(rings,rings[1:]):t.ring_strip('#eeeae1',r,q)
   t.sheet('#d7d7d2',rings[-1])
 save()
 light='#e4d9c5';shade='#928774'
 for k,part in [('patrick','Recessed west portal orders'),('gct','Clock dial and portico')]:
  O,R=frame(k);t,save=batch(k,part,O,R[0,:2])
  if k=='patrick':
   for y,w in [(-10.4,1.48),(0,2.09),(10.4,1.48)]:
    for i in range(7):
     r=w+.14+i*.17;x=-.04-i*.145
     for sign in (-1,1):
      chain=[(x,y+sign*r,0),(x,y+sign*r,4.5)]
      for a in np.linspace(.001,1,19):
       chain.append((x,y+sign*r*(1-a*a),4.5+(1.65+i*.21)*a))
      for p,q in zip(chain,chain[1:]):t.brace(light if i%2==0 else '#baad9a',p,q,.158)
      for h in (.25,.44,4.29,4.51):t.mast(light,[(h-.07,.16),(h+.07,.16)],x,y+sign*r,10)
    for sign in (-1,1):
     for i in range(8):
      t.mast(light,[(6.6+i*.53,.18),(7.22+i*.53,.024)],-.97,y+sign*(3.42-i*.43),6)
      t.brace(shade,(-.73,y+sign*(3.47-i*.43),6.36+i*.53),(-.73,y+sign*(3.04-i*.43),6.89+i*.53),.24)
  else:
   def face(r,a,d):return r*sin(a),-64-d,37.8+r*cos(a)
   for i in range(120):
    a=i*tau/120;b=a+tau/120
    for r in (1.73,1.81,2.18,2.32):
     t.brace('#ac8a54',face(r,a,.11),face(r,b,.11),.062)
    if i%2==0:t.brace('#67583d',face(1.56,a,.046),face(1.69,a,.046),.028)
    if i%10==0:t.brace('#b8a679',face(1.82,a,.11),face(2.16,a,.11),.13)
   for x in (-33,-26,-10,10,26,33):
    for a in np.linspace(pi,tau,13):
     t.brace(light,(x+.61*cos(a),-63.2+.61*sin(a),9.31),(x+.51*cos(a),-63.2+.51*sin(a),26.99),.076)
    for h in (9.42,26.95,27.3,27.94):t.mast(light,[(h-.12,.76),(h+.12,.89)],x,-63.2,20)
  save()
 for label,x,y,u,v,L,N,_ in RUNS:
  t,save=batch('haughwout',label.replace(' ','-')+'-arcades',[x,y,BASE],[u,v])
  step=L/N;h=(TOP-BASE-GROUND_HEAD-.28)/4
  for level in range(4):
   z=GROUND_HEAD+level*h
   for b in range(N):
    x=(b+.5)*step;r=step*.405
    for j1 in range(13):
     a=j1*pi/13;b1=(j1+1)*pi/13
     def pt(a,R):return (x+R*cos(a),-.248,z+h*.865-r+R*sin(a))
     t.brace(light,pt(a,r+.13),pt(b1,r+.13),.063)
     t.brace('#baad90',pt(a,r+.045),pt(a,r+.14),.035)
    for sign in (-1,1):
     X=x+sign*(step*.5-.136)
     for u1 in (-.066,0,.066):
      t.brace(light,(X+u1,-.284,z+.52),(X+u1,-.284,z+h*.865-.54),.026)
     for j1 in range(5):
      a=(j1-2)*.055
      t.brace('#d9c7a8',(X+a,-.33,z+h*.865-.46),(X+1.4*a,-.39,z+h*.865-.25),.052)
  save()
 d.commit()
