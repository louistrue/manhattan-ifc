from library import *
import render
from pathlib import Path
src=database('Landmarks.sqlite')
for slug in sys.argv[1:]:
 render.db=database(':memory:')
 err=0;count=0
 with open('extension/'+slug+'.ifc.bin','rb') as f:
  while line:=f.readline():
   key,n,k=j.loads(line)
   v=np.frombuffer(f.read(n*4),dtype='f4').reshape(-1,3)[:,[0,2,1]].copy();v[:,1]*=-1
   t=np.frombuffer(f.read(k*4),dtype='u4').reshape(-1,3)
   l,_,name,c,V,T=j.loads(src.execute('select packet from geometry where key=?',(key,)).fetchone()[0])
   assert len(T)==len(t)
   if max(abs(v.min(0)-np.min(V,axis=0)).max(),abs(v.max(0)-np.max(V,axis=0)).max())>.0006:print(key,v.min(0),np.min(V,axis=0),v.max(0),np.max(V,axis=0))
   err=max(err,abs(v.min(0)-np.min(V,axis=0)).max(),abs(v.max(0)-np.max(V,axis=0)).max())
   count+=1
   layer='shell' if '-shell-' in key else l
   put(render.db,layer,key,name,c,v,t)
 print('Roundtrip local bounds',slug,count,err,flush=True)
