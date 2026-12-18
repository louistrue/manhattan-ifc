from library import *
import random
pilot='pilot' in sys.argv
db=database('pilot.sqlite' if pilot else 'detail.sqlite')
db.execute('delete from geometry')
batch=Batch(db);seen=set();cnt=Counter()
zones=[(-519,-6643,232),(-765,-5500,105),(635,-2610,195),(1340,-3192,146),(-1610,-7620,185),(3896,3311,133),(630,-3675,126),(1260,-1785,140),(835,151,128)]
dark='#253039';light='#d5cabb';brass='#c8a771'
def vertex(t,z,d):return (x+u*t+v*d,y+v*t-u*d,z)
def quad(c,a,b,d,e):
 vs,ts=groups[c];o=len(vs);vs.extend((a,b,d,e));ts.extend(((o,o+1,o+2),(o,o+2,o+3)))
def panel(c,a,b,z,Z,d=.05):
 quad(c,vertex(a,z,d),vertex(b,z,d),vertex(b,Z,d),vertex(a,Z,d))
def box(c,a,b,z,Z,d,D=.03):
 A,B,C,E=[vertex(h,k,d) for h,k in [(a,z),(b,z),(b,Z),(a,Z)]]
 F,G,H,I=[vertex(h,k,D) for h,k in [(a,z),(b,z),(b,Z),(a,Z)]]
 vs,ts=groups[c];o=len(vs);vs.extend((A,B,C,E,F,G,H,I))
 for k in range(4):
  m=o+k;n=o+(k+1)%4;ts.extend(((m,m+4,n+4),(m,n+4,n)))
 ts.extend(((o,o+1,o+2),(o,o+2,o+3),(o+4,o+7,o+6),(o+4,o+6,o+5)))
def trim(c,a,b,z,Z,d,D):
 panel(c,a,b,z,Z,d)
 for h in (z,Z):quad(c,vertex(a,h,d),vertex(b,h,d),vertex(b,h,D),vertex(a,h,D))
def arch(a,b,z,Z):
 m=(a+b)/2;r=(b-a)*.5;h=Z-r
 c=rng.choice(['#42505a','#36404a','#4f595d','#586469','#303c45'])
 panel(c,a,b,z,h,.084)
 panel('#595953',a,b,z+.04,z+rng.uniform(.09,.26),.096)
 if rng.random()<.33:panel('#988f80',a,b,h-rng.uniform(.1,.8),h,.095)
 for i in range(12):
  p=i*math.pi/12;q=(i+1)*math.pi/12
  def pt(t,k,d):return vertex(m+k*math.cos(t),h+k*math.sin(t),d)
  quad(c,vertex(m,h-.01,.084),pt(p,r,.084),pt(q,r,.084),vertex(m,h,.084))
  quad(lintel,pt(p,r,.16),pt(p,r+.105,.16),pt(q,r+.105,.16),pt(q,r,.16))
  quad(stone,pt(p,r,.088),pt(p,r,.16),pt(q,r,.16),pt(q,r,.088))
 box(lintel,m-.105,m+.105,Z-.05,Z+.18,.20)
 panel(stone,a,b,h-.065,h+.025,.11)
def column(m,z,Z):
 for z0,z1,r,d in [(z,z+.2,.19,.34),(z+.2,z+.28,.16,.29),(Z-.36,Z-.21,.16,.29),(Z-.21,Z,.21,.36)]:box(lintel,m-r,m+r,z0,z1,d)
 for i in range(9):
  def p(i,h):return vertex(m+.126*math.cos(i*math.pi/9),h,.132+.15*math.sin(i*math.pi/9))
  quad(stone,p(i,z+.27),p(i+1,z+.27),p(i+1,Z-.34),p(i,Z-.34))
