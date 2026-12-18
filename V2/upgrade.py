s=open('facade.py').read().replace('panel(dark,a,b,z,h,.084)','''c=rng.choice(['#42505a','#36404a','#4f595d','#586469','#303c45'])
 panel(c,a,b,z,h,.084)
 panel('#595953',a,b,z+.04,z+rng.uniform(.09,.26),.096)
 if rng.random()<.33:panel('#988f80',a,b,h-rng.uniform(.1,.8),h,.095)''').replace('quad(dark,vertex(m,h-.01','quad(c,vertex(m,h-.01').replace('panel(frame,m-.032,m+.032,sill,head,.12)','panel(lintel if hero else frame,m-.032,m+.032,sill,head,.128)').replace('panel(frame,a,b,sill+.48','panel(lintel if hero else frame,a,b,sill+.48')
s=s.replace("if retail and rng.random()<.52:",'''if hero:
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
   if not hero and retail and rng.random()<.52:''')
s=s.replace('for t in np.arange(.22,w-.14,.54):','for t in np.arange(.22,w-.14,.54):')
open('facade.py','w').write(s)
