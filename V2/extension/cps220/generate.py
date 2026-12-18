from studio import *
d=Studio('cps220','220 Central Park South',[14,-7.8],23.257-5.6)
B,T,C=d.box,d.tube,d.cyl
stone='#d4c6ac';brass='#b58a53';ivory='#f4efe1';oak='#ab805b';black='#373b3f';grey='#889897';blue='#25747c'
rng=random.Random(220)
def room(n,x,y,w,l,h,c=stone,entry='S'):
 B(n+' | floor',c,(x,y,-.16),(x+w,y+l,0))
 B(n+' | ceiling',ivory,(x,y,h),(x+w,y+l,h+.14))
 for side in 'NSWE':
  length=w if side in 'NS' else l
  for a,b,z in ([(0,length/2-.8,0),(length/2+.8,length,0),(length/2-.8,length/2+.8,2.5)] if side==entry else [(0,length,0)]):
   X=x+(w if side=='E' else 0);Y=y+(l if side=='N' else 0)
   if side in 'NS':B(n+' | walls',stone,(X+a,Y-.07,z),(X+b,Y+.07,h))
   else:B(n+' | walls',stone,(X-.07,Y+a,z),(X+.07,Y+b,h))
 for a in np.arange(x+.8,x+w,2.1):
  for b in np.arange(y+.8,y+l,2.1):C(n+' | light',brass,a,b,h-.055,h,.105)
# Deck has a real recess for the 25 metre pool
w=58*.3048/2;l=95*.3048/2
for sign in (-1,1):
 x=sign*w;y=sign*l
 B('Pool | sidewall',stone,(x-.105,-l,0),(x+.105,l,4.85))
 B('Pool | end wall',stone,(-w,y-.08,0),(w,y+.08,4.85))
 for i in range(10):
  b=-l+1.44+2.9*i
  B('Pool | travertine piers','#ece1cb',(x-.4,b-.39,0),(x+.4,b+.39,4.85))
  for h in [.17,3.8,4.22]:
   B('Pool | pier trim',brass,(x-.419,b-.405,h),(x+.419,b+.405,h+.046))
  C('Pool | sconces',ivory,sign*(w-.5),b,1.92,2.94,.077,m=12)
 for i in range(11):
  a=-8+i*1.6
  B('Pool | end reveals',brass,(a-.028,y-.12,.08),(a+.028,y+.12,4.74))
 for i in range(148):
  for X,Y,dx,dy in [(sign*3.57,-12.5+i*25/148,.16,.022),(-3.4+i*6.8/148,sign*12.68,.009,.16)]:
   B('Pool | overflow grille',grey,(X-dx,Y-dy,.012),(X+dx,Y+dy,.026))
B('Pool | coffer field',ivory,(-w,-l,4.81),(w,l,4.97))
for i in range(11):
 y=-l+i*2*l/10
 B('Pool | crossbeam',stone,(-w,y-.16,4.54),(w,y+.16,4.9))
 for x in (-5.7,0,5.7):
  B('Pool | cove lighting','#fff2ce',(x-1.91,y-.04,4.50),(x+1.91,y+.04,4.54))
for i in range(32):
 for k in range(50):
  x=(i-16)*w/16;y=(k-25)*l/25
  if 10<=i<22 and 3<=k<47:continue
  B('Pool | deck pavers',rng.choice([stone,'#dcd0bd','#dacbb0','#d8c8b2']),(x,y,-.17),(x+w/16-.006,y+l/25-.006,0))
a=w*6/16
for sign in [-1,1]:
 B('Pool | coping',ivory,(min(sign*a,sign*3.25),-12.77,-1.45),(max(sign*a,sign*3.25),12.77,.01))
 B('Pool | coping',ivory,(-3.25,min(sign*12.5,sign*l*22/25),-1.45),(3.25,max(sign*12.5,sign*l*22/25),.01))
B('Pool | basin','#45858b',(-3.25,-12.5,-1.52),(3.25,12.5,-1.45))
def ripple(i,k):
 x=i*6.5/65-3.25;y=k*.1-12.5
 return x,y,-.082+.009*math.sin(x*7+y*3)+.007*math.cos(y*8-x*2)+.003*math.sin(x*14+y*11)
for i in range(65):
 for k in range(250):
  p,q,r,u=ripple(i,k),ripple(i+1,k),ripple(i+1,k+1),ripple(i,k+1)
  n=(q[2]-p[2])*33+(u[2]-p[2])*75+math.sin(k*.23+i*.31)
  c=['#327f89','#41939c','#529fa5','#65aeb0','#79bec1','#99ccca'][max(0,min(5,int(n+3)))]
  if i in (15,16,48,49) and 14<k<236:c=blue
  d.quad('Pool | wavelets',c,p,q,r,u)