def escape(m,h):
 a=m-1.64;b=m+1.64
 for i in range(1,min(n,7)):
  z=start+(i-1)*h+.32
  box(dark,a,b,z-.14,z,1.34);box(dark,a,b,z+.98,z+1.04,1.35,1.28)
  for off in range(19):
   t=a+off*.18;panel(dark,t,t+.028,z,z+1,1.32)
  for t in (a,b):box(dark,t,t+.04,z+.98,z+1.04,1.32)
  if i>1:
   for t in (a+.31,a+1):
    quad(dark,vertex(t,z,1.2),vertex(t+.07,z,1.2),vertex(t+1.38,z-h,1.2),vertex(t+1.31,z-h,1.2))
   for r in range(12):
    t=a+.31+1.31*r/12;panel(dark,t,t+.72,z-r*h/12-.05,z-r*h/12,1.19)
def storefront():
 awning=rng.choice(['#294b40','#6b2824','#27313b','#384650','#963829','#b88b4b','#414440','#344b51'])
 sign=rng.choice([dark,'#383f41','#59473a',awning]);doors=rng.randrange(nb)
 for i in range(nb):
  a=i*step+.15;b=(i+1)*step-.15;m=(a+b)*.5
  c=rng.choice(['#273239','#36444b','#44555d','#47403a','#283339'])
  panel(c,a,b,base-.48,start-.35,.08)
  if detailed:
   box(sign,a-.12,a+.01,base-.21,start-.22,.22)
   panel(brass if i==doors else dark,m-.04,m+.04,base,start-.3,.123)
   panel(sign,a,b,base+2.57,base+2.68,.135)
   if i==doors:
    for h in (m-.16,m+.13):box(brass,h,h+.025,base+1.06,base+1.64,.224,.14)
   else:
    box(stone,a,b,base-.55,base+.52,.17)
    for k in range(3):
     t=a+(k+.5)*(b-a)/3
     panel(rng.choice(['#a28c6b','#796f60','#918570','#cea777']),t-.09,t+.09,base+2.25,base+2.34,.11)
 if retail or office:
  panel(sign,.05,w-.05,start-.83,start-.19,.17)
  if detailed:
   trim(lintel,0,w,start-.22,start-.1,.33,.04)
   if hero:
    for i in range(nb):
     a=i*step;b=a+step
     column(a+.15,base-.11,start-.17)
     box(lintel,a+.305,b-.02,base+.18,base+.42,.31)
     for p in range(5):
      m=a+.42+(step-.48)*(p+.5)/5
      panel('#4a4945',m-.075,m+.075,base+.24,base+.33,.322)
     panel('#847969',a+.34,b-.09,base+2.72,start-.85,.106)
     for p in range(6):
      m=a+.31+(step-.4)*p/5
      panel('#312d28',m-.025,m+.025,base+2.72,start-.85,.12)
   if not hero and retail and rng.random()<.52:
    for i in range(nb):
     a=i*step+.07;b=a+step-.14
     quad(awning,vertex(a,start-.72,.2),vertex(b,start-.72,.2),vertex(b,start-1.19,1.36),vertex(a,start-1.19,1.36))
     panel(awning,a,b,start-1.42,start-1.19,1.36)
     panel(light,a,b,start-1.4,start-1.37,1.37)
 else:
  m=(doors+.5)*step
  panel('#3e302b',m-.7,m+.7,base+.23,start-.27,.15)
  if detailed:
   for k in range(4):box(stone,m-.96,m+.96,base-.12,base+.34+.17*k,1.15-.24*k)
   box(lintel,m-.88,m+.88,start-.45,start-.31,.35)
