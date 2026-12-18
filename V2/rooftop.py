from library import *
records={a['bin']:a['yr'] for a in j.loads(open('tanks.json','rb').read()) if a.get('bin')}
out=open('cisterns.jsonl','wb');seen=set()
for name,packet in old.execute("select name,packet from geometry where layer='blocks' order by height desc"):
 bid=name.split(' | BIN ')[1].split()[0]
 if bid not in records or bid in seen:continue
 _,_,_,c,v,t=j.loads(packet);v=np.array(v);t=np.array(t);z=v[:,2].max()
 h=np.ptp(v[:,2])
 if not 17<h<78 or bid=='1007227':continue
 q=v[t];q=q[q[:,:,2].min(1)>z-.04]
 if not len(q):continue
 roof=s.union_all(s.polygons(q[:,:,:2])).buffer(-2.35)
 if roof.is_empty or roof.area<10:continue
 p=roof.representative_point();x,y=p.x,p.y;seen.add(bid)
 a=np.arange(16)*np.pi/8;u=np.column_stack([np.cos(a),np.sin(a)])
 label=f'Roof tank | BIN {bid} | {records[bid]} DOHMH record | estimated form and placement'
 def rings(c,steps):
  v=[];t=[]
  for j1,(r,d) in enumerate(steps):
   for i,(dx,dy) in enumerate(u):
    k=len(v);v.append((x+dx*r,y+dy*r,z+d))
    if j1:
     n=k+1 if i<15 else k-15;t.extend(((k-16,n-16,n),(k-16,n,k)))
  write(out,label,c,v,t)
 r=1.66+int(bid)%6*.06
 rings(['#89634a','#806450','#695343','#956e51'][int(bid)%4],[(.01,1.2),(r,1.2),(r,5.24)])
 rings('#464747',[(r+.16,5.2),(.075,6.22)])
 v=[];t=[]
 for dx in (-.89,.89):
  for dy in (-.89,.89):
   k=len(v)
   for d in [-.15,1.27]:
    for xx,yy in [(-.1,-.1),(.1,-.1),(.1,.1),(-.1,.1)]:v.append((x+dx+xx,y+dy+yy,z+d))
   for i in range(4):
    m=k+i;n=k+(i+1)%4;t.extend(((m,n,n+4),(m,n+4,m+4)))
 for j1 in [1.46,1.99,2.67,3.68,4.88]:
  k=len(v)
  for d in [j1,j1+.07]:
   for dx,dy in u:v.append((x+dx*(r+.035),y+dy*(r+.035),z+d))
  for i in range(16):
   m=k+i;n=k+(i+1)%16;t.extend(((m,n,n+16),(m,n+16,m+16)))
 write(out,label,'#433f3b',v,t)
print(len(seen))