for sign in [-1,1]:
 y=10.7*sign
 for k in range(6):
  B('Pool | entry treads','#c8dddb',(2.22,y-.15+sign*.28*k,-1.43),(3.25,y+.15+sign*.28*k,-.97+.15*k))
 for x in (2.23,3.03):
  T('Pool | stainless rail',grey,(x,y-sign*.3,-.94),(x,y-sign*.3,.11),.035)
  T('Pool | stainless rail',grey,(x,y-sign*.3,.11),(x,sign*12.65,.94),.035)
  T('Pool | stainless rail',grey,(x,sign*12.65,.94),(x,sign*12.65,.01),.035)
for j1 in range(7):
 y=-9.1+3.05*j1
 B('Loungers | teak base',oak,(4.76,y-.39,.24),(6.84,y+.39,.32))
 B('Loungers | linen',ivory,(4.77,y-.378,.32),(6.14,y+.378,.42))
 for k in range(12):
  x=6.14+.058*k
  B('Loungers | headrest',ivory,(x,y-.378,.31+.037*k),(x+.06,y+.378,.431+.037*k))
 for x in (4.92,6.68):
  for dy in [-.32,.32]:C('Loungers | feet',brass,x,y+dy,0,.26,.032)
 T('Loungers | bolster','#e4ded5',(6.58,y-.32,.84),(6.58,y+.32,.84),.116,m=16)
 C('Loungers | side table',brass,5.8,y+.88,0,.49,.045)
 C('Loungers | marble top',ivory,5.8,y+.88,.47,.51,.32)
# Adjacent gym/studios and lateral branch traced from the lower-level plan
room('Fitness',-8.84,14.59,17.68,18.28,4.3,'#79746e','W')
for i in range(7):
 x=-6.7+i*2.11
 for y in [16.1,22.8]:
  B('Fitness | treadmill',black,(x-.42,y,.08),(x+.42,y+1.92,.24))
  B('Fitness | belt','#565855',(x-.32,y+.06,.24),(x+.32,y+1.84,.257))
  for dx in [-.37,.37]:
   T('Fitness | frame',grey,(x+dx,y+1.7,.2),(x+dx,y+1.43,1.37),.047)
   T('Fitness | grips',black,(x+dx,y+1.51,1.08),(x+dx,y+.81,1.05),.034)
  B('Fitness | console',black,(x-.41,y+1.38,1.18),(x+.41,y+1.48,1.53))
  B('Fitness | display',blue,(x-.27,y+1.37,1.23),(x+.27,y+1.38,1.49))
for n,x,y,W,L in [('Yoga',-4.1,33.1,16,14),('Pilates',.96,33.1,25,20)]:
 room(n,x,y,W*.3048,L*.3048,3.5,oak)
 for i in range(3 if n=='Yoga' else 5):
  for j1 in range(2):
   X=x+.53+i*1.35;Y=y+.25+j1*2.08
   B(n+' | mats',blue,(X,Y,0),(X+.73,Y+1.82,.026))
   T(n+' | rolls',grey,(X,Y+.19,.126),(X+.73,Y+.19,.126),.098)
for n,x,y,W,L in [('Sport court',-47.8,5.2,25,27),('Squash',-40,5.2,25,27),('Playroom',-47.8,-1.95,23,22.5),('Reception',-35.2,-4.35,39,18.5),('Juice bar',-26.3,1.5,9,10),('Spa north',-21.6,1.3,18.75,12),('Spa south',-21.6,-7.45,18,12)]:
 room(n,x,y,W*.3048,L*.3048,5.2 if y==5.2 else 3.55,oak if y==5.2 else stone)
 if y==5.2:
  for h in [.48,1.78,4.56]:B(n+' | front marks','#a74739',(x,y+L*.3048-.086,h),(x+W*.3048,y+L*.3048-.072,h+.055))
  B(n+' | short line','#a74739',(x,y+3.45,.001),(x+W*.3048,y+3.5,.006))
 if n.startswith('Spa'):
  B(n+' | massage couch',ivory,(x+1.6,y+1.3,.53),(x+3.68,y+2.22,.78))
  B(n+' | plinth',oak,(x+1.85,y+1.46,.01),(x+3.43,y+2.05,.54))
 if n in ('Reception','Juice bar'):
  B(n+' | stone counter',ivory,(x+.43,y+1.75,.04),(x+W*.3048-.43,y+2.48,1.12))
  B(n+' | bronze inset',brass,(x+.53,y+1.74,.14),(x+W*.3048-.53,y+1.76,.92))
d.cam('Pool axis',[0,-13.68,1.51],[0,8.5,1.74],79)
d.cam('Loungers',[4.1,12.42,1.35],[1,2,1.05],86)
d.cam('Fitness',[-7.2,15.32,1.7],[2,22,1.2],85)
d.finish()