for row in open('walls.jsonl','rb'):
 data,wall,front,dist=j.loads(row)
 code,bid,year,retail,office,levels,g,base,height,cx,cy,stone=data
 x,y,u,v,w,L,H=wall
 if pilot and math.hypot(cx+519,cy+6643)>260:continue
 hero=bid=='1007227';glass=g=='glass';iron=g=='iron'
 detailed=front and any((cx-X)**2+(cy-Y)**2<R*R for X,Y,R in zones)
 if not front and (H-L<33 or w<8):continue
 if front and dist<2.1 and not detailed:continue
 rng=random.Random(int(code));street=L<base+1.25
 if not street:base=L
 n=min(90,max(1,round((H-base)/(height/levels))))
 if hero:n=5
 start=base+min((H-base)*.75,(H-base)/(n+.24)*1.24) if street and n>1 else H-.22 if street else L
 h=(H-start-.28)/max(1,n-int(street))
 if h<1.8 and not street:continue
 nb=max(1,round(w/rng.uniform(2.25,3.45)))
 if hero:nb=9 if w<20 and w>16 else round(w*14/31.17)
 step=w/nb
 ratio=rng.uniform(.44,.62) if not glass and not iron else .81 if iron else .932
 lintel=rng.choice([light,'#b2a99a','#968977','#c7b393',stone])
 if hero:lintel='#efe4cb'
 frame=rng.choice([dark,'#4b4e4d','#d2c6ae','#b5ae9d','#313636'])
 tint=rng.choice(['#30404a','#354348','#404c52','#4d606a','#45555f','#2e3942']) if not glass else rng.choice(['#354b58','#586f7c','#435966','#476471'])
 groups=defaultdict(lambda:[[],[]])
 if street and front:
  storefront();cnt['fronts']+=1
  if detailed:cnt['shop detail']+=1
 offset=int(street)
 for i in range(n-offset):
  z=start+i*h
  if h<1.8:continue
  fine=detailed and i<8
  if fine and iron:trim(lintel,0,w,z,z+.22,.36,.02)
  if not front or (glass and not fine and w>26 and i>10):
   panel(tint,.25,w-.25,z+.42,z+.86*h);continue
  for k in range(nb):
   m=(k+.5)*step;half=step*ratio*.5
   a=m-half;b=m+half
   sill=z+h*(.1 if glass else .19);head=z+h*(.94 if glass else .865)
   c=tint if rng.random()>.25 else rng.choice(['#576064','#28353b','#677277','#3c464d','#434449'])
   if fine and (hero or iron and int(code)%4==0):
    arch(a,b,sill,head);column(k*step+.13,z+.22,head-.14)
    if k==nb-1:column(w-.13,z+.22,head-.14)
   else:panel(c,a,b,sill,head,.08)
   cnt['bays']+=1
   if fine:
    for t in (a,b):panel(frame,t-.046,t+.046,sill,head-half if hero else head,.1)
    if glass or iron or half>.77:panel(lintel if hero else frame,m-.032,m+.032,sill,head,.128)
    panel(lintel if hero else frame,a,b,sill+.48*(head-sill),sill+.48*(head-sill)+.07,.12)
    if not glass:
     trim(lintel,a-.12,b+.12,sill-.12,sill,.24,.02)
     if not iron:trim(lintel,a-.11,b+.11,head,head+.16,.19,.03)
    if not glass and not iron and rng.random()<.095:
     box('#bcb8ab',a+.05,min(a+.74,b),sill,sill+.39,.45,.11)
     for j1 in range(4):panel('#585c59',a+.12,min(a+.66,b),sill+.07+j1*.064,sill+.1+j1*.064,.46)
 if detailed and street and 1890<=year<1940 and not office and 7<w<28 and 3<n<=8 and int(code)%3:escape(w*.5,h);cnt['escapes']+=1
 if front and not glass and H-base>6:
  trim(lintel,0,w,H-.38,H-.15,.32,.015)
  if detailed:
   trim(stone,0,w,H-.68,H-.39,.22,.02)
   trim(lintel,0,w,H-.16,H,.53,.025)
   for t in np.arange(.22,w-.14,.54):box(lintel,t,t+.115,H-.65,H-.31,.39)
 for c,(vs,ts) in groups.items():
  if hero:put(db,'haughwout',f'evh-{cnt["evh"]}',f'E.V. Haughwout | BIN {bid} | Cast iron arcade',c,vs,ts);cnt['evh']+=1
  else:batch.add('craft' if detailed else 'frontage' if street and front else 'upper',[cx,cy],c,vs,ts)
 if len(batch.groups)>1500:
  for key in list(batch.groups):
   if key[2]<cy//125-1:batch.flush(key)
 seen.add(code)
batch.finish();print(cnt,len(seen));summary(db)
