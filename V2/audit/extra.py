from model import *
from halls.build import Mesh
def host(slug,data):
 if slug not in ['met','times']:return
 k='blocks-40160' if slug=='met' else 'blocks-12917'
 _,_,n,c,v,f=j.loads(city.execute("select packet from geometry where key=?",(k,)).fetchone()[0])
 if slug=='met':
  a=np.array(v);t=np.array(f);roof=a[:,2]>34
  a[roof,2]=np.maximum(a[roof,2],42.85)
  # Guarantee clearance for every triangle overlapping an upper interior's bounding box.
  for _,name,_,vv,_ in data:
   b=np.asarray(vv);z=b[:,2].max()+.22
   if z<42.85:continue
   faces=a[t,:2]
   ids=t[((faces.max(1)>=b[:,:2].min(0)) & (faces.min(1)<=b[:,:2].max(0))).all(1)]
   ids=ids[roof[ids]]
   a[ids,2]=np.maximum(a[ids,2],z)
  v=a.tolist()
 else:
  m=Mesh()
  for z in [23,31,40]:
   for y in (-2436,-2430,-2424,-2420):
    a=687.4+(y+2438)*.15
    m.bar('Duffy Square | sign support frame','#4f5054',(a,y,z),(699,y,z),.28)
   m.bar('Duffy Square | sign support frame','#4f5054',(687.33,-2437.7,z),(690.15,-2419,z),.34)
  for (name,color),batches in m.rows.items():
   for b,tri in batches:data.append(('duffy-frame',name,color,np.array(b).tolist(),np.array(tri).tolist()))
 data.append((k,n+' | fitted envelope',c,v,f))
