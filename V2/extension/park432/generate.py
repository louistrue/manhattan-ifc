from studio import *
d=Studio('park432','432 Park Avenue',[-11.9,26.45],15.128+48)
rng=random.Random(128)
B,T,C=d.box,d.tube,d.cyl
bronze='#7c583e';cream='#ede6d9';gold='#cfaa65';walnut='#734939';dark='#30282a'
# Horizontal axis east, open terrace at north.
for i in range(56):
 for k in range(18):
  x=-14+i*.5;y=-4.5+.5*k
  B('Limestone | varied ashlar',rng.choice(['#aa8f79','#ac9280','#bba293','#bca593','#b09a86']),(x,y,-.12),(x+.496,y+.496,0))
B('Coffer | backing',bronze,(-14,-4.5,8.52),(14,4.5,8.56))
for i in range(28):
 for k in range(3):
  x=-14+i;y=-4.5+3*k
  B('Coffer | luminous silk',cream,(x,y,8.465),(x+.976,y+2.97,8.52))
for s in [-1,1]:
 x=13.75*s
 for k in range(13):
  y=-4.5+k*.69
  B('End | champagnes',rng.choice(['#a48f7d','#ab9689','#baa597']),(x-.09,y,0),(x+.09,y+.673,8.47))
 for i in range(4):
  x=s*(3.70+2.85*i)
  B('Service wall | smoked oak',walnut,(x-1.43,-4.47,0),(x+1.43,-4.33,8.46))
  for k in range(28):
   a=x-1.39+k*.1
   B('Service wall | bronze fluting',bronze,(a,-4.34,.09),(a+.028,-4.29,8.43))
 B('End | floating soffit','#d3c1b1',(min(s*13.59,s*12.92),-3.35,2.08),(max(s*13.59,s*12.92),3.35,8.5))
 for k in range(12):
  y=-3+k*.5
  B('Buffet | walnut doors','#8c6754',(s*12.9-.45,y,.14),(s*12.9+.45,y+.485,.99))
  B('Buffet | onyx slab',cream,(s*12.9-.51,y,.99),(s*12.9+.51,y+.5,1.06))
  for h in range(5):C('Buffet | plate stack',cream,s*12.9,y+.25,1.065+h*.033,1.09+h*.033,.114,.15)
for x in np.linspace(-13.6,13.6,7):
 B('Facade | travertine piers','#dfd6cc',(x-.37,3.72,0),(x+.37,4.29,8.48))
for i in range(6):
 x=-13.6+i*27.2/6
 B('Terrace | lintel',cream,(x,3.87,4.75),(x+27.2/6,4.28,8.49))
 for k in range(5):
  a=x+.39+k*.94
  B('Glazing | stile','#413937',(a,3.89,0),(a+.044,4.01,4.75))
 for z in (.09,1.09,4.69):B('Glazing | rail','#8f8378',(x,3.91,z),(x+27.2/6,4,z+.037))
# Pair of 22-foot installations. Preserve bead count, clustered pendants.
def lights(x):
 for r in (1.33,1.09,.87,.56,.31):C('Canopy | mirror',gold,x,0,8.26,8.31,r,m=48)
 for j1 in range(557):
  a=j1*2.3999632;rho=1.22*math.sqrt((j1+.5)/557)
  X=x+rho*math.cos(a);Y=rho*math.sin(a)
  low=1.77+2.82*rho**1.32+.45*math.cos(a*3)*rho+rng.uniform(-.14,.15)
  z=np.linspace(low,8.24,100);pitch=(8.24-low)/99
  for i,h in enumerate(z):
   color=rng.choice(['#fffbe7','#ebcdad','#ded1cf','#f9e9d8','#fffcdf','#e1ddef','#d1afa3'])
   d.ball('Lasvit | faceted crystal',color,[X,Y,h],.017,min(pitch*.47,.031),4,2)
for x in [-7,7]:lights(x)
# Lounge globe array suspended above southern pocket
B('Lounge | transom',walnut,(-2.32,-4.48,5.02),(2.32,-4.3,8.48))
for side in [-1,1]:B('Lounge | return',bronze,(side*2.25-.07,-7.46,0),(side*2.25+.07,-4.37,5.1))
B('Lounge | canopy',dark,(-2.3,-7.45,5.1),(2.3,-4.42,5.25))
B('Lounge | hearth',walnut,(-2.3,-7.45,-.07),(2.3,-4.45,0))
B('Lounge | backdrop',bronze,(-2.3,-7.46,0),(2.3,-7.36,5.2))
for i in range(339):
 x=-2+(i%23)*.18;y=-7.19+(i//23)*.18;z=3.51+.38*math.cos(x*2+y)+rng.random()*.45
 T('Polished steel | suspension','#acaba4',(x,y,z),(x,y,5.11),.007,m=4)
 d.ball('Lasvit | 339 globes',rng.choice([cream,'#f6d698','#dac6ab']),(x,y,z),.078,.089,8,4)
def table(x,y):
 C('Tables | bronze plinth',bronze,x,y,0,.065,.34,.27)
 C('Tables | pedestal',dark,x,y,.065,.72,.075)
 C('Tables | linen',cream,x,y,.72,.78,.68,.66,32)
 for i in range(4):
  a=i*math.pi/2;u=np.array([math.cos(a),math.sin(a),0]);v=np.array([-u[1],u[0],0]);p=np.array([x,y,0])
  def loc(r,w,z):return p+u*r+v*w+[0,0,z]
  X,Y,_=loc(.94,0,0)
  C('Chair | leather seat','#845640',X,Y,.416,.489,.27,m=12)
  for b in [-1,1]:
   for h in [-1,1]:T('Chair | splayed legs',dark,loc(.94+.218*b,.19*h,.014),loc(.94+.16*b,.14*h,.433),.02)
  for j1 in range(8):
   def back(j2,z):
    q=(j2-4)*.277
    return loc(.94+.266*math.cos(q)+.09*(z-.48),.266*math.sin(q),z)
   d.quad('Chair | wraparound back','#704036',back(j1,.47),back(j1+1,.47),back(j1+1,.92),back(j1,.92))
   T('Chair | piping',bronze,back(j1,.92),back(j1+1,.92),.009,m=4)
  X,Y,_=loc(.454,0,0)
  C('Service | charger',gold,X,Y,.784,.8,.14,.158)
  C('Service | porcelain',cream,X,Y,.801,.809,.147)
  for h in [-1,1]:
   T('Service | silver',bronze,loc(.35,h*.181,.791),loc(.565,h*.181,.791),.009)
   X,Y,_=loc(.312,h*.121,0)
   C('Service | stem','#afbdc1',X,Y,.781,.881,.006,m=6)
   C('Service | glass','#d9e3df',X,Y,.88,.961,.017,.04,m=10)
 C('Flowers | vase',gold,x,y,.79,.962,.061,.053)
 for k in range(7):
  a=k*2.4;d.ball('Flowers | blooms',rng.choice(['#e2b7a3','#d68277','#f9d7ba']),(x+.059*math.cos(a),y+.059*math.sin(a),1.01+rng.random()*.037),.049,m=6,lat=3)
for x in [-10.6,-7,-3.5,0,3.5,7,10.6]:
 for y in (-2.14,2):table(x,y)
d.cam('Crystal cascades',[-12.12,.1,1.54],[-3.6,.1,3.36],83)
d.cam('Dining and terrace',[11.98,-.17,1.53],[4,1.11,2.47],84)
d.cam('Globes',[0,-1,1.52],[0,-6,3.37],76)
d.finish()
