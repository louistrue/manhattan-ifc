from library import *
db=database()
for k,packet in list(db.execute("select key,packet from geometry where layer='signs'")):
 layer,key,name,c,v,t=j.loads(packet);v=np.array(v)
 a=v[:,:2]-v[:,:2].mean(0)
 tangent=np.linalg.eigh(a.T@a)[1][:,1]
 if name.endswith(' fascia'):
  continue
 packet2=db.execute('select packet from geometry where key=?',(k.rsplit('-',1)[0]+'-'+str(int(k.split('-')[-1])+1),)).fetchone()[0]
 _,key2,n2,c2,v2,t2=j.loads(packet2);v2=np.array(v2)
 assert n2==name+' fascia'
 u,w=v2[1,:2]-v2[0,:2];shift=.19*np.array([w,-u])/math.hypot(u,w)
 for id,n,col,vs,ts in [(k,name,c,v,t),(key2,n2,c2,v2,t2)]:
  vs[:,:2]+=shift
  db.execute('delete from geometry where key=?',(id,))
  put(db,'signs',id,n,col,vs,ts)
db.commit()
