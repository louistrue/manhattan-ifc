from relief import *
import ctypes as ct,os,parks
lib=ct.CDLL('./clip.so');ptr=ct.POINTER(ct.c_double)
lib.split.argtypes=[ptr,ct.c_int,ct.POINTER(ptr)];lib.split.restype=ct.c_size_t
def refine(v,t):
 flat=np.ascontiguousarray(v[t],dtype=np.float64);out=ptr()
 count=lib.split(flat.ctypes.data_as(ptr),len(t),ct.byref(out))
 data=np.ctypeslib.as_array(out,shape=(count*3,)).reshape(-1,3).round(3)
 p,inv=np.unique(data,axis=0,return_inverse=True)
 return p,inv.reshape(-1,3)
central=next(parks.feature_geometry(f) for f in parks.features('nyc-parks.geojson') if f['properties']['gispropnum']=='M010')
areas,_=parks.central_details(central)
xg,yg=np.mgrid[-7200:9601:60,-13200:13201:60]
for p in sorted(polys(areas['water']),key=lambda a:a.area):
 if p.area<500:continue
 g=p.buffer(88);mask=s.contains_xy(g,xg,yg);grid[mask]=np.median(grid[mask])
grid[(xg>-1830)&(xg<-1360)&(yg>-8000)&(yg<-7520)]=3.1
np.save('grade.npy',grid)
src=sqlite3.connect('Flat.sqlite');db=sqlite3.connect('Raised.sqlite');db.execute('drop table if exists geometry')
db.execute(src.execute("select sql from sqlite_master where name='geometry'").fetchone()[0])
for layer, in src.execute('select distinct layer from geometry'):
 total=0
 for key,name,x,y,w,b,e,n,packet in src.execute('select key,name,x,y,west,south,east,north,packet from geometry where layer=?',(layer,)):
  _,_,_,col,v,t=j.loads(packet);v=np.array(v,float);t=np.array(t,np.int32)
  if layer in ['streets','shore'] or (layer=='parks' and 'tree ' not in name):
   v,t=refine(v,t)
   if layer=='shore':
    # Carry seawalls to below water, including the pool cut-outs
    z=v[:,2];z+=elev(v[:,:2])*np.clip(1+z/3.6,0,1)
   else:v[:,2]+=elev(v[:,:2])
  elif layer in ('blocks','facades','towers'):
   z=elev(np.array([[x,y]]))[0]
   bottom=v[:,2]<.01
   v[:,2]+=z
   if np.any(bottom):v[bottom,2]=np.minimum(z,elev(v[bottom,:2]))-.35
  elif layer in ('trees','parks','canopy','grove'):v[:,2]+=elev(v[:,:2])
  elif layer=='places':v[:,2]+=3.1
  elif layer=='times':v[:,2]+=elev(v[:,:2])
  elif layer=='bridges':
   v[:,2]+=3
   if 'Washington' not in name:
    h=elev(v[:,:2]);v[:,2]+=np.maximum(0,h-3)*np.clip((18-v[:,2])/15,0,1)*np.clip(v[:,2]/2,0,1)
  else:v[:,2]+=3
  if layer=='water':v[:,2]=0
  v=np.ascontiguousarray(v.round(3));a,d,c=v[t].transpose(1,0,2);nm=np.cross(d-a,c-a)
  t=np.ascontiguousarray(t[(nm*nm).sum(1)>1e-10],np.int32)
  assert len(t) and np.isfinite(v).all(),key
  payload=j.dumps([layer,key,name,col,v,t],option=j.OPT_SERIALIZE_NUMPY)
  db.execute('insert into geometry values(?,?,?,?,?,?,?,?,?,?,?,?)',(key,layer,name,x,y,w,b,e,n,v[:,2].max(),len(t),payload));total+=len(t)
 db.commit();print(layer,total,flush=True)
